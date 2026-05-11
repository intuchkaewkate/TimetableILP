import csv
from typing import Any, Dict, List
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
import json

from httpx import post
import Optimizer
from Database import database
from fastapi import BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def simple():
    return {"Hello": "World"}

@app.post("/v1/sections") # Take CSV file input in store in database
async def write_sections(
    sections: UploadFile = File(...)
):
    Expected_Columns = ["รหัสวิชา", "ชื่อวิชา", "ชั่วโมง", "คณะ", "สาขา", "ชั้นปี", "ทฤษฎี/ปฏิบัติ", "กลุ่มเรียน", "อาจารย์ผู้สอน", "จำนวนรับ", "ประเภทวิชา", "ประเภทห้อง"]
    decoded_sections = (await sections.read()).decode("utf-8-sig")
    reader = csv.DictReader(decoded_sections.splitlines())

    # Check if all expected columns are present
    missing_columns = [column for column in Expected_Columns if column not in reader.fieldnames]
    if missing_columns:
        raise HTTPException(status_code=400, detail=f"CSV file is missing required columns: {missing_columns}, no operation performed.")
    for row in reader:
        # Process row by row and store in database
        if not any(row.values()):
            continue
        # Subject_ID, Subject_Name, Department, Faculty, Section, Section_Pair, Year, Type, Hour, Enrollment, Room_Type, Teacher, Elective
        row_dict = {}
        row_dict['Subject_ID'] = row["รหัสวิชา"]
        row_dict['Subject_Name'] = row["ชื่อวิชา"]
        row_dict['Department'] = row["สาขา"]
        row_dict['Faculty'] = row["คณะ"]
        row_dict['Section'] = int(row["กลุ่มเรียน"])
        row_dict['Year'] = [int(year.strip()) for year in (row["ชั้นปี"].split(","))]
        row_dict['Type'] = "ทฤษฎี" if "ทฤษฎี" in row["ทฤษฎี/ปฏิบัติ"] else "ปฏิบัติ"
        row_dict['Hour'] = int(row["ชั่วโมง"])
        row_dict['Enrollment'] = int(row["จำนวนรับ"])
        row_dict['Room_Type'] = [room.strip() for room in row["ประเภทห้อง"].split(",")]
        row_dict['Teacher'] = [teacher.strip() for teacher in row["อาจารย์ผู้สอน"].split(",") if teacher != "TA"]
        if row["ประเภทวิชา"] == "เลือก":
            row_dict['Elective'] = True
        else:
            row_dict['Elective'] = False
        db = database()
        if db.sectionExist(row_dict['Subject_ID'], row_dict['Section']):
            db.updateSection(row_dict)
        else:
            db.createSection(row_dict)
    return {"status": "success"}

@app.get("/v1/sections") # Get all sections in database
def get_sections():
    db = database()
    sections = db.readSection()
    if sections:
        return sections
    else:
        raise HTTPException(status_code=404, detail="No sections found in database.")

@app.delete("/v1/sections") # Delete specified sections in database based on identity number
async def delete_sections(
    ID: str = Form(...)
):
    if ID == '-1':
        db = database()
        db.resetSection()
        return {"status": "success"}
    db = database()
    if db.sectionExistByID(ID):
        db.deleteSection(ID)
        return {"status": "success"}
    else:
        raise HTTPException(status_code=404, detail="Section not found, no operation performed.")
    
@app.post("/v1/rooms") # Take CSV file input in store in database
async def write_rooms(
    rooms: UploadFile = File(...)
):
    Expected_Columns = ["อาคาร", "ห้อง", "ประเภทห้อง", "ความจุ","สาขา","คณะ"]
    decoded_rooms = (await rooms.read()).decode("utf-8-sig")
    reader = csv.DictReader(decoded_rooms.splitlines())
    # Check if all expected columns are present
    missing_columns = [column for column in Expected_Columns if column not in reader.fieldnames]
    if missing_columns:
        raise HTTPException(status_code=400, detail=f"CSV file is missing required columns: {missing_columns}, no operation performed.")
    for row in reader:
        if not any(row.values()):
            continue
        row_dict = {}
        row_dict['Building'] = row["อาคาร"]
        row_dict['Room'] = row["ห้อง"]
        row_dict['Room_Type'] = [room.strip() for room in row["ประเภทห้อง"].split(",")]
        row_dict['Capacity'] = int(row["ความจุ"])
        row_dict['Faculty'] = row['คณะ']
        row_dict['Department']= row['สาขา']
        db = database()
        if db.roomExist(row_dict['Room'], row_dict['Building']):
            db.updateRoom(row_dict)
        else:
            db.createRoom(row_dict)
    return {"status": "success"}

@app.get("/v1/rooms") # Get all rooms in database
def get_rooms():
    db = database()
    rooms = db.readRoom()
    if rooms:
        return rooms
    else:
        raise HTTPException(status_code=404,detail="No rooms found in database.")
    
@app.delete("/v1/rooms") # Delete specified rooms in database based on identity number
async def delete_rooms(
    ID: str = Form(...)
):
    if ID == '-1':
        db = database()
        db.resetRoom()
        return {"status": "success"}
    db = database()
    if db.roomExistByID(ID):
        db.deleteRoom(ID)
        return {"status": "success"}
    else:
        raise HTTPException(status_code=404,detail="room not found, no operation performed")
    
