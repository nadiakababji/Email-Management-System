from sqlalchemy import  Enum, distinct, func, event, update
from app.exceptions import *
from .enums import EmailDirection, StudentStatus, ThreadStatus
from datetime import datetime, timezone
from app import db
from loguru import logger



class Student(db.Model):

    __tablename__ = 'students'  

    id = db.Column(db.Integer, primary_key=True)
    badge_number = db.Column(db.String(20), nullable=True, unique=True)
    email_address = db.Column(db.String(150), nullable=False,unique=True) 
    name = db.Column(db.String(150), nullable=True)
    surname = db.Column(db.String(150), nullable=True)
    is_verified = db.Column(db.Boolean, default=False)

    status = db.Column(
        db.Enum(StudentStatus, name="student_status_enum"),
        nullable=False,
        default=StudentStatus.ACTIVE
    )

    phone_number = db.Column(db.String(20), nullable=True)
    enrolment_year = db.Column(db.String(4), nullable=True)
    major = db.Column(db.String(100), nullable=True)
    major_type= db.Column(db.String(100), nullable=True)

    notes = db.relationship('Note', back_populates='student', cascade='all, delete-orphan')
    emails = db.relationship('Email', back_populates='student', cascade='all, delete-orphan') 
  

    @classmethod
    def create_or_get_student(cls, email_address, name=None, surname=None, badge_number=None, phone_number=None, enrolment_year=None, major=None, major_type=None):
        """
        Creates a new student record if it does not exist, else returns the existing student's ID.

        Args:
            email_address (str): Email of the student.
            name (str, optional): Student's first name.
            surname (str, optional): Student's last name.
            badge_number (str, optional): Student badge number.
            phone_number (str, optional): Student phone number.
            enrolment_year (str, optional): Year of enrollment.
            major (str, optional): Student major.
            major_type (str, optional): Type of major.

        Returns:
            int: ID of the student.
        """

        if not email_address:
            raise ValueError("Malformed sender email address. Cannot be None or empty string.")
        
        student = Student.query.filter_by(email_address=email_address).first()
        if student:
            return student.id
                
        student = cls(
            email_address = email_address,
            name = name,
            surname = surname,
            badge_number = badge_number,
            phone_number = phone_number,
            enrolment_year = enrolment_year,
            major = major,
            major_type = major_type
        )

        db.session.add(student)
        db.session.flush()
        logger.info(f'New student created: {student}')
        return student.id


    @classmethod
    def get_email_count_for_student(cls,student_id: int) -> int:
        """
        Get the count of the sent emails of a specific student

        Args:
            student_id (int)

        Returns:
            int: Number of emails.
        """
        return (
            db.session.query(func.count(Email.message_id))
            .filter(Email.student_id == student_id)
            .filter( Email.direction == EmailDirection.INCOMING)
            .scalar()
        )
    
    @classmethod    
    def get_thread_count_for_student(cls, student_id: int) -> int:
        """
        Get count of threads associated with a student.

        Args:
            student_id (int)

        Returns:
            int: Number of distinct threads.
        """
        return (
            db.session.query(func.count(distinct(Thread.id)))
            .join(Email)
            .filter(Email.student_id == student_id )
            .scalar()
        )
    
   
    @classmethod
    def delete_student_info(cls, student_id: int) -> None:
        """
        Delete all the student's threads and mark the student as DELETED.

        Args:
            student_id (int)
        """

        try:
            student = db.session.get(Student, student_id)
            if not student:
                raise StudentNotFoundError(f"Student with id {student_id} not found.")

            thread_ids = (
                db.session.query(Email.thread_id)
                .filter(Email.student_id == student_id)
                .distinct()
                .all()
            )

            thread_ids = [tid for (tid,) in thread_ids if tid is not None]
            for tid in thread_ids:
                Thread.delete_thread(tid)

            
            # Mark student as deleted
            student.status = StudentStatus.DELETED
            db.session.commit()
            logger.info(f"Student {student_id} and their emails successfully deleted.")

        except Exception as e:
            db.session.rollback()
            logger.exception(f"Failed to delete student {student_id}: {e}")
            raise


        
    @classmethod 
    def delete_student(cls, student_id: int) -> None:
        """
        Delete a student and cascade delete all related data.

        Args:
            student_id (int)

        Raises:
            StudentNotFoundError
            StudentDeleteError
        """
        try:
            student = cls.query.get(student_id)
            if not student:
                raise StudentNotFoundError(f"Student {student_id} not found.")

            db.session.delete(student)
            db.session.flush()
            logger.info(f"Student {student_id} and all related data successfully deleted.")

        except StudentNotFoundError:
           
            raise
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to delete student {student_id}: {e}")
            raise StudentDeleteError(f"Could not delete student {student_id}") from e
        

    def __str__(self):
        return f"{self.name or ''} {self.surname or ''} ({self.email_address})"




