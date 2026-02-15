from pulp import *
from Room import Room
from Teacher import Teacher
from Section import Section
from Timeslots_Enum import Timeslot as Timeslot, Days
from Database import database

def desirability_score(section, timeslot, room, teachers_dict):
    score = 0
    for teacher in section.teacher_List:
        teacher_obj = teachers_dict[teacher]
        if timeslot in teacher_obj.preferred_times:
            score += 1

    # Logic goes here to calculate score based on section, timeslot, room, and teacher preferences.
    return score

def section_room_compatibility(section, room):
    return (room.room_type in section.acceptable_rooms) and (room.capacity >= section.enrollment_limit)

def section_timeslot_compatibility(section, timeslot, student_exceptions_list,teachers_dict):
    section_teachers = section.teacher_List
    for teacher in section_teachers:
        teacher_obj = teachers_dict[teacher]
        if timeslot in teacher_obj.unavailable_times:
            return False
    
    if (section.department_ID, section.year, timeslot) in student_exceptions_list:
        return False

    if (section.hour_length == 4 and timeslot.value % 6 == 4) or timeslot.value >= 34:
        return False

    return True

def section_section_compatibility(section1, section2):
    if set(section1.teacher_List).intersection(set(section2.teacher_List)):
        # TODO: some section may share teachers but still be compatible
        return False
    if section1.department_ID == section2.department_ID and section1.year == section2.year:
        if section1.subject_ID != section2.subject_ID:
            if section1.year == 0:
                return True
            else:
                return False
        else:
            if set(section1.section_ID).intersection(set(section2.paired_section_ID)) or set(section2.section_ID).intersection(set(section1.paired_section_ID)):
                return False
            else:
                return True
    return True

def generate_timetable(rooms, teachers, sections, student_exceptions_list = [], timelimit = 300, max_days_weight = 50, preference_weight = 1):
    # take lists of Room, Teacher, and Section objects as input

    # create dict of all data
    Rooms_Dict = {r.combined_name: r for r in rooms}
    Teachers_Dict = {t.teacher_name: t for t in teachers}
    Sections_Dict = {s.combined_ID: s for s in sections}
    
    # Create the LP problem
    prob = LpProblem("Timetable_Optimization", LpMaximize)

    # Decision Variables - General Assignments
    section_timeslot_room = LpVariable.dicts("Section_Timeslot_Room",
                                              ((s.combined_ID, t, r.combined_name)
                                               for s in sections for t in Timeslot for r in rooms),
                                              cat='Binary')
    
    # Linked Variables - Count of assigned sections of each teacher in each timeslot
    teacher_timeslot_count = LpVariable.dicts("Teacher_Timeslot_Count",
                                              ((teacher.teacher_name, t) 
                                               for teacher in teachers for t in Timeslot),
                                              lowBound=0, cat='Integer')
    
    # Linking
    for teacher in teachers:
        for t in Timeslot:
            prob += (teacher_timeslot_count[(teacher.teacher_name,t)] ==
                     lpSum(section_timeslot_room[(s.combined_ID, t, r.combined_name)]
                            for s in sections if teacher.teacher_name in s.teacher_List
                            for r in rooms), 
                     f"Link_Teacher_{teacher.teacher_name}_Timeslot_{t}")
            
    # Linked Variables - The day each teacher works
    teacher_day_work = LpVariable.dicts("Teacher_Day_Work",
                                        ((teacher.teacher_name, d) for teacher in teachers for d in Days),
                                        cat='Binary')
    
    # Linking
    for teacher in teachers:
        for d in Days:
            # Make sure it is 1 if the teacher has any timeslot assigned that day
            prob += (teacher_day_work[(teacher.teacher_name,d)] * len(sections) >= lpSum(
                teacher_timeslot_count[(teacher.teacher_name,t)]
                for t in Timeslot if t.value in range(d.value * 6, (d.value + 1) * 6)),
                     f"Link_Teacher_{teacher.teacher_name}_Day_{d}")
            
            # No need to explicitly link the other way since objective function benefits from minimizing days worked
    
    # Linked Variable - Maximum number of days any teacher works
    max_teacher_days = LpVariable("Max_Teacher_Days", lowBound=0, cat='Integer')

    # Linking
    for teacher in teachers:
        # Make sure max_teacher_days is at least the days worked by each teacher
        prob += (lpSum(teacher_day_work[(teacher.teacher_name,d)] for d in Days) <= max_teacher_days,
                 f"Link_Max_Days_Teacher_{teacher.teacher_name}")
        
        # No need to explicitly link the other way since objective function benefits from minimizing max days worked

    # Objective Function - Maximize quality of timetable
    # Goal:
    # 1. The lower the maximum number of days any teacher works, the better.
    # 2. The higher the desirability score of assigned timeslots and rooms, the better.

    prob += lpSum(
        section_timeslot_room[(s.combined_ID, t, r.combined_name)] *
        desirability_score(s, t, r, Teachers_Dict) * preference_weight
        for s in sections for t in Timeslot for r in rooms
    ) - (max_teacher_days * max_days_weight
    ), "Total_Desirability_Score_Minimize_Max_Teacher_Days"

    # Constraints

    # Each section must be assigned to the required number of timeslots
    for s in sections:
        prob += (lpSum(section_timeslot_room[(s.combined_ID,t,r.combined_name)]
                       for r in rooms for t in Timeslot) == s.slot_length,
                 f"Section_{s.combined_ID}_Required_Timeslots")

    # Each room can only host at most one section at a time
    for r in rooms:
        for t in Timeslot:
            prob += (lpSum(section_timeslot_room[(s.combined_ID,t,r.combined_name)]
                           for s in sections) <= 1,
                     f"Room_{r.combined_name}_Timeslot_{t}_Uniqueness")
            
    # Each section must be assigned to at most one room at a time
    for s in sections:
        for t in Timeslot:
            prob += (lpSum(section_timeslot_room[(s.combined_ID,t,r.combined_name)]
                           for r in rooms) <= 1,
                     f"Section_{s.combined_ID}_Timeslot_{t}_Uniqueness")
    
    # Assignment Restrictions
    for s in sections:
        # No crossing half-day or evening boundary
        if s.slot_length == 2:
            for t in Timeslot:  # Even timeslots only
                if t.value % 2 == 0:
                    for r in rooms:
                        prob += (section_timeslot_room[(s.combined_ID,Timeslot(t.value),r.combined_name)] ==
                                section_timeslot_room[(s.combined_ID,Timeslot(t.value+1),r.combined_name)],
                                    f"Section_{s.combined_ID}_NoHalfDayBoundary_Timeslot_{t}_Room_{r.combined_name}")
            
    # Section-Room Compatibility
    for s in sections:
        for r in rooms:
            if not section_room_compatibility(s, r):
                prob += (lpSum(section_timeslot_room[(s.combined_ID, t, r.combined_name)] for t in Timeslot) == 0,
                         f"Section_{s.combined_ID}_Room_{r.combined_name}_Incompatibility")
                    
    # Section-Timeslot Compatibility
    for s in sections:
        for t in Timeslot:
            if not section_timeslot_compatibility(s, t, student_exceptions_list, Teachers_Dict):
                prob += (lpSum(section_timeslot_room[(s.combined_ID,t,r.combined_name)] for r in rooms) == 0,
                         f"Section_{s.combined_ID}_Timeslot_{t}_Incompatibility")
                    
    # Section-Section Compatibility
    for i in range(len(sections)):
        for j in range(i + 1, len(sections)):
            s1 = sections[i]
            s2 = sections[j]
            if not section_section_compatibility(s1, s2):
                for t in Timeslot:
                    prob += (lpSum(section_timeslot_room[(s1.combined_ID,t,r.combined_name)] for r in rooms) +
                             lpSum(section_timeslot_room[(s2.combined_ID,t,r.combined_name)] for r in rooms) <= 1,
                                f"Section_{s1.combined_ID}_Section_{s2.combined_ID}_Timeslot_{t}_Incompatibility")
                    
    # Solve the problem
    solver = PULP_CBC_CMD(msg=1, timeLimit=timelimit)
    prob.solve(solver)
    print("Status:", LpStatus[prob.status])
    print(max_teacher_days.varValue)
    return section_timeslot_room, prob.status

