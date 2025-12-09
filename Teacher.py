class Teacher:
    def __init__(self, teacher_ID, teacher_name, unavailable_timeslots, preferred_timeslots):
        self.teacher_ID = teacher_ID
        self.teacher_name = teacher_name
        self.unavailable_times = unavailable_timeslots
        self.preferred_times = preferred_timeslots