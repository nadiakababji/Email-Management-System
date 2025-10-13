from datetime import datetime, timedelta
import pytest
from app.enums import EmailDirection, ThreadStatus
from app.models import *
from tests import utils
from tests.conftest import load_eml
from app import db


def test_create_new_thread(app):
    created_at = datetime(2025, 9, 22, 12, 0, 0)

    thread = Thread.create_new_thread(created_at)

    assert thread.id is not None
    assert thread.created_at == created_at
    assert thread.updated_at == created_at

    db_thread = Thread.query.get(thread.id)

    assert db_thread is not None
    assert db_thread.id == thread.id
    assert db_thread.created_at == created_at
    assert db_thread.updated_at == created_at
    assert db_thread.status == ThreadStatus.OPEN


def test_threads_with_last_email(app,student):
    thread1 = utils.insert_thread(datetime.now())
    thread2 = utils.insert_thread(datetime.now() + timedelta(minutes=10))

    utils.insert_email(
        message_id="msg_t1_1",
        subject="Thread 1 Email 1",
        date=datetime.now(),
        student_id=student.id,
        thread_id=thread1.id
    )

    utils.insert_email(
        message_id="msg_t1_2",
        subject="Thread 1 Email 2",
        date=datetime.now() + timedelta(minutes=1),
        student_id=student.id,
        thread_id=thread1.id
    )

    # Insert emails into thread2
    utils.insert_email(
        message_id="msg_t2_1",
        subject="Thread 2 Email 1",
        date=datetime.now(),
        student_id=student.id,
        thread_id=thread2.id
    )

    results = Thread.get_threads_with_last_email()

    # Check ordering by `updated_at` (thread2 first because it's newer)
    assert len(results) == 2
    assert results[0][0].id == thread2.id  # First result is thread2
    assert results[0][1].message_id == "msg_t2_1"  # Last email of thread2

    assert results[1][0].id == thread1.id  # Second result is thread1
    assert results[1][1].message_id == "msg_t1_2"  # Last email of thread1


def test_get_threads_with_last_email_filter_by_student(app, student):
    """
    Test that the method only returns threads that contain emails for the given student.
    """
    # Create two threads
    thread1 = utils.insert_thread(datetime.now())
    thread2 = utils.insert_thread(datetime.now() + timedelta(minutes=10))

    another_student = utils.insert_student(email_address="other@student.com", badge_number="af3234")

    # Insert emails into thread1 for the main student
    utils.insert_email(
        message_id="msg_t1_1",
        subject="Thread 1 Email 1",
        date=datetime.now(),
        student_id=student.id,
        thread_id=thread1.id
    )

    # Insert emails into thread2 for the other student
    utils.insert_email(
        message_id="msg_t2_1",
        subject="Thread 2 Email 1",
        date=datetime.now(),
        student_id=another_student.id,
        thread_id=thread2.id
    )

    # Call the method filtered by the main student
    results = Thread.get_threads_with_last_email(student_id=student.id)

    assert len(results) == 1
    assert results[0][0].id == thread1.id
    assert results[0][1].message_id == "msg_t1_1"


def test_get_threads_with_last_email_filter_by_status(app, student):
    """
    Test filtering threads by their status.
    """
    # Create two threads
    thread1 = utils.insert_thread(datetime.now())
    thread2 = utils.insert_thread(datetime.now() + timedelta(minutes=10),status=ThreadStatus.NEEDS_RESPONSE)


    # Insert emails
    utils.insert_email(
        message_id="msg_t1_1",
        subject="Thread 1 Email 1",
        date=datetime.now(),
        student_id=student.id,
        thread_id=thread1.id,
        direction= EmailDirection.OUTGOING
    )

    utils.insert_email(
        message_id="msg_t2_1",
        subject="Thread 2 Email 1",
        date=datetime.now(),
        student_id=student.id,
        thread_id=thread2.id
    )

    # Filter by NEEDS_RESPONSE
    results = Thread.get_threads_with_last_email(status=ThreadStatus.NEEDS_RESPONSE)

    assert len(results) == 1
    assert results[0][0].id == thread2.id
    assert results[0][1].message_id == "msg_t2_1"


