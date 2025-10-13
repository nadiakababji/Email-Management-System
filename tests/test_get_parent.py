from datetime import datetime
from app.enums import  EmailDirection
from app.services.thread_handler import ThreadHandler
from tests import utils
from tests.conftest import load_eml


def test_get_parent_email_by_in_reply_to(app, student, thread):
    """Test finding parent via `In-Reply-To` header."""

    msg1 = load_eml('simple_email.eml')
    msg1_email_instance = utils.insert_email(
        msg1.get_message_id(), "subject", datetime.now(), student.id, thread.id
    )

    msg2 = load_eml('a_reply_to_Simple_email.eml')
    msg2_parent = ThreadHandler.get_parent_email_by_in_reply_to(msg2)

    assert msg2_parent.message_id == msg1_email_instance.message_id


def test_get_parent_email_by_in_reply_to_missing_header(app):
    """Test behavior when `In-Reply-To` header is missing."""
    msg1 = load_eml('simple_email.eml')
    parent = ThreadHandler.get_parent_email_by_in_reply_to(msg1)
    assert parent is None


def test_get_parent_email_by_references(app, student, thread):
    """Test finding parent via `References` header."""
    msg1 = load_eml('simple_email.eml')
    msg1_email_instance = utils.insert_email(
        msg1.get_message_id(), "subject", datetime.now(), student.id, thread.id
    )

    msg2 = load_eml('a_reply_to_simple_email.eml')
    parent = ThreadHandler.get_parent_email_by_references(msg2)
    assert parent.message_id == msg1_email_instance.message_id


def test_get_parent_email_by_references_missing_header(app):
    """Test behavior when `References` header is missing."""
    msg = load_eml('simple_email.eml')
    parent = ThreadHandler.get_parent_email_by_references(msg)
    assert parent is None


def test_get_parent_email_multiple_references(app, student, thread):
    """Test that the last reference in multiple References is picked as parent."""
    msg1 = load_eml('simple_email.eml')
    email1 = utils.insert_email(msg1.get_message_id(), "subject1", datetime.now(), student.id, thread.id)

    msg2 = load_eml('a_reply_to_simple_email.eml')
    email2 = utils.insert_email(msg2.get_message_id(), "subject2", datetime.now(), student.id, thread.id)

    msg3 = load_eml('a_reply_to_a_reply_to_simple_email.eml')
    parent = ThreadHandler.get_parent_email_by_references(msg3)
    assert parent.message_id == email2.message_id


def test_get_parent_through_in_reply_to(app, student, thread):
    """Test that general parent retrieval works."""
    msg1 = load_eml('simple_email.eml')
    msg1_email_instance = utils.insert_email(
        msg1.get_message_id(), "subject", datetime.now(), student.id, thread.id
    )

    msg2 = load_eml('a_reply_to_simple_email.eml')
    parent = ThreadHandler.get_parent_email(msg2)
    assert parent.message_id == msg1_email_instance.message_id


def test_get_parent_through_references_fallback(app, student, thread):
    """Test fallback to References if `In-Reply-To` is missing."""
    msg1 = load_eml('simple_email.eml')
    msg1_email_instance = utils.insert_email(
        msg1.get_message_id(), "subject", datetime.now(), student.id, thread.id
    )

    msg2 = load_eml('just_with_references_email.eml')#msg that doesnt contain 'In-Reply-To' header
    parent = ThreadHandler.get_parent_email(msg2)
    assert parent.message_id == msg1_email_instance.message_id


def test_get_parent_no_in_reply_to_no_references(app, student, thread):
    """Test behavior when email has neither `In-Reply-To` nor `References`."""
    msg1 = load_eml('simple_email.eml')
    parent = ThreadHandler.get_parent_email(msg1)
    assert parent is None


def test_get_parent_deleted_parent(app, student, thread):
    """Test behavior when the referenced parent email has been deleted."""
    msg1 = load_eml('a_reply_to_simple_email.eml')
    parent = ThreadHandler.get_parent_email(msg1)
    assert parent is None


