
import threading
from app import create_app
from app.services.email_service import check_mail

app = create_app()


def start_email_checker():
    def run_checker():
        with app.app_context():
            check_mail()  

    threading.Thread(target=run_checker, daemon=True).start()

start_email_checker()

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)


