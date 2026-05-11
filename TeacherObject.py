class TeacherObject:
    def __init__(self):
        self.name = None
        self.unavailable_times = None

    def identifier(self):
        return self.name
    
    def __str__(self):
        return self.identifier()