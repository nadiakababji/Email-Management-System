from datetime import datetime, timedelta, timezone
from sqlalchemy import func
from app.enums import EmailDirection, Period, ThreadStatus
from app.models import Email, Thread
from .. import db


def get_email_activity(period: Period =  Period.WEEKLY, direction :EmailDirection= EmailDirection.INCOMING) -> int:
    """
    Count emails in a given period and direction.

    Args:
        period: Period to consider (WEEKLY, MONTHLY, YEARLY).
        direction: Email direction to filter (INCOMING/OUTGOING).

    Returns:
        Number of emails.
        
    """
    now = datetime.now(timezone.utc)
    
    if period == Period.WEEKLY:
        start_date = now - timedelta(days=7)
    elif period == Period.MONTHLY:
         start_date = now - timedelta(days=30)
    elif period == Period.YEARLY:
        start_date = now - timedelta(days=365)
    else:
        raise ValueError("Invalid period.")
    
    return (
        db.session.query(func.count(Email.message_id))
        .filter(Email.direction == direction)
        .filter(Email.date >= start_date)
        .scalar()
    )


def get_closed_thread_activity( period: Period = Period.WEEKLY) -> int:
    """
    Count distinct threads marked COMPLETED in a specific period.

    Args:
        period: Period to consider (WEEKLY, MONTHLY, YEARLY).

    Returns:
        Number of completed threads.

    """
    
    now = datetime.now(timezone.utc)
    
    if period == Period.WEEKLY:
        start_date = now - timedelta(days=7)
    elif period == Period.MONTHLY:
        start_date = now - timedelta(days=30)
    elif period == Period.YEARLY:
        start_date = now - timedelta(days=365)
    else:
        raise ValueError("Invalid period.")
    
    count = (
        db.session.query(func.count(Thread.id.distinct()))
        .filter(Thread.status == ThreadStatus.COMPLETED)
        .filter(Thread.updated_at >= start_date)
        .scalar()
    )
    
    return count
    
    
