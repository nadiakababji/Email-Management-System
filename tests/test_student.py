from unittest.mock import patch
import pytest
from app.models import *
from tests import utils

email_address="n.al@studenti.unimi.it"

def test_create_new_student(app):
    """Test that create_new_student properly creates a Student in the database."""
    
    email = "name.surname@studenti.unimi.it"
    name = "John"
    surname = "Doe"
    badge_number = "12345"
    phone_number = "555-1234"
    enrolment_year = "2023"
    major = "Computer Science"
    major_type = "Bachelor"

    student_id = Student.create_or_get_student(
        email_address=email,
        name=name,
        surname=surname,
        badge_number=badge_number,
        phone_number=phone_number,
        enrolment_year=enrolment_year,
        major=major,
        major_type=major_type
    )

    student = Student.query.get(student_id)

    assert student is not None
    assert student.id == student_id
    assert student.email_address == email
    assert student.name == name
    assert student.surname == surname
    assert student.badge_number == badge_number
    assert student.phone_number == phone_number
    assert student.enrolment_year == enrolment_year
    assert student.major == major
    assert student.major_type == major_type

def test_create_or_get_student_already_exists(app):

    student_id1 = Student.create_or_get_student(email_address=email_address)

    duplicate_id = Student.create_or_get_student(email_address=email_address)

    assert student_id1==duplicate_id


def test_get_email_and_thread_count_for_student(app, student, thread):
    """
    Test Student.get_email_count_for_student and Student.get_thread_count_for_student.
    """

    utils.insert_email("msg1", "Email 1", datetime.now(), student.id, thread.id)
    utils.insert_email("msg2", "Email 2", datetime.now(), student.id, thread.id)
    utils.insert_email("msg3", "Email 3", datetime.now(), student.id, thread.id, direction=EmailDirection.OUTGOING)

    # Test get_email_count_for_student (only incoming emails)
    incoming_count = Student.get_email_count_for_student(student.id)
    assert incoming_count == 2

    # Test get_thread_count_for_student
    thread_count = Student.get_thread_count_for_student(student.id)
    assert thread_count == 1

    # Create a new thread and add an email
    new_thread = Thread.create_new_thread(datetime.now())
    utils.insert_email("msg4", "Email 4", datetime.now(), student.id, new_thread.id)

    # Test updated thread count
    updated_thread_count = Student.get_thread_count_for_student(student.id)
    assert updated_thread_count == 2




def test_delete_student_cascade(app, student):
    """
    Test that deleting a student:
    - Deletes all related threads
    - Deletes all related emails
    - Deletes all related notes
    """
    # Create threads for the student
    thread1 = utils.insert_thread(datetime.now())
    thread2 = utils.insert_thread(datetime.now())

    # Add emails to each thread
    utils.insert_email(
        message_id="msg_1",
        subject="Email 1",
        date=datetime.now(),
        student_id=student.id,
        thread_id=thread1.id
    )
    utils.insert_email(
        message_id="msg_2",
        subject="Email 2",
        date=datetime.now(),
        student_id=student.id,
        thread_id=thread2.id
    )

    # Add notes to student
    utils.insert_student_note(student.id)
    utils.insert_student_note(student.id)

    # Ensure initial data is present
    assert Student.query.count() == 1
    assert Thread.query.count() == 2
    assert Email.query.count() == 2
    assert Note.query.count() == 2

    # Delete the student
    Student.delete_student(student.id)

    # Verify cascade deletion
    assert Student.query.count() == 0
    assert Thread.query.count() == 0
    assert Email.query.count() == 0
    assert Note.query.count() == 0


def test_delete_student_not_found(app):
    """
    Test that deleting a non-existent student raises StudentNotFoundError.
    """
    non_existent_id = 9999
    with pytest.raises(StudentNotFoundError):
        Student.delete_student(non_existent_id)




def test_delete_student_db_error(app, student):
    """
    Test that a database issue while deleting a student raises StudentDeleteError.
    """
    # Mock db.session.flush to raise an exception
    with patch("app.models.db.session.flush", side_effect=Exception("DB error")):
        with pytest.raises(StudentDeleteError) as excinfo:
            Student.delete_student(student.id)

        assert "Could not delete student" in str(excinfo.value)

    # Verify student was not deleted due to rollback
    student_in_db = Student.query.get(student.id)
    assert student_in_db is not None


def test_delete_student_info_cascade(app, student):
    """
    Test that deleting a student:
    - keep student notes
    - Deletes all their emails
    - Deletes threads 
    - Marks the student as DELETED
    """
  
    # Insert another student to check isolation
    other_student = utils.insert_student(email_address="other@example.com", badge_number="OTH456")

    # Insert threads and emails
    thread1 = utils.insert_thread(datetime.now())
    thread2 = utils.insert_thread(datetime.now())

    # Insert emails for student
    email1 = utils.insert_email("msg_1", "Email 1", datetime.now(), student.id, thread1.id)
    email2 = utils.insert_email("msg_2", "Email 2", datetime.now(), student.id, thread1.id)

    # Insert email for other student (should not be deleted)
    utils.insert_email("msg_3", "Other Email", datetime.now(), other_student.id, thread2.id)

    # Insert note for student
    utils.insert_student_note(student.id)


    # Attach tags to emails
    tag = utils.insert_tag("Important")
    utils.insert_email_tag(email1.message_id, tag.id)
    utils.insert_email_tag(email2.message_id, tag.id)

    
    assert Email.query.filter_by(student_id=student.id).count() == 2
    assert Note.query.filter().count() == 1
    assert Tag.query.count() >= 1  # tag exists
    assert Thread.query.count() >= 2

    # Delete student
    Student.delete_student_info(student.id)

    # Emails and notes of deleted student should be gone
    assert Email.query.filter_by(student_id=student.id).count() == 0
    assert Note.query.filter().count() == 1

    # Threads with no remaining emails should be deleted
    assert Thread.query.get(thread1.id) is  None

    # Student should be marked as deleted
    deleted_student = db.session.get(Student, student.id)
    assert deleted_student.status == StudentStatus.DELETED

    # Emails/threads of other student should remain intact
    assert Email.query.filter_by(student_id=other_student.id).count() == 1
    assert Thread.query.get(thread2.id) is not None


def test_delete_student_info_not_found(app):
    """
    Test that deleting a non-existent student raises StudentNotFoundError.
    """
    with pytest.raises(StudentNotFoundError):
        Student.delete_student_info(9999)



















