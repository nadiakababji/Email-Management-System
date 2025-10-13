from datetime import datetime
import uuid
from app.enums import EmailDirection
from app.models import Email
from datetime import datetime
import pytest
from app.models import *
from app.enums import EmailDirection
from app import db
from app.services.email_handler import EmailHandler
from tests import utils
from tests.conftest import load_eml


@pytest.mark.parametrize("direction,expected_is_read", [
    (EmailDirection.INCOMING, False),
    (EmailDirection.OUTGOING, True)
])
def test_create_new_email_incoming_outgoing(app, student, thread, direction, expected_is_read):
    """
    Test creating a new email and check direction + is_read behavior.
    """
    message_id = f"test_msg_{direction.name}"
    subject = "Test Email"
    date = datetime.now()
    body_text = "Hello world"
    body_html = "<p>Hello world</p>"

    created_message_id = Email.create_new_email(
        message_id=message_id,
        subject=subject,
        date=date,
        body_text=body_text,
        body_html=body_html,
        student_id=student.id,
        thread_id=thread.id,
        direction=direction,
        is_read=expected_is_read
    )

    email_instance = Email.get_email_by_message_id(message_id)
    assert email_instance is not None
    assert email_instance.message_id == message_id
    assert email_instance.direction == direction
    assert email_instance.is_read == expected_is_read



def test_delete_email_cascade(app, student, thread):
    """
    Test that deleting an email:
    - Deletes its associated notes
    - Removes its tags
    - Deletes the thread if it becomes empty
    """

    # Create a tag
    tag = utils.insert_tag(name="Important")

    # Insert an email
    email = utils.insert_email(
        message_id="msg_1",
        subject="Email 1",
        date=datetime.now(),
        student_id=student.id,
        thread_id=thread.id
    )
    
        
    # Attach the tag to the thread
    utils.insert_email_tag(email.message_id, tag.id)
    
    # Ensure setup worked
    assert Email.query.count() == 1
    assert Tag.query.count() == 1
    assert len(email.tags) == 1

    # Delete the email
    Email.delete_email(email.message_id)

    # After deleting email:

    # 2. The thread should now be empty and thus deleted
    assert Thread.query.count() == 0

    # 3. The tag should no longer be associated with the email
    assert db.session.query(Tag).count() == 1  # Tag stays in DB
    assert tag.emails == []  # No threads linked to this tag






def test_generate_message_id_with_sender(app):
    """
    Test that generate_message_id produces a valid RFC 5322 Message-ID
    using the domain from the sender's email.
    """
    msg = load_eml('simple_email.eml')

    message_id = EmailHandler.generate_message_id(msg)

    assert message_id.startswith("<") and message_id.endswith(">"), \
        "Message-ID must start with '<' and end with '>'"

    inner = message_id[1:-1]
    local_part, domain = inner.split("@")

    assert domain == "studenti.unimi.it"

    timestamp_str, random_hex = local_part.split(".")
    assert timestamp_str.isdigit(), "Timestamp portion must be numeric"
    assert len(random_hex) == 32, "UUID hex must be 32 characters"

    uuid.UUID(hex=random_hex)

    
