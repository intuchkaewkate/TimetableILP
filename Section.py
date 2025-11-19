import math

class Section:
    def __init__(self, subject_ID, section_ID, hour_length , enrollment_limit, teacher_List, acceptable_room_types, section_type):
        self.subject_ID = subject_ID
        self.section_ID = section_ID
        self.hour_length = hour_length
        self.enrollment_limit = enrollment_limit
        self.teacher_List = teacher_List
        self.acceptable_rooms = acceptable_room_types
        self.section_type = section_type
        self.slot_length = math.ceil(hour_length / 2)
        self.combined_ID = f"{self.subject_ID}_{self.section_ID}"