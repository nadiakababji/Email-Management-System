from email.utils import parseaddr
import re

from loguru import logger

class Parsed_email:
    """
    A wrapper around a raw email message to provide convenient access 
    to headers, body, and metadata in a normalized format.

    Attributes:
        mail_message: The raw email message object.
    """

    def __init__(self, mail_message):
        self.mail_message = mail_message

    def get_flags(self):
        return self.mail_message.flags

    def is_read(self):
        return '\\Seen' in self.mail_message.flags
    
    def get_sender_address(self):
        _,email_address= parseaddr(self.mail_message.from_)
        return  email_address
    
    def get_recipient_address(self):
        """Returns the first recipient email address from the 'To' header."""
        to_addresses = self.mail_message.to
        if not to_addresses:
            return ""
        
        email_address = to_addresses[0]
        return email_address

    def get_message_id(self):
        message_id = self.mail_message.headers.get('message-id')
        if message_id:
            return message_id[0].strip().strip('<>')
        logger.exception("Message-ID header is missing or empty")
        raise 
    
    def get_subject(self):
        subject = self.mail_message.subject
        if subject:
            clean_subject = re.sub(r'^(re:\s*)+', '', subject, flags=re.IGNORECASE)
            return clean_subject.strip()
        return "No Subject"

    def get_date(self):
        date = self.mail_message.date
        if date:
            return date
        return None
    
    def get_body_text(self):
        text_part = self.mail_message.text
        if text_part:
            return text_part.strip()
        return None
    
    def get_body_html(self):
        html_part = self.mail_message.html
        if html_part:
            return html_part.strip()
        return None
    
    def get_in_reply_to(self):
        in_reply_to = self.mail_message.headers.get('in-reply-to')
        if in_reply_to:
            return in_reply_to[0].strip().strip('<>')
        return None
    
    def get_references(self):
        references = self.mail_message.headers.get('references')
        
        if references:
            return [ref.strip().strip('<>') for ref in references[0].split()]
        return []
    
