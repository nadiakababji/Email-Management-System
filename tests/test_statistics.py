from datetime import datetime, timedelta, timezone
import pytest
from app.enums import *
from app.services.statistics import *
from tests.utils import insert_email, insert_thread


def test_get_email_activity_weekly(student, thread):
    now = datetime.now(timezone.utc)   

    # Email inside the 7-day window
    insert_email(
        message_id="in_last_week",
        subject="Weekly Email",
        date=now ,
        student_id=student.id,
        thread_id=thread.id,
        direction=EmailDirection.INCOMING
    )

    # Email older than 7 days (should not count)
    insert_email(
        message_id="old_email",
        subject="Old Email",
        date=now - timedelta(days=10),
        student_id=student.id,
        thread_id=thread.id,
        direction=EmailDirection.INCOMING
    )
    emails = Email.query.all()
    print([(e.message_id, e.date, e.direction) for e in emails])


    count = get_email_activity(period=Period.WEEKLY, direction=EmailDirection.INCOMING)
    assert count == 1


def test_get_email_activity_monthly(student, thread):
    now = datetime.now(timezone.utc)

    insert_email(
        message_id="monthly_email",
        subject="Monthly Email",
        date=now - timedelta(days=15),
        student_id=student.id,
        thread_id=thread.id,
        direction=EmailDirection.INCOMING
    )
    insert_email(
        message_id="another_email",
        subject="Monthly Email",
        date=now - timedelta(days=40),
        student_id=student.id,
        thread_id=thread.id,
        direction=EmailDirection.INCOMING
    )

    count = get_email_activity(period=Period.MONTHLY, direction=EmailDirection.INCOMING)
    assert count == 1


def test_get_email_activity_invalid_period_raises():
    with pytest.raises(ValueError):
        get_email_activity(period="INVALID", direction=EmailDirection.INCOMING.value)


# get_closed_thread_activity
def test_get_closed_thread_activity_weekly(student):
    now = datetime.now(timezone.utc) 

    # Thread that was recently completed
    thread = insert_thread(created_at=now - timedelta(days=3), status=ThreadStatus.COMPLETED)
    count = get_closed_thread_activity(period=Period.WEEKLY)
    assert count == 1

    # Add an email linked to that thread (so it updates the thread status )
    insert_email(
        message_id="closed_thread_email",
        subject="Closed Email",
        date=now - timedelta(days=1),
        student_id=student.id,
        thread_id=thread.id,
        direction=EmailDirection.INCOMING
    )

    count = get_closed_thread_activity(period=Period.WEEKLY)
    assert count == 0


def test_get_closed_thread_activity_excludes_old(student):
    now = datetime.now(timezone.utc)

    # Thread closed but updated more than 7 days ago → should not count
    insert_thread(created_at=now - timedelta(days=20), status=ThreadStatus.COMPLETED)

    count = get_closed_thread_activity(period=Period.WEEKLY)
    assert count == 0


def test_get_closed_thread_activity_invalid_period_raises():
    with pytest.raises(ValueError):
        get_closed_thread_activity(period="INVALID")