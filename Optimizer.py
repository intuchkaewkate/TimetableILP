from pulp import *
from RoomObject import RoomObject
from SectionObject import SectionObject
from Database import database
from TeacherObject import TeacherObject
import time

Timeslot = [i for i in range(36)]
Days = [i for i in range(6)]

def assignment_score(section: SectionObject, room: RoomObject):
    score = 0
    faculty_match = 10
    department_match = 1
    if(section.faculty == room.faculty):
        score = score + faculty_match
    if(section.department == room.department):
        score = score + department_match
    return score

def section_room_compatibility(section, room):
    if room.capacity < section.enrollment:
        return False
    for acceptable_type in section.acceptable_roomtype:
        if acceptable_type in room.type:
            return True
    return False

def section_timeslot_compatibility(section, timeslot, student_exceptions_list,teachers_dict):
    section_teachers = section.teacher
    for teacher in section_teachers:
        teacher_obj = teachers_dict[teacher]
        if teacher_obj.unavailable_times and timeslot in teacher_obj.unavailable_times:
            return False
    
    for y in section.year:
        if (section.faculty, section.department, y, timeslot) in student_exceptions_list:
            return False

    if ((section.hour == 4 or section.hour == 2) and timeslot % 6 == 5) or timeslot >= 34:
        return False

    return True

def student_range_overlap(section1, section2, section_ranges):
    key1 = (section1.subject_id, section1.type)
    key2 = (section2.subject_id, section2.type)
    total_sections1 = section_ranges[key1][1] - section_ranges[key1][0] + 1
    total_sections2 = section_ranges[key2][1] - section_ranges[key2][0] + 1
    # normalize the student range to be between 0 and 1, where 0 represents the first student in the first section, and 1 represents the the last student in the last section
    student_range1 = [(section1.true_section - section_ranges[key1][0]) / total_sections1, (section1.true_section - section_ranges[key1][0] + 1) / total_sections1]
    student_range2 = [(section2.true_section - section_ranges[key2][0]) / total_sections2, (section2.true_section - section_ranges[key2][0] + 1) / total_sections2]
    if min(student_range1[1], student_range2[1]) > max(student_range1[0], student_range2[0]):
        return True
    return False

def section_section_compatibility(section1, section2, section_ranges):
    for t1 in section1.teacher:
        if t1 in section2.teacher:
            return False
    if section1.isElective and section2.isElective:
        return True
    if section1.faculty == section2.faculty and section1.department == section2.department:
        for y1 in section1.year:
            if y1 in section2.year:
                if student_range_overlap(section1, section2, section_ranges):
                    return False
                else:
                    break
    return True

