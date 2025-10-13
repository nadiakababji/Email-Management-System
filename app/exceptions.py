
class AppError(Exception):
    """Base class for all custom exceptions in the app."""
    default_message = "An error occurred."

    def __init__(self, message=None):
        self.message = message or self.default_message
        super().__init__(self.message)


# Student-related
class StudentError(AppError):
    default_message = "A student-related error occurred."


class StudentNotFoundError(StudentError):
    default_message = "The requested student was not found."


class StudentDeleteError(StudentError):
    default_message = "Failed to delete the student."

# Thread-related
class ThreadError(AppError):
    default_message = "A thread-related error occurred."


class ThreadNotFoundError(ThreadError):
    default_message = "The requested thread was not found."


class ThreadDeleteError(ThreadError):
    default_message = "Failed to delete the thread."

class ThreadEmptyError(Exception): 
    default_message = "Thread doesn't contain messages."

# Email-related
class EmailError(AppError):
    default_message = "An email-related error occurred."


class EmailNotFoundError(EmailError):
    default_message = "The requested email was not found."


# Note-related
class NoteNotFoundError(AppError):
    default_message = "No note was found"
    