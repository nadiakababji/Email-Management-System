import time
import uuid
from email.utils import parseaddr
from app.enums import EmailDirection
from app.exceptions import EmailError
from app.services import Parsed_email
from .. import db
from ..models import Email


class EmailHandler:
    @classmethod
    def handle_new_email(cls, msg: Parsed_email, student_id: int, thread_id: int, direction: EmailDirection) -> str:
        """
        Processes a new message and creates an Email record in the database.

        Args:
            msg: The Parsed_email message object
            student_id: ID of the student associated with the email.
            thread_id: ID of the thread the email belongs to.
            direction (EmailDirection): Direction of the email (INCOMING or OUTGOING).

        Returns:
            str: The message_id of the created or retrieved Email record.

        Raises:
            EmailError: If processing or database insertion fails.
        """
        try:
            # Use existing message ID or generate one
            message_id = msg.get_message_id()
            if not message_id:
                message_id = cls.generate_message_id(msg)

            # Extract email fields
            text_body = msg.get_body_text()
            html_body = msg.get_body_html()
            subject = msg.get_subject()
            date = msg.get_date()

            # Determin is_read value 
            is_read = msg.is_read() or direction == EmailDirection.OUTGOING

            # Create email record
            email_instance_id = Email.create_new_email(message_id, subject, date, text_body, html_body, student_id, thread_id, direction, is_read)

            return email_instance_id

        except Exception as e:
            db.session.rollback()
            raise EmailError("Failed to handle new email") from e


    @staticmethod
    def generate_message_id(msg: Parsed_email) -> str:
        """
        Generate an RFC 5322-compliant Message-ID.

        Format: <unique-string@domain>

        Args:
            msg: The email message object

        Returns:
            str: Generated Message-ID.

        """
        #  Determine domain
        sender_address = msg.get_sender_address()
        domain = EmailHandler.get_domain_from_sender(sender_address)

        #  Generate unique local-part
        timestamp = int(time.time() * 1_000_000) 
        random_part = uuid.uuid4().hex          
        local_part = f"{timestamp}.{random_part}"

        #  Return formatted Message-ID
        return f"<{local_part}@{domain}>"
    

    @staticmethod
    def get_domain_from_sender(sender_address: str) -> str | None:
        """
        Extract the domain portion from an email address.

        Args:
            sender_address (str): Full sender email string (e.g., "Name <user@example.com>").

        Returns:
            Optional[str]: Domain part of the email (e.g., "example.com"), or None if invalid.
        """
        if not sender_address:
            return None
        _, email_address = parseaddr(sender_address)
        return email_address.split('@')[-1]