def test_get_threads_with_last_email_empty(app):
    """
    Test that the method returns an empty list if there are no threads.
    """
    results = Thread.get_threads_with_last_email()
    assert results == []


    
def test_delete_thread_cascades_emails_notes_tags(app, student, thread):
    """
    Test that deleting a thread also deletes all its related emails, notes, and tags.
    """


    utils.insert_email(
        message_id="msg_delete_1",
        subject="First email",
        date=datetime.now(),
        student_id=student.id,
        thread_id=thread.id,
        direction=EmailDirection.INCOMING
    )
    utils.insert_email(
        message_id="msg_delete_2",
        subject="Second email",
        date=datetime.now(),
        student_id=student.id,
        thread_id=thread.id,
        direction=EmailDirection.OUTGOING
    )

    # Add note
    utils.insert_thread_note(thread.id)

    # Add tag
    tag = utils.insert_tag(name="urgent")
    utils.insert_thread_tag(thread.id, tag.id)


    assert db.session.query(Thread).count() == 1
    assert db.session.query(Email).count() == 2
    assert db.session.query(Note).count() == 1
    assert db.session.query(Tag).count() == 1
    assert db.session.query(ThreadTag).count() == 1

    Thread.delete_thread(thread.id)

    # Assert: All related records are deleted
    assert db.session.query(Thread).count() == 0
    assert db.session.query(Email).count() == 0
    assert db.session.query(Note).count() == 0
    assert db.session.query(Tag).count() == 1
    assert db.session.query(ThreadTag).count() == 0



def test_delete_thread_not_found(app):
    """
    Test that deleting a non-existent thread raises ThreadNotFoundError.
    """
    non_existent_id = 9999
    with pytest.raises(ThreadNotFoundError):
        Thread.delete_thread(non_existent_id)


def test_delete_thread_db_failure(app, thread, monkeypatch):
    """
    Test that a DB failure during deletion raises ThreadDeleteError and rolls back.
    """

    # Simulate a DB failure
    def raise_flush_error():
        raise Exception("Simulated DB error")

    monkeypatch.setattr(db.session, "flush", raise_flush_error)

    with pytest.raises(ThreadDeleteError):
        Thread.delete_thread(thread.id)

    # Verify that thread was not deleted due to rollback
    assert db.session.query(Thread).filter_by(id=thread.id).count() == 1
    
    


def test_thread_updated_only_if_email_newer(app, student):
    """
    Test that the thread's status is updated only when
    a newer email is added, and not updated if an older email arrives later.
    """

    msg1 = load_eml("simple_email.eml")
    msg2 = load_eml("a_reply_to_simple_email.eml")
    msg3 = load_eml("a_reply_to_a_reply_to_simple_email.eml")

    # Ensure email order
    assert msg1.get_date() < msg2.get_date() < msg3.get_date()

    thread=utils.insert_thread(msg1.get_date())
    thread_id=thread.id

    # Add oldest email(msg1)
    utils.insert_email(msg1.get_message_id(), "subject", msg1.get_date(), student.id, thread_id, direction=EmailDirection.INCOMING)
    
    db.session.expire_all()
    thread = db.session.get(Thread, thread_id)

    assert thread.status == ThreadStatus.NEEDS_RESPONSE
    
    utils.insert_email(msg3.get_message_id(), "subject", msg3.get_date(), student.id, thread_id, direction=EmailDirection.OUTGOING)

    # Add newest email (msg3) -> should update thread status
    thread = Thread.query.get(thread_id)
    db.session.refresh(thread)
    assert thread.status == ThreadStatus.WAITING_FOR_STUDENT

    # Add (msg2) -> should not update the thread status
    utils.insert_email(msg2.get_message_id(), "subject", msg2.get_date(), student.id, thread_id, direction=EmailDirection.INCOMING)

    thread = Thread.query.get(thread_id)
    db.session.refresh(thread)

    assert thread.status == ThreadStatus.WAITING_FOR_STUDENT

