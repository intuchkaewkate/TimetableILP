from typing import Any, Dict, List
from fastapi import FastAPI, Form
import json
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

@app.post("/setSections")
async def setSections(
    sections: List[Dict[str, Any]]
):
    db = database()
    db.writeSections(sections)
    return {'status' : 'success'}

@app.get("/getSections")
def getSections():
    db = database()
    sections = db.readSections()
    return sections

@app.post("/setRooms")
async def setRooms(
    rooms: List[Dict[str, Any]]
):
    db = database()
    db.writeRooms(rooms)
    return {'status' : 'success'}

@app.get("/getRooms")
def getRooms():
    db = database()
    rooms = db.readRooms()
    return rooms

@app.post("/setTeachers")
async def setTeachers(
    teachers: List[Dict[str, Any]]
):
    db = database()
    db.writeTeachers(teachers)
    return {'status' : 'success'}

@app.get("/getTeachers")
def getTeachers():
    db = database()
    teachers = db.readTeachers()
    return teachers

@app.post("/setExceptions")
async def setExceptions(
    exceptions: List[Dict[str, Any]]
):
    db = database()
    db.writeExceptions(exceptions)
    return {'status' : 'success'}

@app.get("/getExceptions")
def getExceptions():
    db = database()
    exceptions = db.readExceptions()
    return exceptions

def run_generate_timetable(timelimit: int, max_days_weight: int, preference_weight: int):
    db = database()
    sections = db.readSections()
    teachers = db.readTeachers()
    rooms = db.readRooms()
    exceptions = db.readExceptions()

    sections_data = Optimizer.parseSections(sections)
    teachers_data = Optimizer.parseTeacher(teachers)
    rooms_data = Optimizer.parseRooms(rooms)
    student_exceptions = Optimizer.parseExceptions(exceptions)

    timetable, status = Optimizer.generate_timetable(rooms_data, teachers_data, sections_data, student_exceptions, timelimit, max_days_weight, preference_weight)
    result = Optimizer.writeOutput(timetable, status, sections_data, rooms_data)
    db.writeResult(result)
    return

@app.post("/generateTimetable")
async def generateTimetable(
    background_tasks: BackgroundTasks,
    timelimit: int = Form(...),
    max_days_weight: int = Form(...),
    preferences_weight: int = Form(...)
):
    background_tasks.add_task(run_generate_timetable, timelimit, max_days_weight, preferences_weight)
    return {"status": "processing"}

@app.get("/getResult")
def getResult():
    db = database()
    result = db.readResult()
    return result

@app.get("/getBadAssignments")
def getBadAssignments():
    db = database()
    assignment = db.readResult()
    sections = Optimizer.parseSections(db.readSections())
    teachers = Optimizer.parseTeacher(db.readTeachers())
    bad_assignments = Optimizer.findBadAssignments(assignment,sections ,teachers)
    return bad_assignments