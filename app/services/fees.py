from typing import Dict, Any
from app.utils.data_loader import load_json_file
from app.utils.exceptions import StudentNotFoundError

def get_student_fees(student_id: str) -> Dict[str, Any]:
    """Retrieves fee status and transaction history for a student by ID."""
    records = load_json_file("fees.json")
    for record in records:
        if record.get("student_id", "").strip().upper() == student_id.strip().upper():
            return record
    raise StudentNotFoundError(student_id)
