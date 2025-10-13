from flask_admin import Admin, expose, BaseView,AdminIndexView
from flask_admin.contrib.sqla import ModelView
from flask import flash, redirect, request, url_for
from markupsafe import Markup
from wtforms.validators import DataRequired
from app.enums import Period
from app.exceptions import *
from app.services.statistics import get_closed_thread_activity, get_email_activity
from .models import *
from . import db


class BaseSecureModelView(ModelView):
  
    def create_form(self, obj=None):
        return super().create_form(obj)
    

class HomePage(AdminIndexView):

  
    @expose('/')
    def index(self, **kwargs):
        """
        Displays the admin index page showing all threads and the last email added to them.

        - Optionally filters threads by a 'status' query parameter (ThreadStatus enum).
        - Shows all threads if no or invalid status is provided.
        - On errors, falls back to showing all threads and flashes a warning.
        """
        thread_status_string = request.args.get('status')
        status = None  # None means "all"
        conversations = []

        try:
            if thread_status_string:
                try:
                    # Try converting to enum
                    status = ThreadStatus(thread_status_string)
                    conversations = Thread.get_threads_with_last_email(status)
                except ValueError:
                    conversations = Thread.get_threads_with_last_email()
                    status = None
                    flash("Invalid status filter, showing all conversations.", "warning")
            else:
                conversations = Thread.get_threads_with_last_email()
        except Exception as e:
            logger.exception(f"Failed to fetch threads for index page: {e}")
            conversations = Thread.get_threads_with_last_email()
            status = None
            flash("Failed to load conversations.", "danger")

        return self.render(
            'admin/index.html',
            conversations=conversations,
            current_status=status
        )


class EmailModelView(BaseSecureModelView):
    list_template = 'admin/costum_email_list.html'

    column_searchable_list = ['subject','body_text', 'body_html']
    column_filters = ['date', 'body_text', 'body_html', 'student_id', 'thread_id', 'is_read','tags']

    column_list = ['direction','date', 'subject','content', 'tags' ,'details']
    page_size = 10
    can_delete = False
    can_create = False
    can_edit = False
    can_view_details = True
    form_args = {
    'body_text': {
        'label': 'Content',
        'validators': [DataRequired()]
    }
    }
    
    column_labels = dict(
     body_text='Content'
    )
    
    form_widget_args = {
    'body_text': {
        'style': 'background-color: green; border: 2px solid red; height: 200px;'
    },
    'subject': {
        'class': 'form-control custom-input'
    }
    }


    def _details_formatter(view, context, model, name):
        url = url_for('thread_view.view_thread', thread_id=model.thread_id)  
        return Markup(f'<a href="{url}" class="btn btn-primary btn-sm">Details</a>')


    def _tags_formatter(view, context, model, name):
        if not model.tags:
            return ''
        tags = ', '.join(tag.name for tag in model.tags)
        return tags

    def _body_formatter(view, context, model, name):
        body_text = model.body_text or ""
        return body_text[:100] + "…" if len(body_text) > 100 else body_text

    column_formatters = {
        'details': _details_formatter,
        'tags': _tags_formatter,
        'content':  _body_formatter
    }


    @expose('/delete/<string:message_id>', methods=['POST'])
    def delete_email(self, message_id, **kwargs):
        try:
           Email.delete_email(message_id)
           flash("Email successfully deleted.", "success") 

        except Exception as e:
            flash(f"Failed to delete email", "danger")

        return redirect(request.form.get('next') or url_for('admin.index'))