def parseSections(file):
    sections_data = file
    sections = []
    for section in sections_data:
        faculty_ID = section['คณะ']
        department_ID = section['ภาควิชา']
        year = int(section['ชั้นปี'])
        subject_ID = section['รหัสวิชา']
        section_ID = [section['กลุ่มเรียน']]
        paired_section_ID = [section['กลุ่มจับคู่']]
        hour = int(section['hour'])
        enroll = int(section['จำนวนนักศึกษา'])
        teacher = section['อาจารย์ผู้สอน']
        acceptable_room = section['Acceptable_Room_Types']
        type = section['ประเภท']
        if hour <= 4:
            section_obj = Section(
                faculty_ID=faculty_ID,
                department_ID=department_ID,
                year=year,
                subject_ID=subject_ID,
                section_ID=section_ID,
                paired_section_ID=paired_section_ID,
                hour_length=hour,
                enrollment_limit=enroll,
                teacher_List=teacher,
                acceptable_room_types=acceptable_room,
                section_type=type
            )
            sections.append(section_obj)
        else:
            hour = hour/2
            section_obj1 = Section(
                faculty_ID=faculty_ID,
                department_ID=department_ID,
                year=year,
                subject_ID=subject_ID,
                section_ID=section_ID,
                paired_section_ID=paired_section_ID,
                hour_length=hour,
                enrollment_limit=enroll,
                teacher_List=teacher,
                acceptable_room_types=acceptable_room,
                section_type=type,
                discriminator='_1'
            )
            section_obj2 = Section(
                faculty_ID=faculty_ID,
                department_ID=department_ID,
                year=year,
                subject_ID=subject_ID,
                section_ID=section_ID,
                paired_section_ID=paired_section_ID,
                hour_length=hour,
                enrollment_limit=enroll,
                teacher_List=teacher,
                acceptable_room_types=acceptable_room,
                section_type=type,
                discriminator='_2'
            )
            sections.append(section_obj1)
            sections.append(section_obj2)
    return sections

