class Room:
    def combine_name(building_name, room_name):
        return f"{building_name}_{room_name}"

    def __init__(self, room_name, building_name, capacity, room_type):
        self.room_name = room_name
        self.building_name = building_name
        self.capacity = capacity
        self.room_type = room_type
        self.combined_name = Room.combine_name(building_name, room_name)