class ReservedSection:
    def __init__(self, faculty_ID, department_ID, year , subject_ID, section_ID, teacher_List,rooms,timeslots):
        self.faculty_ID = faculty_ID
        self.department_ID = department_ID
        self.year = year
        self.subject_ID = subject_ID
        self.section_ID = section_ID
        self.teacher_List = teacher_List
        self.rooms = rooms
        self.timeslots = timeslots
        self.combined_ID = f"{self.subject_ID}_{self.section_ID}"

