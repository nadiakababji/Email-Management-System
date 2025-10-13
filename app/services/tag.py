
from app.models import *


def add_basic_tags():
    """
    Adds a set of predefined basic tags to the database if they do not already exist.
    """
    basic_tags = ["importante", "todo", "follow-up", "tesi", "ricerca", "colloquio", "dubbio", 'esame', 'lezione']
    for tag_name in basic_tags:
        existing_tag = db.session.query(Tag).filter_by(name=tag_name).first()
        if not existing_tag:
            tag = Tag(name=tag_name)
            db.session.add(tag)
    db.session.commit()

def assign_tags_to_email(message_id: str):
    """
    Assigns tags to an email based on keywords in its subject, text, or HTML body.
    Only adds tags not already assigned to the email.

    Args:
        message_id: The ID of the email to tag.
    """
    email = db.session.query(Email).filter_by(message_id=message_id).first()
    
    if not email:
        print(f"Email with id {message_id} not found.")
        return
    
    tags = db.session.query(Tag).all()

    for tag in tags:
        if (
            tag.name.lower() in (email.subject or "").lower()
            or tag.name.lower() in (email.body_html or "").lower()
            or tag.name.lower() in (email.body_text or "").lower()
        ):            
            existing_tag = db.session.query(EmailTag).filter_by(message_id=email.message_id, tag_id=tag.id).first()
            if not existing_tag:
                # If not already tagged, add the tag to the email
                email_tag = EmailTag(message_id=email.message_id, tag_id=tag.id)
                db.session.add(email_tag)
            
    db.session.flush()

