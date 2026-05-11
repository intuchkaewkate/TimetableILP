import psycopg

class database:
    def __init__(self, schema_name="Data"):
        self.connection_details = "dbname=Timetable user=Timetable password=P@ssw0rd host=localhost port=5432"
        self.schema = schema_name
    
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

    # ==========================================
    # Helper Functions (จัดการ Foreign Keys)
    # ==========================================
    def get_or_create_department(self, cur, faculty, department):
        cur.execute(f'SELECT id FROM "{self.schema}"."department" WHERE faculty = %s AND department = %s', (faculty, department))
        row = cur.fetchone()
        if row: return row[0]
        cur.execute(f'INSERT INTO "{self.schema}"."department" (faculty, department) VALUES (%s, %s) RETURNING id', (faculty, department))
        return cur.fetchone()[0]

    def get_or_create_teacher(self, cur, name):
        cur.execute(f'SELECT id FROM "{self.schema}"."teacher" WHERE name = %s', (name,))
        row = cur.fetchone()
        if row: return row[0]
        cur.execute(f'INSERT INTO "{self.schema}"."teacher" (name) VALUES (%s) RETURNING id', (name,))
        return cur.fetchone()[0]

    def get_or_create_room_type(self, cur, room_type):
        cur.execute(f'SELECT id FROM "{self.schema}"."room_type" WHERE type = %s', (room_type,))
        row = cur.fetchone()
        if row: return row[0]
        cur.execute(f'INSERT INTO "{self.schema}"."room_type" (type) VALUES (%s) RETURNING id', (room_type,))
        return cur.fetchone()[0]

    def get_or_create_year(self, cur, year):
        cur.execute(f'SELECT year FROM "{self.schema}"."year" WHERE year = %s', (year,))
        row = cur.fetchone()
        if row: return row[0]
        cur.execute(f'INSERT INTO "{self.schema}"."year" (year) VALUES (%s) RETURNING year', (year,))
        return cur.fetchone()[0]

    # ==========================================
    # SECTION CRUD
    # ==========================================
    def createSection(self, data_dict):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                department_id = self.get_or_create_department(cur, data_dict['Faculty'], data_dict['Department'])

                cur.execute(
                    f'''
                    INSERT INTO "{self.schema}"."section"
                    ("subject_id", "subject_name", "department_id", "section", "hour", "type", "enrollment", "elective")
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id
                    ''',
                    (data_dict['Subject_ID'], data_dict['Subject_Name'], department_id, data_dict['Section'], data_dict['Hour'], data_dict['Type'], data_dict['Enrollment'], data_dict['Elective'])
                )
                section_id = cur.fetchone()[0]

                # รองรับกรณีที่ Year ส่งมาเป็น String ตัวเดียว หรือเป็น List ก็ได้
                years = data_dict['Year'] if isinstance(data_dict['Year'], list) else [data_dict['Year']]
                for year in years:
                    y_id = self.get_or_create_year(cur, int(year))
                    cur.execute(f'INSERT INTO "{self.schema}"."section_year" (section_id, year) VALUES (%s, %s)', (section_id, y_id))

                for teacher in data_dict['Teacher']:
                    t_id = self.get_or_create_teacher(cur, teacher)
                    cur.execute(f'INSERT INTO "{self.schema}"."section_teacher" (section_id, teacher_id) VALUES (%s, %s)', (section_id, t_id))

                room_types = data_dict['Room_Type'] if isinstance(data_dict['Room_Type'], list) else [data_dict['Room_Type']]
                for rt in room_types:
                    rt_id = self.get_or_create_room_type(cur, rt)
                    cur.execute(f'INSERT INTO "{self.schema}"."section_room_type" (section_id, room_type_id) VALUES (%s, %s)', (section_id, rt_id))

    def sectionExist(self, subject_id, section):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'SELECT COUNT(*) FROM "{self.schema}"."section" WHERE subject_id = %s AND section = %s', (subject_id, section))
                return cur.fetchone()[0] > 0
            
    def sectionExistByID(self, identity):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'SELECT COUNT(*) FROM "{self.schema}"."section" WHERE id = %s', (identity,))
                return cur.fetchone()[0] > 0

    def updateSection(self, data_dict):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'SELECT id FROM "{self.schema}"."section" WHERE subject_id = %s AND section = %s', (data_dict['Subject_ID'], data_dict['Section']))
                row = cur.fetchone()
                if not row: return
                section_id = row[0]
                
                department_id = self.get_or_create_department(cur, data_dict['Faculty'], data_dict['Department'])
                
                cur.execute(
                    f'''
                    UPDATE "{self.schema}"."section" SET subject_name = %s, department_id = %s, type = %s, hour = %s, enrollment = %s, elective = %s
                    WHERE id = %s
                    ''',
                    (data_dict['Subject_Name'], department_id, data_dict['Type'], data_dict['Hour'], data_dict['Enrollment'], data_dict['Elective'], section_id)
                )

                # Reset and Re-insert relations
                cur.execute(f'DELETE FROM "{self.schema}"."section_year" WHERE section_id = %s', (section_id,))
                cur.execute(f'DELETE FROM "{self.schema}"."section_teacher" WHERE section_id = %s', (section_id,))
                cur.execute(f'DELETE FROM "{self.schema}"."section_room_type" WHERE section_id = %s', (section_id,))

                years = data_dict['Year'] if isinstance(data_dict['Year'], list) else [data_dict['Year']]
                for year in years:
                    y_id = self.get_or_create_year(cur, int(year))
                    cur.execute(f'INSERT INTO "{self.schema}"."section_year" (section_id, year) VALUES (%s, %s)', (section_id, y_id))

                for teacher in data_dict['Teacher']:
                    t_id = self.get_or_create_teacher(cur, teacher)
                    cur.execute(f'INSERT INTO "{self.schema}"."section_teacher" (section_id, teacher_id) VALUES (%s, %s)', (section_id, t_id))

                room_types = data_dict['Room_Type'] if isinstance(data_dict['Room_Type'], list) else [data_dict['Room_Type']]
                for rt in room_types:
                    rt_id = self.get_or_create_room_type(cur, rt)
                    cur.execute(f'INSERT INTO "{self.schema}"."section_room_type" (section_id, room_type_id) VALUES (%s, %s)', (section_id, rt_id))
    
    def deleteSection(self, identity):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'DELETE FROM "{self.schema}"."assignment" WHERE section_id = %s', (identity,))
                cur.execute(f'DELETE FROM "{self.schema}"."section_year" WHERE section_id = %s', (identity,))
                cur.execute(f'DELETE FROM "{self.schema}"."section_teacher" WHERE section_id = %s', (identity,))
                cur.execute(f'DELETE FROM "{self.schema}"."section_room_type" WHERE section_id = %s', (identity,))
                cur.execute(f'DELETE FROM "{self.schema}"."section" WHERE id = %s', (identity,))
    
    def readSection(self):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'''
                    SELECT s.id, s.subject_id, s.subject_name, d.department, d.faculty, s.section, s.type, s.hour, s.enrollment, s.elective
                    FROM "{self.schema}"."section" s JOIN "{self.schema}"."department" d ON s.department_id = d.id ORDER BY s.id;
                ''')
                rows = cur.fetchall()
                sections = []
                for row in rows:
                    section_id = row[0]
                    
                    cur.execute(f'SELECT year FROM "{self.schema}"."section_year" WHERE section_id = %s', (section_id,))
                    years = [y[0] for y in cur.fetchall()]

                    cur.execute(f'SELECT rt.type FROM "{self.schema}"."section_room_type" srt JOIN "{self.schema}"."room_type" rt ON srt.room_type_id = rt.id WHERE srt.section_id = %s', (section_id,))
                    room_types = [r[0] for r in cur.fetchall()]

                    cur.execute(f'SELECT t.name FROM "{self.schema}"."section_teacher" st JOIN "{self.schema}"."teacher" t ON st.teacher_id = t.id WHERE st.section_id = %s', (section_id,))
                    teachers = [t[0] for t in cur.fetchall()]

                    sections.append({
                        'ID': row[0], 'Subject_ID': row[1], 'Subject_Name': row[2], 'Department': row[3], 'Faculty': row[4],
                        'Section': row[5], 'Year': years, 'Type': row[6], 'Hour': row[7], 'Enrollment': row[8],
                        'Room_Type': room_types, 'Teacher': teachers, 'Elective': row[9]
                    })
        return sections
    
    def resetSection(self):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'TRUNCATE TABLE "{self.schema}"."section" RESTART IDENTITY CASCADE;')
            conn.commit()

    # ==========================================
    # ROOM CRUD
    # ==========================================
    def createRoom(self, data_dict):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                department_id = self.get_or_create_department(cur, data_dict['Faculty'], data_dict['Department'])

                cur.execute(
                    f'INSERT INTO "{self.schema}"."room" (room, building, capacity, department_id) VALUES (%s, %s, %s, %s) RETURNING id',
                    (data_dict['Room'], data_dict['Building'], data_dict['Capacity'], department_id)
                )
                room_id = cur.fetchone()[0]

                room_types = data_dict['Room_Type'] if isinstance(data_dict['Room_Type'], list) else [data_dict['Room_Type']]
                for rt in room_types:
                    rt_id = self.get_or_create_room_type(cur, rt)
                    cur.execute(f'INSERT INTO "{self.schema}"."room_room_type" (room_id, room_type_id) VALUES (%s, %s)', (room_id, rt_id))

    def roomExist(self, room_name, building_name):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'SELECT COUNT(*) FROM "{self.schema}"."room" WHERE room = %s AND building = %s', (room_name, building_name))
                return cur.fetchone()[0] > 0
            
    def roomExistByID(self, identity):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'SELECT COUNT(*) FROM "{self.schema}"."room" WHERE id = %s', (identity,))
                return cur.fetchone()[0] > 0
            
    def updateRoom(self, data_dict):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'SELECT id FROM "{self.schema}"."room" WHERE room = %s AND building = %s', (data_dict['Room'], data_dict['Building']))
                row = cur.fetchone()
                if not row: return
                room_id = row[0]

                department_id = self.get_or_create_department(cur, data_dict['Faculty'], data_dict['Department'])
                
                cur.execute(
                    f'UPDATE "{self.schema}"."room" SET capacity = %s, department_id = %s WHERE id = %s',
                    (data_dict['Capacity'], department_id, room_id)
                )

                cur.execute(f'DELETE FROM "{self.schema}"."room_room_type" WHERE room_id = %s', (room_id,))
                
                room_types = data_dict['Room_Type'] if isinstance(data_dict['Room_Type'], list) else [data_dict['Room_Type']]
                for rt in room_types:
                    rt_id = self.get_or_create_room_type(cur, rt)
                    cur.execute(f'INSERT INTO "{self.schema}"."room_room_type" (room_id, room_type_id) VALUES (%s, %s)', (room_id, rt_id))
            
    def deleteRoom(self, identity):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'DELETE FROM "{self.schema}"."assignment" WHERE room_id = %s', (identity,))
                cur.execute(f'DELETE FROM "{self.schema}"."room_room_type" WHERE room_id = %s', (identity,))
                cur.execute(f'DELETE FROM "{self.schema}"."room" WHERE id = %s', (identity,))

    def readRoom(self):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'''
                    SELECT r.id, r.room, r.building, r.capacity, d.faculty, d.department 
                    FROM "{self.schema}"."room" r JOIN "{self.schema}"."department" d ON r.department_id = d.id ORDER BY r.id;
                ''')
                rows = cur.fetchall()
                rooms = []
                for row in rows:
                    room_id = row[0]
                    cur.execute(f'SELECT rt.type FROM "{self.schema}"."room_room_type" rrt JOIN "{self.schema}"."room_type" rt ON rrt.room_type_id = rt.id WHERE rrt.room_id = %s', (room_id,))
                    room_types = [r[0] for r in cur.fetchall()]

                    rooms.append({
                        'ID': row[0], 'Room': row[1], 'Building': row[2], 'Room_Type': room_types,
                        'Capacity': row[3], 'Faculty': row[4], 'Department': row[5]
                    })
        return rooms
    
    def resetRoom(self):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'TRUNCATE TABLE "{self.schema}"."room" RESTART IDENTITY CASCADE;')
            conn.commit()

    # ==========================================
    # TEACHER CRUD
    # ==========================================
    def createTeacher(self, data_dict):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                t_id = self.get_or_create_teacher(cur, data_dict['Name'])
                for timeslot_id in data_dict['Unavailable_Time']:
                    cur.execute(f'INSERT INTO "{self.schema}"."teacher_timeslot" (teacher_id, timeslot_id) VALUES (%s, %s) ON CONFLICT DO NOTHING', (t_id, timeslot_id))
    
    def teacherExist(self, name):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'SELECT COUNT(*) FROM "{self.schema}"."teacher" WHERE name = %s', (name,))
                return cur.fetchone()[0] > 0
            
    def teacherExistByID(self, identity):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'SELECT COUNT(*) FROM "{self.schema}"."teacher" WHERE id = %s', (identity,))
                return cur.fetchone()[0] > 0
            
    def updateTeacher(self, data_dict):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'SELECT id FROM "{self.schema}"."teacher" WHERE name = %s', (data_dict['Name'],))
                row = cur.fetchone()
                if not row: return
                t_id = row[0]

                cur.execute(f'DELETE FROM "{self.schema}"."teacher_timeslot" WHERE teacher_id = %s', (t_id,))
                for timeslot_id in data_dict['Unavailable_Time']:
                    cur.execute(f'INSERT INTO "{self.schema}"."teacher_timeslot" (teacher_id, timeslot_id) VALUES (%s, %s)', (t_id, timeslot_id))
    
    def deleteTeacher(self, identity):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'DELETE FROM "{self.schema}"."section_teacher" WHERE teacher_id = %s', (identity,))
                cur.execute(f'DELETE FROM "{self.schema}"."teacher_timeslot" WHERE teacher_id = %s', (identity,))
                cur.execute(f'DELETE FROM "{self.schema}"."teacher" WHERE id = %s', (identity,))

    def readTeacher(self):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'SELECT id, name FROM "{self.schema}"."teacher" ORDER BY id;')
                rows = cur.fetchall()
                teachers = []
                for row in rows:
                    t_id = row[0]
                    cur.execute(f'SELECT timeslot_id FROM "{self.schema}"."teacher_timeslot" WHERE teacher_id = %s', (t_id,))
                    timeslots = [t[0] for t in cur.fetchall()]
                    teachers.append({'ID': row[0], 'Name': row[1], 'Unavailable_Time': timeslots})
        return teachers
    
    def resetTeacher(self):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'TRUNCATE TABLE "{self.schema}"."teacher" RESTART IDENTITY CASCADE;')
            conn.commit()

    # ==========================================
    # EXCEPTION CRUD
    # ==========================================
    def createException(self, data_dict):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                department_id = self.get_or_create_department(cur, data_dict['Faculty'], data_dict['Department'])
                year_id = self.get_or_create_year(cur, int(data_dict['Year']))

                cur.execute(
                    f'INSERT INTO "{self.schema}"."exception" (department_id, year) VALUES (%s, %s) RETURNING id',
                    (department_id, year_id)
                )
                exc_id = cur.fetchone()[0]

                for timeslot_id in data_dict['Unavailable_Time']:
                    cur.execute(f'INSERT INTO "{self.schema}"."exception_timeslot" (exception_id, timeslot_id) VALUES (%s, %s)', (exc_id, timeslot_id))
    
    def exceptionExist(self, faculty, department, year):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'''
                    SELECT COUNT(*) FROM "{self.schema}"."exception" e
                    JOIN "{self.schema}"."department" d ON e.department_id = d.id
                    WHERE d.faculty = %s AND d.department = %s AND e.year = %s
                ''', (faculty, department, year))
                return cur.fetchone()[0] > 0
            
    def exceptionExistByID(self, identity):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'SELECT COUNT(*) FROM "{self.schema}"."exception" WHERE id = %s', (identity,))
                return cur.fetchone()[0] > 0
            
    def updateException(self, data_dict):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'''
                    SELECT e.id FROM "{self.schema}"."exception" e
                    JOIN "{self.schema}"."department" d ON e.department_id = d.id
                    WHERE d.faculty = %s AND d.department = %s AND e.year = %s
                ''', (data_dict['Faculty'], data_dict['Department'], data_dict['Year']))
                row = cur.fetchone()
                if not row: return
                exc_id = row[0]

                cur.execute(f'DELETE FROM "{self.schema}"."exception_timeslot" WHERE exception_id = %s', (exc_id,))
                for timeslot_id in data_dict['Unavailable_Time']:
                    cur.execute(f'INSERT INTO "{self.schema}"."exception_timeslot" (exception_id, timeslot_id) VALUES (%s, %s)', (exc_id, timeslot_id))

    def deleteException(self, identity):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'DELETE FROM "{self.schema}"."exception_timeslot" WHERE exception_id = %s', (identity,))
                cur.execute(f'DELETE FROM "{self.schema}"."exception" WHERE id = %s', (identity,))

    def readException(self):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'''
                    SELECT e.id, d.faculty, d.department, e.year 
                    FROM "{self.schema}"."exception" e JOIN "{self.schema}"."department" d ON e.department_id = d.id ORDER BY e.id;
                ''')
                rows = cur.fetchall()
                exceptions = []
                for row in rows:
                    exc_id = row[0]
                    cur.execute(f'SELECT timeslot_id FROM "{self.schema}"."exception_timeslot" WHERE exception_id = %s', (exc_id,))
                    timeslots = [t[0] for t in cur.fetchall()]
                    exceptions.append({
                        'ID': row[0], 'Faculty': row[1], 'Department': row[2], 'Year': row[3], 'Unavailable_Time': timeslots
                    })
        return exceptions
    
    def resetException(self):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'TRUNCATE TABLE "{self.schema}"."exception" RESTART IDENTITY CASCADE;')
            conn.commit()

    # ==========================================
    # ASSIGNMENT CRUD
    # ==========================================
    def createAssignment(self, assignments):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                # เคลียร์ข้อมูลเก่าก่อนรันใหม่เสมอ (เหมือนใน TestDB.py)
                cur.execute(f'TRUNCATE TABLE "{self.schema}"."assignment" RESTART IDENTITY CASCADE;')
            conn.commit()
            
        for assignment in assignments:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    # ค้นหา Foreign Key ของ section_id และ room_id ตาม Spec ใหม่
                    cur.execute(f'SELECT id FROM "{self.schema}"."section" WHERE subject_id = %s AND section = %s', (assignment['subject'], assignment['section']))
                    sec_row = cur.fetchone()
                    cur.execute(f'SELECT id FROM "{self.schema}"."room" WHERE room = %s AND building = %s', (assignment['room'], assignment['building']))
                    room_row = cur.fetchone()

                    if sec_row and room_row:
                        cur.execute(
                            f'INSERT INTO "{self.schema}"."assignment" (section_id, timeslot_id, room_id) VALUES (%s, %s, %s)',
                            (sec_row[0], assignment['time'], room_row[0])
                        )
                conn.commit()
    
    def readAssignment(self):
        assignments = []
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                # JOIN ดึงค่าชื่อกลับมาแสดงให้เหมือน TestDB.py
                cur.execute(f'''
                    SELECT s.subject_id, s.section, a.timeslot_id, r.room, r.building
                    FROM "{self.schema}"."assignment" a
                    JOIN "{self.schema}"."section" s ON a.section_id = s.id
                    JOIN "{self.schema}"."room" r ON a.room_id = r.id
                    ORDER BY s.subject_id, s.section, a.timeslot_id;
                ''')
                rows = cur.fetchall()
                for row in rows:
                    assignments.append({
                        'subject': row[0], 'section': row[1], 'time': row[2], 'room': row[3], 'building': row[4]
                    })
        return assignments
    
    def resetAssignment(self):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'TRUNCATE TABLE "{self.schema}"."assignment" RESTART IDENTITY CASCADE;')
            conn.commit()

    def assignmentExist(self):
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f'SELECT COUNT(*) FROM "{self.schema}"."assignment";')
                return cur.fetchone()[0] > 0
            
