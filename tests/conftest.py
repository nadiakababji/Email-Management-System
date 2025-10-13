import os
import pytest
from datetime import datetime
from imap_tools import MailMessage
from app import create_app, db
from app.models import Student, Thread
from app.enums import StudentStatus, ThreadStatus
from app.services.Parsed_email import Parsed_email


@pytest.fixture
def app():
    class TestConfig:
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        SQLALCHEMY_TRACK_MODIFICATIONS = False
        TESTING = True
        DEBUG = True
        ENV = 'testing'
        SECRET_KEY = 'test_secret'

    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def student(app):
    s = Student(
        email_address="teststudent@example.com",
        name="Test",
        surname="Student",
        badge_number="TEST123",
        is_verified=False,
        status=StudentStatus.ACTIVE,
        phone_number="1234567890",
        enrolment_year="2025",
        major="Computer Science",
        major_type="Bachelor"
    )
    db.session.add(s)
    db.session.commit()
    yield s
    db.session.delete(s)
    db.session.commit()


@pytest.fixture
def thread(app):
    t = Thread(
        created_at=datetime.now(),
        updated_at=datetime.now(),
        status=ThreadStatus.OPEN
    )
    db.session.add(t)
    db.session.commit()
    yield t
    db.session.delete(t)
    db.session.commit()




def load_eml(filename):
    path = os.path.join('tests', 'messages', filename)
    with open(path, 'rb') as f:
        raw_email = f.read()
    msg = MailMessage.from_bytes(raw_email)
    return Parsed_email(msg)