class ThreadModelView(BaseSecureModelView):


    @expose('/thread/<string:thread_id>/detail', methods=['GET'])
    def view_thread(self, thread_id, **kwargs):
        """
        Retrives all thread's information to display:
        - Retrives all emails and markes them as read if they are not already.
        - Retrives associated student information.
        - Retrives the list of availible tags.
        """

        try:
            thread = Thread.query.filter_by(id=thread_id).first()
            if not thread:
                raise ThreadNotFoundError 
            
            for email in thread.emails:
                if not email.is_read:
                    email.is_read = True
            db.session.commit()            

            emails_in_thread = thread.emails
            student= None
            if emails_in_thread:
                student = emails_in_thread[0].student
            available_tags=  db.session.query(Tag.id, Tag.name).all()
        except Exception as e:
            logger.exception(f"Failed to show email details: {e}")
            flash("Failed to view email details.", "danger")
            return redirect(request.form.get('next') or url_for('admin.index'))

        return self.render(
            'admin/thread_detail.html',
            thread=thread,
            emails_in_thread=emails_in_thread,
            student=student,
            available_tags=available_tags
            
        )

        
    @expose("/note/edit/<int:note_id>", methods=["POST"])
    def edit_note(self,note_id):
        """
        Upadates the contents of a note.
        """
        note = Note.query.get_or_404(note_id)
        note.body = request.form.get("note_body")
        db.session.commit()
        flash("Note updated successfully.", "success")
        return redirect(request.form.get("next"))


    @expose("/note/delete/<int:note_id>", methods=["POST"])
    def delete_note(self, note_id):
        """
        Deletes a note from the DB.
        """
        note = Note.query.get_or_404(note_id)
        db.session.delete(note)
        db.session.commit()
        flash("Note deleted successfully.", "success")
        return redirect(request.form.get("next"))


    @expose('/thread/<int:thread_id>/delete', methods=['POST'])
    def delete_thread(self, thread_id, **kwargs):
        """
        Deletes a thread from the DB.
        """
        try:
            Thread.delete_thread( thread_id)
            db.session.commit()
            flash("Conversation successfully deleted.", "success")
            return redirect(request.form.get('next') or url_for('admin.index'))


        except Exception as e:
            db.session.rollback()
            logger.exception(f"Unexpected error while deleting thread {thread_id}: {e}")
            flash(f"An unexpected error occurred while deleting the thread.", "danger")
            return redirect(request.form.get('next') or url_for('admin.index'))

    @expose('/thread/<int:thread_id>/update_status', methods=['POST'])
    def update_status(self, thread_id):
        new_status_str = request.form.get('status')
        thread = Thread.query.get_or_404(thread_id)

        try:
            new_status = ThreadStatus(new_status_str)
            thread.status = new_status
            thread.updated_at= func.now()
            db.session.commit()
            flash(f"Thread status successfully updated", "success")
        except ValueError:
            flash("An unexpected error occurred while updating status", "danger")

        return redirect(request.form.get('next') or url_for('thread_view.detail', thread_id=thread.id))





class TagModelView(BaseSecureModelView):
    form_columns = ['name', 'description']

    @expose("/email/<string:message_id>/tag/<int:tag_id>/delete", methods=["POST"])
    def delete_email_tag(self, message_id, tag_id):
        """
        Removes a tag from a specific email.
        """ 
        try:
            email_tag = EmailTag.query.filter_by(message_id=message_id, tag_id=tag_id).first()

            if email_tag:
                db.session.delete(email_tag)
                db.session.commit()
                flash("Tag successfully deleted", "success")
            else:
                 flash("An unexpected error occurred while deleting tag.", "danger")
        except Exception as e:
            flash("An unexpected error occurred while deleteing tag.", "danger")

        return redirect(request.form.get('next') or url_for('admin.index'))

    @expose("/email/<string:message_id>/tag/add", methods=["POST"])
    def add_email_tag(self, message_id):
        """
        Adds a tag to a specific email.
        """
        tag_id = request.form.get("tag_id", type=int)
        if not message_id or not tag_id:
            flash(f"Email or Tag not selected tag:{tag_id}, email: {message_id}.", "danger")
            return redirect(request.form.get('next') or url_for('admin.index'))

        try:
            new_email_tag=EmailTag(tag_id=tag_id, message_id=message_id)
            db.session.add(new_email_tag)
            db.session.commit()
            flash("Tag successfully added", "success")
        except Exception as e:
            flash("An unexpected error occurred while adding tag.", "danger")

        return redirect(request.form.get('next') or url_for('admin.index'))
    
    
    @expose("/thread/<int:thread_id>/tag/<int:tag_id>/delete", methods=["POST"])
    def delete_thread_tag(self, thread_id, tag_id):
        """
        Deletes a tag from a specific thread.
        """
        try:
            thread_tag = ThreadTag.query.filter_by(thread_id=thread_id, tag_id=tag_id).first()

            if thread_tag:
                db.session.delete(thread_tag)
                db.session.commit()
                flash("Tag successfully deleted", "success")
            else:
                 flash("An unexpected error occurred while deleteing tag.", "danger")
        except Exception as e:
            flash("An unexpected error occurred while deleteing tag.", "danger")

        return redirect(request.form.get('next') or url_for('admin.index'))
    

    @expose("/thread/<int:thread_id>/tag/add", methods=["POST"])
    def add_thread_tag(self, thread_id):
        """
        Adds a tag to a specific thread.
        """
        tag_id = request.form.get("tag_id", type=int)
        if not thread_id or not tag_id:
            flash(f"Email or Tag not selected tag:{tag_id}, thread: {thread_id}.", "danger")
            return redirect(request.form.get('next') or url_for('admin.index'))

        try:
            new_thread_tag=ThreadTag(tag_id=tag_id, thread_id=thread_id)
            db.session.add(new_thread_tag)
            db.session.commit()
            flash("Tag successfully added", "success")
        except Exception as e:
            flash("An unexpected error occurred while adding tag.", "danger")
            

        return redirect(request.form.get('next') or url_for('admin.index'))
                


        
