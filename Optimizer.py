from pulp import *
from Room import Room
from Teacher import Teacher
from Section import Section
from Timeslots_Enum import Timeslot as Timeslot, Days

def desirability_score(section, timeslot, room, teachers_dict):
    score = 1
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
    
    if (section.faculty_ID, section.year, timeslot) in student_exceptions_list:
        return False

    return True

def section_section_compatibility(section1, section2):
    if set(section1.teacher_List).intersection(set(section2.teacher_List)):
        # TODO: some section may share teachers but still be compatible
        return False
    for sec in section1.section_ID:
        if sec in section2.paired_section_ID:
            return False
    for sec in section2.section_ID:
        if sec in section1.paired_section_ID:
            return False
    return True

def generate_timetable(rooms, teachers, sections, student_exceptions_list = []):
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
        desirability_score(s, t, r, Teachers_Dict)
        for s in sections for t in Timeslot for r in rooms
    ) - (max_teacher_days * len(sections)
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
            
    # Saturday Limitation: last 2 timeslots cannot be used
    prob += (lpSum(
        section_timeslot_room[(s.combined_ID,t,r.combined_name)]
        for s in sections for r in rooms for t in [ts for ts in Timeslot if ts.value >= 34]) == 0,
             "Saturday_Last_2_Timeslots_Unavailable")
    
    # Assignment Restrictions
    for s in sections:
        # No crossing half-day boundary
        if s.slot_length == 2 or s.slot_length == 4:
            for t in Timeslot:  # Even timeslots only
                if t.value % 2 == 0:
                    for r in rooms:
                        prob += (section_timeslot_room[(s.combined_ID,Timeslot(t.value),r.combined_name)] ==
                                section_timeslot_room[(s.combined_ID,Timeslot(t.value+1),r.combined_name)],
                                    f"Section_{s.combined_ID}_NoHalfDayBoundary_Timeslot_{t}_Room_{r.combined_name}")
        # 4 hour sections must cannot use last timeslot of the day
        if s.hour_length == 4:
            prob += (lpSum(section_timeslot_room[(s.combined_ID,t,r.combined_name)]
                           for r in rooms for t in [ts for ts in Timeslot if ts.value % 6 == 4]) == 0,
                     f"Section_{s.combined_ID}_HourLength_4_NoLastTimeslot")
            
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
    prob.writeLP("Data/TimetableOptimization.lp")
    solver = PULP_CBC_CMD(msg=1, timeLimit=300)
    prob.solve(solver)
    print("Status:", LpStatus[prob.status])
    print(max_teacher_days.varValue)
    return section_timeslot_room

if __name__ == "__main__":

    import json

    with open('TestData/CS_Rooms.json', 'r', encoding='utf-8') as f:
        room_data = json.load(f)
        rooms = [Room(rd['Room_Name'], rd['Building_Name'], rd['Capacity'], rd['Room_Type']) for rd in room_data]

    with open('TestData/CS_Teachers.json', 'r', encoding='utf-8') as f:
        teacher_data = json.load(f)
        teachers = []
        for td in teacher_data:
            preferred_times = [Timeslot(int(ts)) for ts in td['preferred_times']]
            unavailable_times = [Timeslot(int(ts)) for ts in td['unavailable_times']]
            teacher = Teacher(td['name'], td['name'], unavailable_times, preferred_times)
            teachers.append(teacher)

    with open('TestData/CS_Sections.json', 'r', encoding='utf-8') as f:
        section_data = json.load(f)
        sections = []
        for sd in section_data:
            type = "Lecture" if sd['lect_or_prac'] == "ท" else "Lab"
            section = Section(sd['FACULTY_ID'], sd['DEPARTMENT_ID'], 0,
                            sd['subject_id'],[sd['section']], ['-'],sd['hour'],
                            sd['enrollments'],sd['teachers'],sd['acceptable_room_types'], type)
            sections.append(section)

    with open('TestData/CS_Student_Exceptions.json', 'r', encoding='utf-8') as f:
        student_exceptions_data = json.load(f)
        student_exceptions_list = []
        for sed in student_exceptions_data:
            faculty_ID = sed['FACULTY_ID']
            year = sed['YEAR']
            for ts in sed['Timeslots']:
                timeslot = Timeslot(int(ts))
                student_exceptions_list.append((faculty_ID, year, timeslot))

    # Generate Timetable
    timetable = generate_timetable(rooms, teachers, sections, student_exceptions_list)
    # Print the timetable
    for s in sections:
        for t in Timeslot:
            for r in rooms:
                if timetable[s.combined_ID,t,r.combined_name].varValue == 1:
                    print(f"Section {s.combined_ID}_{s.section_type} assigned to Timeslot {t.name} in Room {r.combined_name}")