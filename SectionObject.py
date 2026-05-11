import math


class SectionObject:
    def __init__(self):
        self.faculty = None
        self.department = None
        self.year = None
        self.subject_id = None
        self.subject_name = None
        self.section = None
        self.hour = None
        self.enrollment = None
        self.type = None
        self.teacher = None
        self.acceptable_roomtype = None
        self.isElective = False
        self.true_section = None

    def slot(self):
        return math.ceil(self.hour / 2) 
    
    def identifier(self):
        return f"{self.subject_id}, {self.section}"
    
    def __str__(self):
        return self.identifier()