class StudentModelView(BaseSecureModelView):
    form_columns = ['badge_number', 'email_address', 'name', 'surname', 'email_address', 'is_verified', 'major', 'status']


    column_list = ['badge_number','name', 'surname', 'email_address', 'is_verified', 'major', 'details']
    column_searchable_list = ['badge_number', 'email_address' ,'name', 'surname', 'phone_number']
    column_filters = ['is_verified', 'major', 'enrolment_year', 'status']

    page_size = 10
    can_delete = False
    can_view_details = True
    can_export = True

    def _details_formatter( self, context, model, name):
        url = url_for('student_view.student_detail', student_id=model.id) 
        return Markup(f'<a class="btn btn-primary btn-sm" href="{url}">Details</a>')

    column_formatters = {
        'details': _details_formatter
    }


    column_labels = dict(
        student_badge_number='Badge ID',
        name='Name',
        surname='Surname',
        email_address='Email',
        is_verified='Verified'
    )


    @expose('/detail/<int:student_id>')
    def student_detail(self, student_id, **kwargs):
        """
        Displays detailed information about a specific student.

        - Retrieves student data by ID if found.
        - Loads related conversation threads, email counts, and thread counts.
        - On failure, logs the error, flashes a message, and redirects to the index.
        """
        try:
            student = Student.query.get_or_404(student_id)

            conversations = Thread.get_threads_with_last_email(
                student_id=student_id
            )

            email_counts = Student.get_email_count_for_student(student_id)
            thread_counts = Student.get_thread_count_for_student(student_id)

        except Exception as e:
            logger.exception(f"Error while fetching student data (ID: {student_id}) :{e}")
            flash(f"An unexpected error occurred while retrieving the student's data")
            return redirect(request.form.get('next') or url_for('admin.index'))

        return self.render("admin/student_detail.html", student=student, conversations=conversations, notes=student.notes, email_counts=email_counts, thread_counts=thread_counts)


    @expose('/student/<int:student_id>/verify', methods=['POST'])
    def verify_student(self,student_id):
        """
        Marks a student as verified.

        - Updates the 'is_verified' flag in the database.
        - Commits the change and shows a success message.
       - If an error occurs, flashes an error and rolls back.
        """
        try:
            student = Student.query.get(student_id)
            if student:
                student.is_verified = True
                db.session.commit()
                flash(f"{student.name} is now verified!", "success")
                return redirect(url_for('student_view.student_detail', student_id=student.id))

            else:
                flash("Student not found.", "danger")

        except Exception as e:
            db.session.rollback()
            logger.exception(f"Error while trying to verify student (ID: {student_id}) :{e}")
            flash("An unexpected error occurred.", "danger")
        return redirect(url_for('student_view.student_detail', student_id=student.id))


    @expose('/student/<int:student_id>/delete', methods=['POST'])
    def delete_student_info(self, student_id ,**kwargs):
        """
        Deletes student's related info from the system.

        - Removes the student associated data while keeping the student record.
        - Commits the change and shows a success message.
        - If an error occurs, flashes an error and rolls back.
        """
        try:
            Student.delete_student_info(student_id)
            db.session.commit()
            flash("Student deleted successfully!", "success")
            return redirect(url_for('admin.index')) 

        except Exception as e:
            db.session.rollback()
            logger.exception(f"Unexpected error while deleting student {student_id}: {e}")
            flash(f"An unexpected error occurred.", "danger")
            return redirect(url_for('admin.index'))
        
        

