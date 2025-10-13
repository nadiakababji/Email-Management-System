import time
import imaplib
from app.enums import EmailDirection
from app.exceptions import *
from app.models import *
from app.services.tag import add_basic_tags, assign_tags_to_email
from .Parsed_email import Parsed_email
from .thread_handler import ThreadHandler
from .email_handler import EmailHandler  
from imap_tools import MailBox, MailboxLoginError, MailboxLogoutError
from loguru import logger
import traceback
import socket


EMAIL = ""
PASSWORD = ""  
IMAP_SERVER = "imap.gmail.com"  

def check_mail():   

    add_basic_tags()

    done = False
    
    first_run_flags = True

    while not done:
            connection_start_time = time.monotonic()
            connection_live_time = 0.0

            try:
                with MailBox(IMAP_SERVER).login(EMAIL, PASSWORD, 'INBOX') as mailbox:
                  
                    if first_run_flags:
                        logger.info(f"['INBOX'] First run: fetching all emails...")
                        for msg in mailbox.fetch(mark_seen=False): 
                            msg2 = Parsed_email(msg)
                            if not Email.get_email_by_message_id(msg2.get_message_id()):
                                process_new_message(msg2)
                        first_run_flags= False  
                        logger.info(f"['INBOX'] First run complete.")

                   
                    while connection_live_time < 60:  
                        try:
                            responses = mailbox.idle.wait(timeout=30)  
                            logger.info(f"['INBOX'] IDLE responses: {responses}")

                            if responses:
                                # Fetch all emails newest first
                                for msg in reversed(list(mailbox.fetch(mark_seen=False))):

                                    msg2 = Parsed_email(msg)

                                    # If an already processed email is reached, it stops fetching
                                    if Email.get_email_by_message_id(msg2.get_message_id()):
                                        logger.info(f"['INBOX'] Already processed: {msg2.get_subject()}. Stop further processing.")
                                        break

                                    logger.info(f"['INBOX'] New email -> {msg2.get_date()} {msg2.get_subject()}")
                                    process_new_message(msg2) 

                        except KeyboardInterrupt:
                            logger.info(f"['INBOX'] Keyboard interrupt received, stopping...")
                            done = True
                            break

                        connection_live_time = time.monotonic() - connection_start_time

            except (
                TimeoutError, ConnectionError,
                imaplib.IMAP4.abort, MailboxLoginError, MailboxLogoutError,
                socket.herror, socket.gaierror, socket.timeout
            ) as e:
                logger.error(f"['INBOX'] Connection error: {e}\n{traceback.format_exc()}")
                logger.info("Reconnecting in 60 seconds...")
                time.sleep(60)


def process_new_message(msg: Parsed_email):
    """
    Processes a single email message.

    This function:
    - Determines if the email is incoming or outgoing.
    - Creates or retrieves a student record.
    - Creates or retrieves a thread.
    - Stores the email in the database.
    - Assigns tags to the email.

    Args:
        msg: Parsed email object
    Returns:
        None

    Raises:
        EmailProcessingError: If any part of processing fails.
    """

    try:

            sender = msg.get_sender_address().lower()
            recipient = msg.get_recipient_address().lower()

            if sender == EMAIL:
                new_email_direction = EmailDirection.OUTGOING
                student_email_address = recipient
            else:
                new_email_direction = EmailDirection.INCOMING
                student_email_address = sender


            #Check if email is of a student
            if not is_student_email(student_email_address):
                logger.info(f"Ignored non-student email: {student_email_address}")
                return

            student_id = Student.create_or_get_student(student_email_address)
    
            thread_id = ThreadHandler.get_or_create_thread(msg)
            
            new_message_id = EmailHandler.handle_new_email(msg, student_id, thread_id, new_email_direction)

            if new_message_id:
                assign_tags_to_email(new_message_id)

            db.session.commit()
            logger.info(f"Processed email successfully")

    except Exception as e:
        db.session.rollback()
        raise EmailError(f"Failed to process email ") from e


def is_student_email(email_address: str) -> bool:
    """
    Check if an email address belongs to a student (domain @studenti.unimi.it).

    Args:
        email_address (str): The email address to check.

    Returns:
        bool: True if it's a student email, False otherwise.
    """
    if not email_address or "@" not in email_address:
        return False

    email_address = email_address.strip().lower()
    return email_address.endswith("@studenti.unimi.it")

