from pulp import *
from Room import Room
from Teacher import Teacher
from Section import Section
from Timeslots_Enum import Timeslot, Days

def desirability_score(section, timeslot, room):
    score = 0
    # Logic goes here to calculate score based on section, timeslot, room, and teacher preferences.
    return score

def section_room_compatibility(section, room):
    return ((room.room_type in section.acceptable_rooms) and (room.capacity >= section.enrollment_limit))

def section_timeslot_compatibility(section, timeslot):
    section_teachers = section.teacher_List
    for teacher in section_teachers:
        if timeslot in teacher.unavailable_times:
            return False
    # Extra logic goes here if needed
    return True

def section_section_compatibility(section1, section2):
    if (section1.section_type == "Lab" or section2.section_type == "Lab"):
        return False
    # Extra logic goes here if needed
    return True

def generate_timetable(rooms, teachers, sections):
    # take lists of Room, Teacher, and Section objects as input
    
    # Create the LP problem
    prob = LpProblem("Timetable_Optimization", LpMaximize)

    # Decision Variables - General Assignments
    section_timeslot_room = LpVariable.dicts("Section_Timeslot_Room",
                                              ((s.combined_ID, t, r.combined_name)
                                               for s in sections for t in Timeslot.value for r in rooms),
                                              cat='Binary')
    
    # Linked Variables - Count of assigned sections of each teacher in each timeslot
    teacher_timeslot_count = LpVariable.dicts("Teacher_Timeslot_Count",
                                              ((teacher.name, t) for teacher in teachers for t in Timeslot.value),
                                              lowBound=0, cat='Integer')
    
    # Linking
    for teacher in teachers:
        for t in Timeslot.value:
            prob += (teacher_timeslot_count[teacher.name][t] ==
                     lpSum(section_timeslot_room[(s.combined_ID, t, r.combined_name)]
                            for s in sections if teacher.name in s.teacher_List
                            for r in rooms), 
                     f"Link_Teacher_{teacher.name}_Timeslot_{t}")
            
    # Linked Variables - The day each teacher works
    teacher_day_work = LpVariable.dicts("Teacher_Day_Work",
                                        ((teacher.name, d) for teacher in teachers for d in Days.value),
                                        cat='Binary')
    
    # Linking
    for teacher in teachers:
        for d in Days.value:
            # Make sure it is 1 if the teacher has any timeslot assigned that day
            prob += (teacher_day_work[teacher.name][d] * len(sections) >= lpSum(
                teacher_timeslot_count[teacher.name][t]
                for t in range(d * 6, (d + 1) * 6)),
                     f"Link_Teacher_{teacher.name}_Day_{d}")
            
            # No need to explicitly link the other way since objective function benefits from minimizing days worked
    
    # Linked Variable - Maximum number of days any teacher works
    max_teacher_days = LpVariable("Max_Teacher_Days", lowBound=0, cat='Integer')

    # Linking
    for teacher in teachers:
        # Make sure max_teacher_days is at least the days worked by each teacher
        prob += (lpSum(teacher_day_work[teacher.name][d] for d in Days.value) <= max_teacher_days,
                 f"Link_Max_Days_Teacher_{teacher.name}")
        
        # No need to explicitly link the other way since objective function benefits from minimizing max days worked

    # Objective Function - Maximize quality of timetable
    # Goal:
    # 1. The lower the maximum number of days any teacher works, the better.
    # 2. The higher the desirability score of assigned timeslots and rooms, the better.

    prob += lpSum(
        ((section_timeslot_room[s.combined_ID][t][r.combined_name] * desirability_score(s, t, r)) 
         for s in sections for t in Timeslot.value() for r in rooms)/
        (max(max_teacher_days, 1))
    )
