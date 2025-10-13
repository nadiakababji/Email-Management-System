from app.enums import EmailDirection, StudentStatus, ThreadStatus
from app.models import *
from app import db

def insert_email( message_id, subject, date, student_id, thread_id,direction=EmailDirection.INCOMING, is_read=False, body_text=None, body_html=None):
    email_instance = Email(
            message_id=message_id,
            subject=subject,
            date=date,
            body_text=body_text,
            body_html=body_html,
            student_id=student_id,
            thread_id=thread_id,
            direction=direction,
            is_read=is_read
        )
    db.session.add(email_instance)

    db.session.flush()
    return email_instance

def insert_student(email_address, badge_number, status= StudentStatus.ACTIVE,is_verified=False,name=None, surname=None ):
    student = Student(
        email_address=email_address,
        name=name,
        surname=surname,
        badge_number=badge_number,
        status= status,
        is_verified=is_verified
    )
    db.session.add(student)
    db.session.commit()
    return student


def insert_tag(name):
    tag = Tag(name=name)
    db.session.add(tag)
    db.session.commit()
    return tag

def insert_email_tag(email_message_id,tag_id ):
    email_tag= EmailTag(message_id=email_message_id,tag_id=tag_id)
    db.session.add(email_tag)
    db.session.commit()
    return email_tag

def insert_thread_tag(thread_id,tag_id ):
    thread_tag= ThreadTag(thread_id=thread_id,tag_id=tag_id)
    db.session.add(thread_tag)
    db.session.commit()
    return thread_tag


def insert_student_note(student_id):
    note = Note(student_id=student_id)
    db.session.add(note)
    db.session.commit()
    return note

def insert_thread_note(thread_id):
    note = Note(thread_id=thread_id)
    db.session.add(note)
    db.session.commit()
    return note


def insert_thread(created_at,status=ThreadStatus.OPEN):
    thread=Thread(created_at=created_at,updated_at=created_at,status=status)
    db.session.add(thread)
    db.session.commit()
    return thread
