class Room:
    def __init__(self, room_name, building_name, capacity, room_type):
        self.room_name = room_name
        self.building_name = building_name
        self.capacity = capacity
        self.room_type = room_type
        self.combined_name = f"{self.building_name}_{self.room_name}"