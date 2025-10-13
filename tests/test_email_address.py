from app.services.email_service import is_student_email


def test_valid_student_email_lowercase():
    assert is_student_email("mario.rossi@studenti.unimi.it") is True


def test_valid_student_email_uppercase():
    assert is_student_email("MARIO.ROSSI@STUDENTI.UNIMI.IT") is True


def test_valid_student_email_with_spaces():
    assert is_student_email("  anna.bianchi@studenti.unimi.it  ") is True


def test_non_student_email_university_domain():
    assert is_student_email("prof.silvia@unimi.it") is False


def test_non_student_email_external_domain():
    assert is_student_email("someone@gmail.com") is False