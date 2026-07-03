class StudentNotFoundError(Exception):
    """Exception raised when a student ID does not exist in mock records."""
    def __init__(self, student_id: str, message: str = None):
        self.student_id = student_id
        self.message = message or f"Student ID '{student_id}' was not found in the records."
        super().__init__(self.message)

class RecordNotFoundError(Exception):
    """Exception raised when requested record type (e.g. homework, marks) is missing for a student."""
    def __init__(self, student_id: str, record_type: str, message: str = None):
        self.student_id = student_id
        self.record_type = record_type
        self.message = message or f"No {record_type} records found for Student ID '{student_id}'."
        super().__init__(self.message)