# ==========================================
    # DATABASE SETUP (สำหรับสร้างตาราง)
    # ==========================================
    def create_all_tables(self):
        """ สร้างตารางทั้งหมดตาม Specification 3.13 - 3.28 """
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                # 1. Schema
                cur.execute(f'CREATE SCHEMA IF NOT EXISTS "{self.schema}";')

                # 2. Master Tables
                cur.execute(f'CREATE TABLE IF NOT EXISTS "{self.schema}"."department" ("id" SERIAL PRIMARY KEY, "faculty" VARCHAR, "department" VARCHAR);')
                cur.execute(f'CREATE TABLE IF NOT EXISTS "{self.schema}"."year" ("year" INTEGER PRIMARY KEY);')
                cur.execute(f'CREATE TABLE IF NOT EXISTS "{self.schema}"."room_type" ("id" SERIAL PRIMARY KEY, "type" VARCHAR);')
                cur.execute(f'CREATE TABLE IF NOT EXISTS "{self.schema}"."teacher" ("id" SERIAL PRIMARY KEY, "name" VARCHAR UNIQUE);')
                cur.execute(f'CREATE TABLE IF NOT EXISTS "{self.schema}"."timeslot" ("id" SERIAL PRIMARY KEY, "name" VARCHAR);')

                # 3. Foreign Key Tables
                cur.execute(f'''
                    CREATE TABLE IF NOT EXISTS "{self.schema}"."room" (
                        "id" SERIAL PRIMARY KEY,
                        "building" VARCHAR,
                        "room" VARCHAR,
                        "capacity" INTEGER,
                        "department_id" INTEGER REFERENCES "{self.schema}"."department"("id")
                    );
                ''')
                cur.execute(f'''
                    CREATE TABLE IF NOT EXISTS "{self.schema}"."section" (
                        "id" SERIAL PRIMARY KEY,
                        "subject_id" VARCHAR,
                        "subject_name" VARCHAR,
                        "department_id" INTEGER REFERENCES "{self.schema}"."department"("id"),
                        "section" INTEGER,
                        "hour" INTEGER,
                        "type" VARCHAR,
                        "enrollment" INTEGER,
                        "elective" BOOLEAN
                    );
                ''')
                cur.execute(f'''
                    CREATE TABLE IF NOT EXISTS "{self.schema}"."exception" (
                        "id" SERIAL PRIMARY KEY,
                        "department_id" INTEGER REFERENCES "{self.schema}"."department"("id"),
                        "year" INTEGER REFERENCES "{self.schema}"."year"("year")
                    );
                ''')
                cur.execute(f'''
                    CREATE TABLE IF NOT EXISTS "{self.schema}"."assignment" (
                        "id" SERIAL PRIMARY KEY,
                        "section_id" INTEGER REFERENCES "{self.schema}"."section"("id"),
                        "room_id" INTEGER REFERENCES "{self.schema}"."room"("id"),
                        "timeslot_id" INTEGER REFERENCES "{self.schema}"."timeslot"("id")
                    );
                ''')

                # 4. Mapping Tables (Many-to-Many)
                cur.execute(f'CREATE TABLE IF NOT EXISTS "{self.schema}"."teacher_timeslot" ("teacher_id" INTEGER REFERENCES "{self.schema}"."teacher"("id"), "timeslot_id" INTEGER REFERENCES "{self.schema}"."timeslot"("id"), PRIMARY KEY ("teacher_id", "timeslot_id"));')
                cur.execute(f'CREATE TABLE IF NOT EXISTS "{self.schema}"."exception_timeslot" ("exception_id" INTEGER REFERENCES "{self.schema}"."exception"("id"), "timeslot_id" INTEGER REFERENCES "{self.schema}"."timeslot"("id"), PRIMARY KEY ("exception_id", "timeslot_id"));')
                cur.execute(f'CREATE TABLE IF NOT EXISTS "{self.schema}"."section_teacher" ("section_id" INTEGER REFERENCES "{self.schema}"."section"("id"), "teacher_id" INTEGER REFERENCES "{self.schema}"."teacher"("id"), PRIMARY KEY ("section_id", "teacher_id"));')
                cur.execute(f'CREATE TABLE IF NOT EXISTS "{self.schema}"."section_room_type" ("section_id" INTEGER REFERENCES "{self.schema}"."section"("id"), "room_type_id" INTEGER REFERENCES "{self.schema}"."room_type"("id"), PRIMARY KEY ("section_id", "room_type_id"));')
                cur.execute(f'CREATE TABLE IF NOT EXISTS "{self.schema}"."room_room_type" ("room_id" INTEGER REFERENCES "{self.schema}"."room"("id"), "room_type_id" INTEGER REFERENCES "{self.schema}"."room_type"("id"), PRIMARY KEY ("room_id", "room_type_id"));')
                cur.execute(f'CREATE TABLE IF NOT EXISTS "{self.schema}"."section_year" ("section_id" INTEGER REFERENCES "{self.schema}"."section"("id"), "year" INTEGER REFERENCES "{self.schema}"."year"("year"), PRIMARY KEY ("section_id", "year"));')

                print(f"✅ Successfully created all tables in schema: '{self.schema}'")
            conn.commit()

    def populate_fixed_timeslots(self):
        """ สร้างข้อมูล Timeslot เริ่มต้น 36 ช่วงเวลา (ID: 0-35, Name: Slot 0 - Slot 35) """
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                for i in range(36):
                    cur.execute(
                        f'''
                        INSERT INTO "{self.schema}"."timeslot" ("id", "name") 
                        VALUES (%s, %s) 
                        ON CONFLICT ("id") DO NOTHING;
                        ''',
                        (i, f"Slot {i}")
                    )
            conn.commit()
            print(f"✅ Successfully populated 36 fixed timeslots in '{self.schema}'.timeslot")


# ==========================================
# MAIN EXECUTION (สำหรับรันสร้าง Database)
# ==========================================
if __name__ == "__main__":
    db = database()
    
    print("🔄 Testing Database Connection...")
    db.connection_test()
    
    print("⏳ Creating tables based on specifications...")
    db.create_all_tables()
    
    # เพิ่มคำสั่งสร้าง Timeslot ตรงนี้ 👇
    print("⏳ Populating fixed Timeslots...")
    db.populate_fixed_timeslots()
    
    print("🎉 Database setup complete!")