@app.post("/v1/teachers") # Take CSV file input in store in database
async def write_teachers(
    teachers: UploadFile = File(...)
):
    Expected_Columns = ["ชื่ออาจารย์"]
    decoded_teachers = (await teachers.read()).decode("utf-8-sig")
    reader = csv.DictReader(decoded_teachers.splitlines())
    # Check if all expected columns are present
    missing_columns = [column for column in Expected_Columns if column not in reader.fieldnames]
    if missing_columns:
        raise HTTPException(status_code=400, detail=f"CSV file is missing required columns: {missing_columns}, no operation performed.")
    timeslot_dict = {'จันทร์เช้า' : [0,1],'จันทร์บ่าย': [2,3],'จันทร์เย็น': [4,5],'อังคารเช้า': [6,7],'อังคารบ่าย': [8,9],'อังคารเย็น': [10,11],'พุธเช้า': [12,13],'พุธบ่าย': [14,15],'พุธเย็น': [16,17],'พฤหัสบดีเช้า': [18,19],'พฤหัสบดีบ่าย': [20,21],'พฤหัสบดีเย็น': [22,23],'ศุกร์เช้า': [24,25],'ศุกร์บ่าย': [26,27],'ศุกร์เย็น': [28,29],'เสาร์เช้า': [30,31],'เสาร์บ่าย': [32,33]}
    for row in reader:
        if not any(row.values()):
            continue
        row_dict = {}
        row_dict['Name'] = row["ชื่ออาจารย์"]
        row_dict['Unavailable_Time'] = []
        for timeslot in timeslot_dict:
            if timeslot in row and row[timeslot] == 'TRUE':
                row_dict['Unavailable_Time'].extend(timeslot_dict[timeslot])
        db = database()
        if db.teacherExist(row_dict['Name']):
            db.updateTeacher(row_dict)
        else:
            db.createTeacher(row_dict)
    return {"status": "success"}

@app.get("/v1/teachers") # Get all teachers in database
def get_teachers():
    db = database()
    teachers = db.readTeacher()
    if teachers:
        return teachers
    else:
        raise HTTPException(status_code=404, detail="no teachers found in database")

@app.delete("/v1/teachers") # Delete specified teachers in database based on identity number
async def delete_teachers(
    ID: str = Form(...)
):
    if ID == '-1':
        db = database()
        db.resetTeacher()
        return {"status": "success"}
    db = database()
    if db.teacherExistByID(ID):
        db.deleteTeacher(ID)
        return {"status": "success"}
    else:
        raise HTTPException(status_code=404,detail="teacher not found, no operation performed")
    
@app.post("/v1/exceptions") # Take CSV file input in store in database
async def write_exceptions(
    exceptions: UploadFile = File(...)
):
    Expected_Columns = ['คณะ', 'สาขา', 'ชั้นปี']
    decoded_exceptions = (await exceptions.read()).decode("utf-8-sig")
    reader = csv.DictReader(decoded_exceptions.splitlines())
    # Check if all expected columns are present
    missing_columns = [column for column in Expected_Columns if column not in reader.fieldnames]
    if missing_columns:
        raise HTTPException(status_code=400, detail=f"CSV file is missing required columns: {missing_columns}, no operation performed.")
    timeslot_dict = {'จันทร์เช้า' : [0,1],'จันทร์บ่าย': [2,3],'จันทร์เย็น': [4,5],'อังคารเช้า': [6,7],'อังคารบ่าย': [8,9],'อังคารเย็น': [10,11],'พุธเช้า': [12,13],'พุธบ่าย': [14,15],'พุธเย็น': [16,17],'พฤหัสบดีเช้า': [18,19],'พฤหัสบดีบ่าย': [20,21],'พฤหัสบดีเย็น': [22,23],'ศุกร์เช้า': [24,25],'ศุกร์บ่าย': [26,27],'ศุกร์เย็น': [28,29],'เสาร์เช้า': [30,31],'เสาร์บ่าย': [32,33]}
    for row in reader:
        if not any(row.values()):
            continue
        row_dict = {}
        row_dict['Faculty'] = row['คณะ']
        row_dict['Department'] = row['สาขา']
        row_dict['Year'] = int(row['ชั้นปี'])
        row_dict['Unavailable_Time'] = []
        for timeslot in timeslot_dict:
            if timeslot in row and row[timeslot] == 'TRUE':
                row_dict['Unavailable_Time'].extend(timeslot_dict[timeslot])
        db = database()
        if db.exceptionExist(row_dict['Faculty'], row_dict['Department'], row_dict['Year']):
            db.updateException(row_dict)
        else:
            db.createException(row_dict)
    return {"status": "success"}

@app.get("/v1/exceptions") # Get all exceptions in database
def get_exceptions():
    db = database()
    exceptions = db.readException()
    if exceptions:
        return exceptions
    else:
        raise HTTPException(status_code=404,detail="No exception found in database")
    
@app.delete("/v1/exceptions") # Delete specified exceptions in database based on identity number
async def delete_exceptions(
    ID: str = Form(...)
):
    if ID == '-1':
        db = database()
        db.resetException()
        return {"status": "success"}
    db = database()
    if db.exceptionExistByID(ID):
        db.deleteException(ID)
        return {"status": "success"}
    else:
        raise HTTPException(status_code=404, detail="exception not found, no operation performed")
    
def initiate_timetable_generation(timelimit):
    Optimizer.initiate(timelimit)
    
@app.post("/v1/timetable") # Generate timetable and store in database
async def generate_timetable(
    background_tasks: BackgroundTasks,
    timelimit: int = Form(...)
):
    background_tasks.add_task(initiate_timetable_generation, timelimit)
    return {"status": "timetable generation initiated, please check back later for results."}

@app.get("/v1/timetable") # Get generated timetable from database
def get_timetable(
):
    db = database()
    if db.assignmentExist():
        return db.readAssignment()
    else:
        raise HTTPException(status_code=404,detail="No timetable data found")
    
@app.delete("/v1/timetable") # Delete generated timetable from database
async def delete_timetable():
    db = database()
    db.resetAssignment()
    return {"status": "success"}
        
if __name__ == "__main__":
    initiate_timetable_generation(300)