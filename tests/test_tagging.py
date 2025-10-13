from datetime import datetime
from app.models import EmailTag, Tag, ThreadTag
from app.services.tag import assign_tags_to_email
from tests import utils
from app import db

def test_delete_tag(app, student, thread):
    """Tests that deleting a tag cascade delete all EmailTag and ThreadTag associations"""
    
    email = utils.insert_email("msg_1", "Email 1", datetime.now(), student.id, thread.id)
    tag = utils.insert_tag("important")

    utils.insert_email_tag(email.message_id, tag.id)
    utils.insert_thread_tag(thread.id, tag.id)

    assert len(EmailTag.query.all()) == 1
    assert len(ThreadTag.query.all()) == 1


    db.session.delete(tag)
    db.session.commit()

    assert len(EmailTag.query.all()) == 0
    assert len(ThreadTag.query.all()) == 0


def test_assign_tags_to_email_no_tags(app, student, thread):
    """
    Test that no tags are assigned when the email does not contain
    any keywords matching existing tags.
    """
    email = utils.insert_email(
        "no_tags",
        subject="",
        date=datetime.now(),
        student_id=student.id,
        thread_id=thread.id,
        is_read=False,
        body_text="This email has no tags",
        body_html=""
    )

    assign_tags_to_email(email.message_id)

    email_tags = EmailTag.query.filter_by(message_id=email.message_id).all()

    assert len(email_tags) == 0


def test_assign_tags_to_email_case_insensitive(app, student, thread):
    email = utils.insert_email("msg1", "thesIs", datetime.now(), student.id, thread.id, body_text="important question about thEsIs")

    tag=utils.insert_tag("Thesis")

    assign_tags_to_email(email.message_id)

    email_tags = EmailTag.query.all()
    assert len(email_tags) == 1
    assert email_tags[0].message_id == email.message_id
    assert email_tags[0].tag_id == tag.id




def test_assign_tags_to_email_multiple(app, student, thread):
    email = utils.insert_email(
        "3847s",
        subject="Thesis ",
        date=datetime.now(),
        student_id=student.id,
        thread_id=thread.id,
        is_read=False,
        body_text="can I ask for a @#+meetingsss? ",
        body_html=""
    )

    utils.insert_tag("Thesis")
    utils.insert_tag("Meeting")
    utils.insert_tag("Class")

    assign_tags_to_email(email.message_id)

    email_tags = EmailTag.query.filter_by(message_id=email.message_id).all()
    tag_ids = [et.tag_id for et in email_tags]

    assigned_tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
    assigned_tag_names = {tag.name for tag in assigned_tags}

    assert "Thesis" in assigned_tag_names
    assert "Meeting" in assigned_tag_names
    assert "Class" not in assigned_tag_names
    assert len(assigned_tag_names) == 2

