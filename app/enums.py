from enum import Enum

class StudentStatus(Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DELETED = "deleted"

class ThreadStatus(Enum):
    OPEN = "open"
    NEEDS_RESPONSE = "needs_response"
    WAITING_FOR_STUDENT = "waiting_for_student_response"
    COMPLETED = "completed"
    ARCHIVED= "archived"

class EmailDirection(Enum):
    INCOMING = "incoming"
    OUTGOING = "outgoing"


class Period(Enum):
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"    