class NoteModelView(BaseSecureModelView):
        column_list = ['id','student_id', 'thread_id', 'body', 'date']

        @expose('/note/add', methods=['POST'])
        def add_note(self, **kwargs):
            """
            Adds a new note linked to a student or a thread.

            - Extracts `student_id`, `thread_id`, and `note_body` from the POST form.
            - Creates a new Note entry in the database.
            - Commits the change and shows a success message.
            - If an error occurs, flashes an error and rolls back.
            """
            student_id = request.form.get('student_id', type=int)
            thread_id = request.form.get('thread_id', type=int)
            body = request.form.get('note_body', '').strip()
            try:
                Note.create_new_note(body=body, student_id=student_id, thread_id=thread_id)
                flash("Note added successfully!", "success")
        
            except Exception as e:
                db.session.rollback()
                logger.exception(f"Error while trying to create a new note:{e}")

                flash(f"An unexpected error occurred.", "danger")


            next_url = request.form.get('next') or request.referrer or url_for('admin.index')
            return redirect(next_url)
        
        @expose('/note/<int:note_id>/delete', methods=['POST'])
        def delete_note(self, note_id, **kwargs):
            """
            Deletes an existing note by its ID.
            """

            try:
                Note.delete_note(note_id)
                flash("Note successfully deleted!", "success")
            except Exception as e:
                db.session.rollback()
                flash(f"An unexpected error occurred.", "danger")

            return redirect(request.form.get('next') or request.referrer or url_for('admin.index'))

        @expose('/note/<int:note_id>/update', methods=['POST'])
        def update_note(self,note_id, **kwargs):
            """
            Updates the content of an existing note.
            """
            body=request.form.get('note_body')
            try:
                Note.update_note(note_id,body)
                flash("Note added successfully!", "success")
            except Exception as e:
                db.session.rollback()
                flash(f"An unexpected error occurred", "danger")

            return redirect(request.form.get('next') or request.referrer or url_for('admin.index'))


class EmailTagModelView(BaseSecureModelView):
    form_columns = ['message_id', 'tag_id']


class Statistics( BaseView):
    @expose('/')
    def index(self):
        """
        Renders the statistics dashboard.

        - Gathers email and thread activity data for each period and direction.
        - If an error occurs, flashes an error and rolls back.
        """
        try:
           
            periods = [Period.WEEKLY, Period.MONTHLY, Period.YEARLY]
            directions = [EmailDirection.INCOMING, EmailDirection.OUTGOING]

            email_stats = {direction: {} for direction in directions}
            closed_thread_stats = {}

            for period in periods:
                for direction in directions:
                    email_stats[direction][period] = get_email_activity(
                         period, direction
                    )
                closed_thread_stats[period] = get_closed_thread_activity( period)
        except Exception as e:
            db.session.rollback()
            logger.exception(f"Error while trying to show statistics: {e}")
            flash("An unexpected error occurred while retrieve statistics.", "danger")

        return self.render(
            "admin/statistics.html",
            email_stats=email_stats,
            closed_thread_stats=closed_thread_stats,
            emailDirection=EmailDirection,
            periods=Period
        )




def init_admin(app):
    admin = Admin(app, name=Markup('<img src="/static/photos/email.png" height="30">'), template_mode='bootstrap3', index_view=HomePage())

    admin.add_view(EmailModelView(Email, db.session,name="Emails", endpoint='email_view'))
    admin.add_view(StudentModelView(Student, db.session, name="Students", endpoint='student_view'))
    admin.add_view(NoteModelView(Note, db.session, endpoint='note_view'))
    admin.add_view(ThreadModelView(Thread,  db.session, endpoint='thread_view'))
    admin.add_view(TagModelView(Tag,  db.session, name="Tags",endpoint='tag_view'))    
    admin.add_view(Statistics(name="Statistics", endpoint="statistics"))

