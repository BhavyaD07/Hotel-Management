from model.database import SessionLocal
from datetime import datetime,timedelta,timezone
from model.models import Booking
from sqlalchemy.exc import SQLAlchemyError


def delete_old_bookings():
    db = SessionLocal()
    try:
        current_time=datetime.now(timezone.utc).replace(tzinfo=None)
        month_ago = current_time-timedelta(days=30)
        old_bookings= db.query(Booking).filter(
            Booking.status == "Checked out",
            Booking.check_out <=  month_ago)
        for booking in old_bookings:
            db.delete(booking)
            db.commit()
    except SQLAlchemyError as e:
        db.rollback()
        print(f"Error deleting old bookings: {e}")
    finally:
        db.close()