def generate_timetable(rooms, teachers, sections, student_exceptions_list = [],timelimit=300):

    day_weight = 1
    room_score_weight = len(rooms)+1

    # take lists of Room, Teacher, and Section objects as input

    # create dict of all data
    Rooms_Dict = {r.identifier(): r for r in rooms}
    Teachers_Dict = {t.identifier(): t for t in teachers}
    Sections_Dict = {s.identifier(): s for s in sections}

    # create the start and end range of section number for each combination of
    # subject_id and subject type (theory or practical)
    section_ranges = {}
    for s in sections:
        key = (s.subject_id, s.type)
        if key not in section_ranges:
            section_ranges[key] = [s.true_section, s.true_section]
        else:
            if s.true_section < section_ranges[key][0]:
                section_ranges[key][0] = s.true_section
            if s.true_section > section_ranges[key][1]:
                section_ranges[key][1] = s.true_section
    
    # Create the LP problem
    prob = LpProblem("Timetable_Optimization", LpMinimize)

    # Decision Variables - General Assignments
    section_timeslot_room = LpVariable.dicts("Section_Timeslot_Room",
                                              ((s.identifier(), t, r.identifier())
                                               for s in sections for t in Timeslot for r in rooms),
                                              cat='Binary')

    # Maximum amount of room usage in any timeslot
    max_room_usage = LpVariable("Max_Room_Usage", lowBound=0, cat='Integer')

    # Linking
    for t in Timeslot:
        prob += (lpSum(section_timeslot_room[(s.identifier(), t, r.identifier())]
                       for s in sections for r in rooms) <= max_room_usage,
                 f"Link_Max_Room_Usage_Timeslot_{t}")


    prob += (max_room_usage * day_weight) - lpSum(section_timeslot_room[(s.identifier(), t, r.identifier())] * assignment_score(s,r) * room_score_weight for s in sections for t in Timeslot for r in rooms), "Minimize_Max_Room_Usage"

    # Constraints

    # Each section must be assigned to the required number of timeslots
    for s in sections:
        prob += (lpSum(section_timeslot_room[(s.identifier(),t,r.identifier())]
                       for r in rooms for t in Timeslot) == s.slot(),
                 f"Section_{s.identifier()}_Required_Timeslots")

    # Each room can only host at most one section at a time
    for r in rooms:
        for t in Timeslot:
            prob += (lpSum(section_timeslot_room[(s.identifier(),t,r.identifier())]
                           for s in sections) <= 1,
                     f"Room_{r.identifier()}_Timeslot_{t}_Uniqueness")
            
    # Each section must be assigned to at most one room at a time
    for s in sections:
        for t in Timeslot:
            prob += (lpSum(section_timeslot_room[(s.identifier(),t,r.identifier())]
                           for r in rooms) <= 1,
                     f"Section_{s.identifier()}_Timeslot_{t}_Uniqueness")
            
    # Assignment Restrictions
    for s in sections:
        # No crossing half-day or evening boundary
        if s.slot() == 2:
            for t in Timeslot:  # Even timeslots only
                if t % 2 == 0:
                    for r in rooms:
                        prob += (section_timeslot_room[(s.identifier(),t,r.identifier())] ==
                                section_timeslot_room[(s.identifier(),t+1,r.identifier())],
                                    f"Section_{s.identifier()}_NoHalfDayBoundary_Timeslot_{t}_Room_{r.identifier()}")
            
    # Section-Room Compatibility
    for s in sections:
        for r in rooms:
            if not section_room_compatibility(s, r):
                prob += (lpSum(section_timeslot_room[(s.identifier(), t, r.identifier())] for t in Timeslot) == 0,
                         f"Section_{s.identifier()}_Room_{r.identifier()}_Incompatibility")
                    
    # Section-Timeslot Compatibility
    for s in sections:
        for t in Timeslot:
            if not section_timeslot_compatibility(s, t, student_exceptions_list, Teachers_Dict):
                prob += (lpSum(section_timeslot_room[(s.identifier(),t,r.identifier())] for r in rooms) == 0,
                         f"Section_{s.identifier()}_Timeslot_{t}_Incompatibility")
                    
    # Section-Section Compatibility
    for i in range(len(sections)):
        for j in range(i + 1, len(sections)):
            s1 = sections[i]
            s2 = sections[j]
            if not section_section_compatibility(s1, s2, section_ranges):
                for t in Timeslot:
                    prob += (lpSum(section_timeslot_room[(s1.identifier(),t,r.identifier())] for r in rooms) +
                             lpSum(section_timeslot_room[(s2.identifier(),t,r.identifier())] for r in rooms) <= 1,
                                f"Section_{s1.identifier()}_Section_{s2.identifier()}_Timeslot_{t}_Incompatibility")

    # Solve the problem
    solver = PULP_CBC_CMD(msg=1, timeLimit=timelimit)
    start_time = time.time()
    prob.solve(solver)
    end_time = time.time()
    print(f"Time taken: {end_time - start_time} seconds")
    print(f"Number of variables: {len(prob.variables())}")
    print(f"Number of constraints: {len(prob.constraints)}")
    print(f"Status: {LpStatus[prob.status]}")
    print(f"Objective value: {prob.objective.value()}")
    return section_timeslot_room, prob.status

