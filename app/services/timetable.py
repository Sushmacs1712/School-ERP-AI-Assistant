from typing import Dict, Any
from app.utils.data_loader import load_json_file
from app.utils.exceptions import StudentNotFoundError, RecordNotFoundError
from app.services.homework import get_student_homework

def get_student_timetable(student_id: str) -> Dict[str, Any]:
    """Retrieves timetable information for a student by ID by first looking up their class."""
    try:
        hw_record = get_student_homework(student_id)
        student_class = hw_record.get("class")
    except StudentNotFoundError:
        raise StudentNotFoundError(student_id)
        
    if not student_class:
        raise RecordNotFoundError(student_id, "timetable", f"Could not determine class for student ID '{student_id}'.")
        
    timetables = load_json_file("timetable.json")
    for timetable in timetables:
        if timetable.get("class", "").strip().upper() == student_class.strip().upper():
            return {
                "student_id": student_id,
                "class": student_class,
                "schedule": timetable.get("schedule", {})
            }
            
    raise RecordNotFoundError(student_id, "timetable", f"No timetable found for class '{student_class}'.")
