import psycopg
import json

class database:
    def __init__(self):
        self.connection_details = "dbname=Timetable user=Timetable password=P@ssw0rd host=localhost port=5432"
    
    def connection_test(self):
        try:
            with psycopg.connect(self.connection_details) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT version();")
                    db_version = cur.fetchone()
                    print(f"Connected to database. Version: {db_version[0]}")
        except Exception as e:
            print(f"An error occurred: {e}")

    def get_connection(self):
        return psycopg.connect(self.connection_details)
    
    def writeResult(self, assignments):
        if not assignments:
            return
        for i in range (len(assignments)):
            assignment = assignments[i]
            subject = assignment['subject']
            sections = assignment['sections']
            timeslots = assignment['time']
            room = assignment['room']

            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    if i == 0:
                        cur.execute('TRUNCATE TABLE "TimetableDB"."assignments" RESTART IDENTITY;')
                    cur.execute(
                        "INSERT INTO \"TimetableDB\".\"assignments\" (subject, sections, timeslots, room) VALUES (%s, %s, %s, %s)",
                        (subject, sections, timeslots, room)
                    )
                conn.commit()

    def readResult(self):
        assignments = []
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute('SELECT subject, sections, timeslots, room, MAX(teachers) FROM "TimetableDB"."assignments" INNER JOIN "TimetableDB"."sections" ON "TimetableDB"."assignments".subject = "TimetableDB"."sections".subject_id GROUP BY subject, sections, room, timeslots;')
                rows = cur.fetchall()
                for row in rows:
                    assignment = {
                        'subject': row[0],
                        'sections': row[1],
                        'time': row[2],
                        'room': row[3],
                        'teachers': row[4]
                    }
                    assignments.append(assignment)
        return assignments
    
    def writeSections(self,sections):
        for i in range (len(sections)):
            section = sections[i]
            faculty_ID = section['คณะ']
            department_ID = section['ภาควิชา']
            year = int(section['ชั้นปี'])
            subject_ID = section['รหัสวิชา']
            section_ID = section['กลุ่มเรียน']
            paired_section_ID = section['กลุ่มจับคู่']
            hour = int(section['hour'])
            enroll = int(section['จำนวนนักศึกษา'])
            teacher = section['อาจารย์ผู้สอน']
            acceptable_room = section['Acceptable_Room_Types']
            type = section['ประเภท']
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    if i == 0:
                        cur.execute('TRUNCATE TABLE "TimetableDB"."sections" RESTART IDENTITY;')
                    cur.execute(
                        "INSERT INTO \"TimetableDB\".\"sections\" (faculty_id, department_id, year, subject_id, section_id, paired_section_id, hour, enrollment, teachers, acceptable_roomtypes, type) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                        (faculty_ID,department_ID,year,subject_ID,section_ID,paired_section_ID,hour,enroll,teacher,acceptable_room,type)
                    )
                conn.commit()

    def readSections(self):
        sections = []
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute('SELECT faculty_id, department_id, year, subject_id, section_id, paired_section_id, hour, enrollment, teachers, acceptable_roomtypes, type FROM "TimetableDB"."sections";')
                rows = cur.fetchall()
                for row in rows:
                    section = {
                        'คณะ': row[0],
                        'ภาควิชา': row[1],
                        'ชั้นปี': row[2],
                        'รหัสวิชา': row[3],
                        'กลุ่มเรียน': row[4],
                        'กลุ่มจับคู่': row[5],
                        'hour': row[6],
                        'จำนวนนักศึกษา': row[7],
                        'อาจารย์ผู้สอน': row[8],
                        'Acceptable_Room_Types': row[9],
                        'ประเภท': row[10]
                    }
                    sections.append(section)
        return sections
    
    def writeRooms(self,rooms):
        for i in range (len(rooms)):
            room = rooms[i]
            room_name = room['Room_Name']
            building_name = room['Building_Name']
            capacity = int(room['Capacity'])
            room_type = room['Room_Type']
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    if i == 0:
                        cur.execute('TRUNCATE TABLE "TimetableDB"."rooms" RESTART IDENTITY;')
                    cur.execute(
                        "INSERT INTO \"TimetableDB\".\"rooms\" (room_name, building_name, capacity, room_type) VALUES (%s, %s, %s, %s)",
                        (room_name, building_name, capacity, room_type)
                    )
                conn.commit()
        
    def readRooms(self):
        rooms = []
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute('SELECT room_name, building_name, capacity, room_type FROM "TimetableDB"."rooms";')
                rows = cur.fetchall()
                for row in rows:
                    room = {
                        'Room_Name': row[0],
                        'Building_Name': row[1],
                        'Capacity': row[2],
                        'Room_Type': row[3]
                    }
                    rooms.append(room)
        return rooms

    def writeTeachers(self,teachers):
        for i in range (len(teachers)):
            teacher = teachers[i]
            name = teacher['name']
            preferred_timeslots = teacher['preferred_times']
            unavailable_timeslots = teacher['unavailable_times']
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    if i == 0:
                        cur.execute('TRUNCATE TABLE "TimetableDB"."teachers" RESTART IDENTITY;')
                    cur.execute(
                        "INSERT INTO \"TimetableDB\".\"teachers\" (name, preferred_times, unavailable_times) VALUES (%s, %s, %s)",
                        (name, preferred_timeslots, unavailable_timeslots)
                    )
                conn.commit()

    def readTeachers(self):
        teachers = []
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute('SELECT name, preferred_times, unavailable_times FROM "TimetableDB"."teachers";')
                rows = cur.fetchall()
                for row in rows:
                    teacher = {
                        'name': row[0],
                        'preferred_times': row[1],
                        'unavailable_times': row[2]
                    }
                    teachers.append(teacher)
        return teachers
    
    def writeExceptions(self,exceptions):
        for i in range (len(exceptions)):
            exception = exceptions[i]
            department_ID = exception['DEPARTMENT_ID']
            year = int(exception['YEAR'])
            timeslots = exception['Timeslots']
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    if i == 0:
                        cur.execute('TRUNCATE TABLE "TimetableDB"."student_exceptions" RESTART IDENTITY;')
                    cur.execute(
                        "INSERT INTO \"TimetableDB\".\"student_exceptions\" (department_id, year, timeslots) VALUES (%s, %s, %s)",
                        (department_ID, year, timeslots)
                    )
                conn.commit()

    def readExceptions(self):
        exceptions = []
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute('SELECT department_id, year, timeslots FROM "TimetableDB"."student_exceptions";')
                rows = cur.fetchall()
                for row in rows:
                    exception = {
                        'DEPARTMENT_ID': row[0],
                        'YEAR': row[1],
                        'Timeslots': row[2]
                    }
                    exceptions.append(exception)
        return exceptions

if __name__ == "__main__":
    db = database()
    sections = db.readSections()
    with open("TestData/sectionsReadTest.json", "w", encoding="utf-8") as f:
        json.dump(sections, f, ensure_ascii=False, indent=4)

    rooms = db.readRooms()
    with open("TestData/roomsReadTest.json", "w", encoding="utf-8") as f:
        json.dump(rooms, f, ensure_ascii=False, indent=4)

    teachers = db.readTeachers()
    with open("TestData/teachersReadTest.json", "w", encoding="utf-8") as f:
        json.dump(teachers, f, ensure_ascii=False, indent=4)

    exceptions = db.readExceptions()
    with open("TestData/exceptionsReadTest.json", "w", encoding="utf-8") as f:
        json.dump(exceptions, f, ensure_ascii=False, indent=4)

    result = db.readResult()
    with open("TestData/assignmentsReadTest.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=4)