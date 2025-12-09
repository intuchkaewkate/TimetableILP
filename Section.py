import math

class Section:
    def __init__(self, faculty_ID, department_ID, year , subject_ID, section_ID, paired_section_ID, hour_length , enrollment_limit, teacher_List, acceptable_room_types, section_type, discriminator = ""):
        self.faculty_ID = faculty_ID
        self.department_ID = department_ID
        self.year = year
        self.subject_ID = subject_ID
        self.section_ID = section_ID
        self.paired_section_ID = paired_section_ID
        self.hour_length = hour_length
        self.enrollment_limit = enrollment_limit
        self.teacher_List = teacher_List
        self.acceptable_rooms = acceptable_room_types
        self.section_type = section_type
        if int(self.hour_length) <= 4:
            self.slot_length = math.ceil(float(hour_length) / 2)
        else:
            self.slot_length = 4
        self.combined_ID = subject_ID
        for sec in section_ID:
            self.combined_ID = f"{self.combined_ID}_{sec}"
        self.combined_ID = f"{self.combined_ID}{discriminator}"