class Email(db.Model):
    __tablename__ = 'emails'
    
    message_id = db.Column(db.String(255), primary_key= True) 
    subject = db.Column(db.String(255), nullable=False)
    date = db.Column(db.DateTime(timezone=True), nullable=False)
    body_text = db.Column(db.Text, nullable=True)
    body_html = db.Column(db.Text, nullable=True)

    is_read = db.Column(db.Boolean, default=False)

    direction = db.Column(
    db.Enum(EmailDirection, name="email_direction_enum"),
    nullable=False
    )

    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=False)
    thread_id = db.Column(db.Integer, db.ForeignKey('threads.id', ondelete='CASCADE'),nullable=False)

    student = db.relationship('Student', back_populates='emails')
    tags = db.relationship('Tag', secondary='email_tags', back_populates='emails')
    thread = db.relationship('Thread', back_populates='emails')

    @classmethod 
    def create_new_email(cls, message_id, subject, date, body_text, body_html, student_id, thread_id,direction, is_read):
        '''Creates a new email record in the database. if thread is outgoing, is_read is automatically set as true'''
        
        email_instance = cls(
            message_id=message_id,
            subject=subject,
            date=date,
            body_text=body_text,
            body_html=body_html,
            student_id=student_id,
            thread_id=thread_id,
            direction=direction,
            is_read=is_read
        )
        db.session.add(email_instance)
        db.session.flush()
        logger.info(f'New email created: {email_instance} with id {email_instance.message_id}')

        return email_instance.message_id

    @classmethod
    def get_email_by_message_id(cls, message_id):
        '''Returns the email record if it exists with a given Message-ID. Else returns None.'''
        return db.session.query(cls).filter_by(message_id=message_id).first()
    

    @classmethod
    def delete_email(cls, message_id): 
        email = Email.query.get(message_id)
        if not email:
            raise EmailNotFoundError(f"Email with message_id={message_id} not found.")

        try:
            db.session.delete(email)
            db.session.commit()
            logger.info(f"Successfully deleted message_id={message_id}")


        except Exception as e:
            db.session.rollback()
            logger.exception(f"Database cleanup failed for message_id={message_id}: {e}")
            raise

    def __repr__(self):
        return f'<Email {self.message_id} {self.subject} - {self.date} - {self.student_id}>'
    

class Thread(db.Model):
    __tablename__ = 'threads'
    
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime(timezone=True), default=func.now())
    updated_at = db.Column(db.DateTime(timezone=True), default=func.now())
    status = db.Column(
        Enum(ThreadStatus, name="thread_status_enum"),
        nullable=False,
        default=ThreadStatus.OPEN
    )

    emails = db.relationship('Email', back_populates='thread', order_by='Email.date.asc()',cascade='all, delete-orphan')
    notes = db.relationship('Note', back_populates='thread',cascade='all, delete-orphan')
    tags = db.relationship('Tag', secondary='thread_tags', back_populates='threads', passive_deletes=True)

    @classmethod
    def create_new_thread(cls, created_at):
        thread = cls(created_at=created_at,updated_at=created_at)
        db.session.add(thread)
        db.session.flush()
        logger.info(f'New thread created: {thread}')
        return thread
    
    @classmethod
    def delete_thread(cls, thread_id): 
        try:
            thread = Thread.query.get(thread_id)
            if not thread:
                raise ThreadNotFoundError(f"Thread {thread_id} not found.")

            db.session.delete(thread)
            db.session.flush()  
            logger.info(f"Thread {thread_id} and all its emails successfully deleted.")

        except ThreadNotFoundError:
            raise
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to delete thread {thread_id}: {e}")
            raise ThreadDeleteError(f"Could not delete thread {thread_id}") from e

    
    @classmethod
    def get_threads_with_last_email(cls, status=None, student_id=None):

        query = cls.query

        if status:
            query = query.filter_by(status=status)

        if student_id:
            query = query.join(Email).filter(Email.student_id == student_id).distinct()

        threads = query.order_by(cls.updated_at.desc()).all()

        result = []
        for thread in threads:
           
            emails = thread.emails
            if emails:  
                last_email = emails[-1]
                result.append((thread, last_email))
           

        return result
    

    def __repr__(self):
        return f'<Thread {self.id} - Last updated {self.updated_at}>'
    



