from loguru import logger
from app.exceptions import ThreadError
from app.services import Parsed_email
from .. import db
from ..models import Email, Thread


class ThreadHandler:
  
    @classmethod
    def get_or_create_thread(cls, msg: Parsed_email) -> int:
        """
        Retrieve an existing thread for a given email, or create a new one.

        Args:
            msg: Parsed_email object representing the email.

        Returns:
            thread_id: ID of the retrieved or newly created thread.

        Raises:
            ThreadError: If thread creation fails.
        """
        try:

            parent = cls.get_parent_email(msg)
            if parent:
                return parent.thread.id
        
            thread = Thread.create_new_thread(msg.get_date())

            db.session.add(thread)            
            db.session.flush()

            return thread.id

        except Exception as e:
            db.session.rollback()
            raise ThreadError(f"Failed to handle thread for message") from e
        
 
    @classmethod 
    def get_parent_email_by_in_reply_to(cls, msg: Parsed_email):
        """
        Returns the parent email using the 'In-Reply-To' header if it exists.

        Args:
            msg: Parsed_email object.

        Returns:
            Email object if found, else None.
        """
        email_in_reply_to = msg.get_in_reply_to()
        if not email_in_reply_to:
            return None
        
        email= Email.get_email_by_message_id(email_in_reply_to)
        if not email:
            return None
        
        return email
        
        

    @classmethod
    def get_parent_email_by_references(cls, msg: Parsed_email):
        """
        Returns the parent email by checking the 'References' header if it exists.

        Args:
            msg: Parsed_email object.

        Returns:
            Email object if found, else None.
        """
        references = msg.get_references()

        if not references:
            return None
        
        parent_email= None
        for i in range(len(references) - 1, -1, -1):  # start from the most recent parent
            ref = references[i]
            parent_email = Email.get_email_by_message_id(ref)
            if parent_email:
                return parent_email
        
        return parent_email
    

    @classmethod
    def get_parent_email(cls, msg: Parsed_email):
        """Returns the parent email record if it exists by checking In-Reply-To and References headers. Else returns None."""
        return cls.get_parent_email_by_in_reply_to(msg) or cls.get_parent_email_by_references(msg)

 
