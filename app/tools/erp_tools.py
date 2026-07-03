from typing import Dict, Any
from app.services.attendance import get_student_attendance
from app.services.marks import get_student_marks
from app.services.fees import get_student_fees
from app.services.homework import get_student_homework
from app.services.timetable import get_student_timetable
from app.utils.exceptions import StudentNotFoundError, RecordNotFoundError

def query_attendance(student_id: str) -> Dict[str, Any]:
    """
    Retrieves the attendance records for a student.
    
    Args:
        student_id: The unique ID of the student (e.g. STD101).
        
    Returns:
        A dictionary containing student attendance percentage, total classes, present, and absent counts.
    """
    try:
        return get_student_attendance(student_id)
    except StudentNotFoundError as e:
        return {"error": str(e), "status": "failed"}

def query_marks(student_id: str) -> Dict[str, Any]:
    """
    Retrieves the subject-wise marks and grades for a student.
    
    Args:
        student_id: The unique ID of the student (e.g. STD101).
        
    Returns:
        A dictionary containing subjects, scores, and grades.
    """
    try:
        return get_student_marks(student_id)
    except StudentNotFoundError as e:
        return {"error": str(e), "status": "failed"}

def query_fees(student_id: str) -> Dict[str, Any]:
    """
    Retrieves the fee status, pending dues, and payment history for a student.
    
    Args:
        student_id: The unique ID of the student (e.g. STD101).
        
    Returns:
        A dictionary containing total fee, paid amount, pending fee, installment details, and transaction history.
    """
    try:
        return get_student_fees(student_id)
    except StudentNotFoundError as e:
        return {"error": str(e), "status": "failed"}

def query_homework(student_id: str) -> Dict[str, Any]:
    """
    Retrieves the homework assignments and their completion status for a student.
    
    Args:
        student_id: The unique ID of the student (e.g. STD101).
        
    Returns:
        A dictionary containing the list of assignments, subjects, titles, due dates, and statuses.
    """
    try:
        return get_student_homework(student_id)
    except StudentNotFoundError as e:
        return {"error": str(e), "status": "failed"}

def query_timetable(student_id: str) -> Dict[str, Any]:
    """
    Retrieves the weekly timetable schedule for the student's class.
    
    Args:
        student_id: The unique ID of the student (e.g. STD101).
        
    Returns:
        A dictionary containing the class name and scheduled periods for each day of the week.
    """
    try:
        return get_student_timetable(student_id)
    except (StudentNotFoundError, RecordNotFoundError) as e:
        return {"error": str(e), "status": "failed"}