class Note(db.Model):
    __tablename__ = 'notes'

    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.Text, nullable=True)
    date = db.Column(db.DateTime(timezone=True), default=func.now())

    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=True)
    thread_id = db.Column(db.Integer, db.ForeignKey('threads.id', ondelete='CASCADE'), nullable=True)

    student = db.relationship('Student', back_populates='notes')
    thread = db.relationship('Thread', back_populates='notes')


    @classmethod
    def create_new_note(cls, body, student_id=None, thread_id=None):
        '''
        Adds a new note, optionally linked to a student or thread.
        '''
        if not (student_id or thread_id) or not body:
            raise ValueError('Invalid input.')
        
        note = cls(body=body, student_id=student_id, thread_id=thread_id)
        
        db.session.add(note)
        db.session.commit()
        return note.id


    @classmethod
    def delete_note(cls, note_id):
    
        note = cls.query.get(note_id)
        if not note:
            raise NoteNotFoundError(f"Note with ID {note_id} not found.")
        
        db.session.delete(note)
        db.session.commit()


    @classmethod
    def update_note(cls, note_id, new_body):
        '''
        Update the body of a note and updates its timestamp.
        '''
        note = cls.query.get(note_id)
        if not note:
            raise NoteNotFoundError(f"Note with ID {note_id} not found.")
        
        if not new_body:
            raise ValueError('Invalid input.')
        
        note.body = new_body
        note.date =  datetime.utcnow() 
        db.session.commit()


    @classmethod
    def get_notes_for_student(cls, student_id):
        '''
        Returns a list of all notes for a given student.
        '''
        return cls.query.filter_by(student_id=student_id).order_by(cls.date.desc()).all()

    @classmethod
    def get_notes_for_thread(cls, thread_id):
        '''
        Returns a list of all notes for a given thread.
        '''
        return cls.query.filter_by(thread_id=thread_id).order_by(cls.date.desc()).all()
    
    def __repr__(self):
            return f'<Note {self.id} - {self.body[:20]}...>'
    

    

class Tag(db.Model):
    __tablename__ = 'tags'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)

    emails = db.relationship('Email', secondary='email_tags', back_populates='tags',passive_deletes=True)
    threads = db.relationship('Thread', secondary='thread_tags', back_populates='tags',passive_deletes=True)
   
    def __repr__(self):
        return f'<Tag {self.id} {self.name}>'


class EmailTag(db.Model):
    __tablename__ = 'email_tags'
    message_id = db.Column(db.String, db.ForeignKey('emails.message_id', ondelete='CASCADE'), primary_key=True)
    tag_id = db.Column(db.Integer, db.ForeignKey('tags.id', ondelete='CASCADE'), primary_key=True)


    def __repr__(self):
        return f'<EmailTag {self.message_id} - {self.tag_id}>'
    
class ThreadTag(db.Model):
    __tablename__ = 'thread_tags'

    thread_id = db.Column(db.Integer, db.ForeignKey('threads.id', ondelete='CASCADE'), primary_key=True)
    tag_id = db.Column(db.Integer, db.ForeignKey('tags.id', ondelete='CASCADE'), primary_key=True)

    def __repr__(self):
        return f'<ThreadTag {self.thread_id} - {self.tag_id}>'




@event.listens_for(Email, 'before_delete')
def delete_thread_if_empty(mapper, connection, target):
    """
    Event listener to automatically delete a thread if it has no remaining emails.
    """

    # Count remaining emails in the thread
    remaining_count = db.session.query(Email).filter(Email.thread_id == target.thread_id).count()

    # If this is the last email, delete the thread
    if remaining_count == 1:  
        thread = db.session.get(Thread, target.thread_id)
        if thread:
            db.session.delete(thread)



@event.listens_for(Email, "after_insert")
def update_thread_on_new_email(mapper, connection, target: "Email"):

    thread = db.session.get(Thread, target.thread_id)
    if not thread:
        return


    email_date_utc = target.date.astimezone(timezone.utc)
    thread_updated_utc = thread.updated_at.astimezone(timezone.utc)

    new_status=thread.status
    needs_update=False

    # Determin thread status
    if email_date_utc >= thread_updated_utc:
        needs_update=True
        if target.direction == EmailDirection.INCOMING:
            new_status = ThreadStatus.NEEDS_RESPONSE
        else:
            new_status = ThreadStatus.WAITING_FOR_STUDENT

    if needs_update:
        connection.execute(
            update(Thread)
            .where(Thread.id == target.thread_id)
            .values(
                status=new_status,
                updated_at=email_date_utc
            )
        )

        logger.info(f"Thread {target.thread_id} updated -> {new_status}")