def process_sections():
    sections = database().readSection()
    section_objects = []
    for s in sections:
        if s['Hour'] <= 4:
            section_obj = SectionObject()
            section_obj.faculty = s['Faculty']
            section_obj.department = s['Department']
            section_obj.year = s['Year']
            section_obj.subject_id = s['Subject_ID']
            section_obj.subject_name = s['Subject_Name']
            section_obj.section = s['Section']
            section_obj.hour = s['Hour']
            section_obj.enrollment = s['Enrollment']
            section_obj.type = s['Type']
            section_obj.teacher = s['Teacher']
            section_obj.acceptable_roomtype = s['Room_Type']
            section_obj.isElective = s['Elective']
            section_obj.true_section = s['Section']
            section_objects.append(section_obj)
        else:
            for i in range(2):
                section_obj = SectionObject()
                section_obj.faculty = s['Faculty']
                section_obj.department = s['Department']
                section_obj.year = s['Year']
                section_obj.subject_id = s['Subject_ID']
                section_obj.subject_name = s['Subject_Name']
                section_obj.section = f"{s['Section']}_{i+1}"
                section_obj.hour = s['Hour'] / 2
                section_obj.enrollment = s['Enrollment']
                section_obj.type = s['Type']
                section_obj.teacher = s['Teacher']
                section_obj.acceptable_roomtype = s['Room_Type']
                section_obj.isElective = s['Elective']
                section_obj.true_section = s['Section']
                section_objects.append(section_obj)
    return section_objects

def process_teachers():
    teachers = database().readTeacher()
    teacher_objects = []
    for t in teachers:
        teacher_obj = TeacherObject()
        teacher_obj.name = t['Name']
        teacher_obj.unavailable_times = t['Unavailable_Time']
        teacher_objects.append(teacher_obj)
    return teacher_objects

def process_rooms():
    rooms = database().readRoom()
    room_objects = []
    for r in rooms:
        room_obj = RoomObject()
        room_obj.building = r['Building']
        room_obj.name = r['Room']
        room_obj.capacity = r['Capacity']
        room_obj.type = r['Room_Type']
        room_obj.faculty = r['Faculty']
        room_obj.department = r['Department']
        room_objects.append(room_obj)
    return room_objects

def process_exceptions():
    exceptions = database().readException()
    exception_list = []
    for e in exceptions:
        for t in e['Unavailable_Time']:
            exception = (e['Faculty'], e['Department'], e['Year'], t)
            exception_list.append(exception)
    return exception_list

def initiate(timelimit=300):
    rooms = process_rooms()
    teachers = process_teachers()
    sections = process_sections()
    exceptions = process_exceptions()
    result, status = generate_timetable(rooms, teachers, sections, exceptions, timelimit=timelimit)
    if status == 1:
        database().resetAssignment()
        output_dict = writeOutput(result, status, sections, rooms)
        # database().createAssignmentFromSolver(output_dict)
        print("Timetable generated successfully!")
    else:
        print("Failed to generate timetable.")

def writeOutput(timetable,status,sections,rooms,filePath = None):
    if(status != 1):
        return {"Status" : LpStatus[status]}
    assignments = []
    for s in sections:
        for t in Timeslot:
            for r in rooms:
                if timetable[(s.identifier(), t, r.identifier())].varValue == 1:
                    assignment = {
                        "subject": s.subject_id,
                        "section": s.true_section,
                        "building": r.building,
                        "room": r.name,
                        "time": t
                    }
                    assignments.append(assignment)
    database().createAssignment(assignments)

    if filePath is not None:
        with open(filePath, 'w', encoding='utf-8') as f:
            json.dump(assignments, f, ensure_ascii=False, indent=4)

    return assignments

if __name__ == "__main__":
    initiate(300)