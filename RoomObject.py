class RoomObject:
    def __init__(self):
        self.building = None
        self.name = None
        self.capacity = None
        self.type = None
        self.faculty = None
        self.department = None

    def identifier(self):
        return f"{self.building} {self.name}"
    
    def __str__(self):
        return self.identifier()