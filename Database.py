import psycopg

class database:
    def __init__(self):
        self.connection_details = "dbname=Timetable user=Timetable password=16180339887 host=localhost port=5432"
    
    def connection_test(self):
        try:
            with psycopg.connect(self.connection_details) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT version();")
                    db_version = cur.fetchone()
                    print(f"Connected to database. Version: {db_version[0]}")
        except Exception as e:
            print(f"An error occurred: {e}")

if __name__ == "__main__":
    db = database()
    db.connection_test()