def parseTeacher(file):
    teacher_data = file
    teachers = []
    for td in teacher_data:
        preferred_times = [Timeslot(int(ts)) for ts in td['preferred_times']]
        unavailable_times = [Timeslot(int(ts)) for ts in td['unavailable_times']]
        teacher = Teacher(td['name'], td['name'], unavailable_times, preferred_times)
        teachers.append(teacher)
    return teachers

def parseRooms(file):
    room_data = file
    rooms = []
    for rd in room_data:
        name = rd['Room_Name']
        building = rd['Building_Name']
        size = rd['Capacity']
        type = rd['Room_Type']
        room = Room(name,building,size,type)
        rooms.append(room)
    return rooms

def parseExceptions(file):
    student_exceptions_data = file
    student_exceptions_list = []
    for sed in student_exceptions_data:
        faculty_ID = sed['DEPARTMENT_ID']
        year = sed['YEAR']
        for ts in sed['Timeslots']:
            timeslot = Timeslot(int(ts))
            student_exceptions_list.append((faculty_ID, year, timeslot))
    return student_exceptions_list

def writeOutput(timetable,status,sections,rooms,filePath = None):
    if(status != 1):
        return {"Status" : LpStatus[status]}
    assignments = []
    for s in sections:
        assignment = {}
        assignment['subject'] = s.subject_ID
        assignment['sections'] = s.section_ID
        selected_time = []
        for t in Timeslot:
            for r in rooms:
                if timetable[(s.combined_ID, t, r.combined_name)].varValue == 1:
                    selected_time.append(t.value)
                    selected_room = r.combined_name
        assignment['time'] = selected_time
        assignment['room'] = selected_room
        assignments.append(assignment)

    if filePath is not None:
        with open(filePath, 'w', encoding='utf-8') as f:
            json.dump(assignments, f, ensure_ascii=False, indent=4)

    return assignments

def verifyTimetable(timetable,sections,rooms,teachers,exceptions):
    teachers_dict = {t.teacher_name: t for t in teachers}
    for section in sections:
        for timeslot in Timeslot:
            for room in rooms:
                if(timetable[(section.combined_ID, timeslot, room.combined_name)].varValue == 1):
                    if not section_room_compatibility(section,room):
                        return False
                    if not section_timeslot_compatibility(section,timeslot,exceptions,teachers_dict):
                        return False
    for timeslot in Timeslot:
        sections_in_slot = []
        for section in sections:
            for room in rooms:
                if timetable[(section.combined_ID, timeslot, room.combined_name)].varValue == 1 and section not in sections_in_slot:
                    sections_in_slot.append(section)
                    if timeslot.value > Timeslot.Sat_4.value:
                        return False
                    if timeslot.value % 6 > 3 and section.hour_length >= 4:
                        return False
        for i in range(len(sections_in_slot)):
            for j in range(i + 1, len(sections_in_slot)):
                s1 = sections_in_slot[i]
                s2 = sections_in_slot[j]
                if not section_section_compatibility(s1,s2):
                    return False
    return True

def findBadAssignments(assignments, sections, teachers):
    teachers_dict = {t.teacher_name: t for t in teachers}
    bad_assignments_list = []
    for assignment in assignments:
        subject = assignment['subject']
        section_IDs = assignment['sections']
        timeslots = assignment['time']
        # find teacher who teaches this section
        for s in sections:
            if s.subject_ID == subject and s.section_ID == section_IDs:
                section_obj = s
                break
        teachers = section_obj.teacher_List
        for teacher_name in teachers:
            teacher_obj = teachers_dict[teacher_name]
            if teacher_obj.preferred_times:
                for ts in timeslots:
                    timeslot = Timeslot(ts)
                    if timeslot not in teacher_obj.preferred_times:
                        bad_assignments_list.append({
                            'teacher': teacher_name,
                            'preference': teacher_obj.preferred_times,
                            'subject': subject,
                            'sections': section_IDs,
                            'time': timeslots,
                            'room': assignment['room']
                        })
    return bad_assignments_list
    


if __name__ == "__main__":

    import json

    db = database()

    with open('TestData/CS_Rooms.json', 'r', encoding='utf-8') as f:
        rooms = parseRooms(json.load(f))

    with open('TestData/Full_Teachers.json', 'r', encoding='utf-8') as f:
        teachers = parseTeacher(json.load(f))

    sections = parseSections(db.readSections())

    with open('TestData/CS_Student_Exceptions.json', 'r', encoding='utf-8') as f:
        student_exceptions_list = parseExceptions(json.load(f))

    # Generate Timetable
    timetable,status = generate_timetable(rooms, teachers, sections, student_exceptions_list, timelimit=300)

    db = database()

    db.writeResult(writeOutput(timetable,status,sections,rooms,'TestResult/Test.json'))

    print(verifyTimetable(timetable,sections,rooms,teachers,student_exceptions_list))