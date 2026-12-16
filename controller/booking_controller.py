from sqlalchemy.orm import Session
from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from model.models import Booking,Customer,Room,Employee,Bill,FoodOrder,HouseKeeping
from schemas.booking import BookingCreate,BookingUpdate,CheckoutRequest,CheckIn
from utils import to_utc
from math import ceil
from decimal import Decimal
from datetime import timedelta,timezone,datetime

def get_booking(db:Session):
    try:
        return db.query(Booking).all()
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

def getby_id(db:Session,booking_id):
    try:
        booking=db.query(Booking).filter(Booking.id == booking_id).first()
        if not booking:
            raise HTTPException(status_code=404,detail="booking not found")
        return booking
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500,detail=str(e))
def create_booking(db: Session,booking: BookingCreate):

    try:
        check_in = to_utc(booking.check_in)
        check_out = to_utc(booking.check_out)

        if check_in >= check_out:
            raise HTTPException(status_code=400,detail="Check-out must be after check-in")

        customer = db.query(Customer).filter(Customer.id == booking.customer_id).first()

        if not customer:
            raise HTTPException(status_code=404,detail="Customer not found")

        room = db.query(Room).filter(Room.id == booking.room_id).first()

        if not room:
            raise HTTPException(status_code=404,detail="Room not found")
        if room.status == "Maintenance":
            raise HTTPException(status_code=400,detail="Room is under maintenance" )
        if booking.status not in ["Booked" , "check in"]:
            raise HTTPException(status_code=404, detail= "invalid")

        existing_bookings = db.query(Booking).filter(Booking.room_id == booking.room_id,Booking.status != "Cancelled").all()

        for existing in existing_bookings:

            existing_check_in = to_utc(existing.check_in)
            existing_check_out = to_utc(existing.check_out)

            cleaning_ends = existing_check_out + timedelta(hours=1)

            if (check_in < cleaning_ends and check_out > existing_check_in):
                raise HTTPException(status_code=400,detail="Room is not available for these dates")

        new_booking = Booking(
            customer_id=booking.customer_id,
            room_id=booking.room_id,
            employee_id=booking.employee_id,
            check_in=check_in.replace(tzinfo=None),
            check_out=check_out.replace(tzinfo=None),
            status= booking.status
        )

        db.add(new_booking)
        db.commit()
        db.refresh(new_booking)
        return new_booking

    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500,detail=str(e))

def update_booking(db: Session,booking_id: int,booking: BookingCreate):

    try:
        db_booking = db.query(Booking).filter(Booking.id == booking_id).first()

        if not db_booking:
            raise HTTPException(status_code=404,detail="Booking not found")

        customer = db.query(Customer).filter(Customer.id == booking.customer_id).first()
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")

        room = db.query(Room).filter(Room.id == booking.room_id).first()
        if not room:
            raise HTTPException(status_code=404, detail="Room not found")
        if booking.status not in ["booked","check in"]:
            raise HTTPException(status_code=404, detail= "Invalid")

        check_in = to_utc(booking.check_in)
        check_out = to_utc(booking.check_out)

        if check_in >= check_out:
            raise HTTPException(status_code=400, detail="Invalid dates")

        existing_bookings = db.query(Booking).filter( Booking.room_id == booking.room_id,Booking.status != "Cancelled").all()

        for existing in existing_bookings:

            existing_start = to_utc(existing.check_in)
            existing_end = to_utc(existing.check_out) + timedelta(hours=1)

            if check_in < existing_end and check_out > existing_start:
                raise HTTPException(status_code=400,detail="Room is not available")

        db_booking.customer_id = booking.customer_id
        db_booking.room_id = booking.room_id
        db_booking.check_in = check_in.replace(tzinfo=None)
        db_booking.check_out = check_out.replace(tzinfo=None)

        db.commit()
        db.refresh(db_booking)
        return db_booking

    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e)) 

def check_in_booking(db: Session,booking_id: int,booking: CheckIn):

    try:

        db_booking = db.query(Booking).filter(Booking.id == booking_id).with_for_update().first()

        if not db_booking:
            raise HTTPException(status_code=404,detail="Booking not found")

        check_in = to_utc(booking.check_in)
        booked_check_out = to_utc(db_booking.check_out)

        if check_in >= booked_check_out:
            raise HTTPException(status_code=400,detail="Invalid check-in time")

        other_bookings = db.query(Booking).filter(Booking.room_id == db_booking.room_id,Booking.id != booking_id,Booking.status != "Cancelled").all()

        for other in other_bookings:
            other_start = to_utc(other.check_in)
            other_end = to_utc(other.check_out) + timedelta(hours=1)

            if check_in < other_end and booked_check_out > other_start:
                raise HTTPException(status_code=400,detail="Room is unavailable")

        db_booking.check_in = check_in.replace(tzinfo=None)
        db_booking.status = "Checked In"
        db_booking.room.status = "Occupied"

        db.commit()
        db.refresh(db_booking)

        return db_booking

    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# 
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from math import ceil

from sqlalchemy import func
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException


def checkout_booking(
    db: Session,
    booking_id: int,
    data: CheckoutRequest
):
    try:
        booking = (
            db.query(Booking)
            .filter(Booking.id == booking_id)
            .with_for_update()
            .first()
        )

        if not booking:
            raise HTTPException(
                status_code=404,
                detail="Booking not found"
            )

        if booking.status != "Checked In":
            raise HTTPException(
                status_code=400,
                detail="Booking is not checked in"
            )

        employee = db.query(Employee).filter(
            Employee.id == data.employee_id
        ).first()

        if not employee:
            raise HTTPException(
                status_code=404,
                detail="Employee not found"
            )

  
        existing_bill = db.query(Bill).filter(
            Bill.booking_id == booking.id
        ).first()

        if existing_bill:
            raise HTTPException(
                status_code=400,
                detail="Bill already generated"
            )

        check_in = to_utc(booking.check_in)
        check_out = to_utc(data.check_out)

        if check_out <= check_in:
            raise HTTPException(
                status_code=400,
                detail="Invalid checkout time"
            )
        duration = check_out - check_in

        days = max(
            1,
            ceil(duration.total_seconds() / 86400)
        )

        room_charge = Decimal(str(
            booking.room.room_price
        )) * days

        # Calculate food charges
        food_charge = db.query(
            func.sum(FoodOrder.total_amount)
        ).filter(
            FoodOrder.booking_id == booking_id
        ).scalar() or Decimal("0.00")

        chef_charge = db.query(
            func.sum(FoodOrder.chef_charge)
        ).filter(
            FoodOrder.booking_id == booking_id
        ).scalar() or Decimal("0.00")

        service_charge = Decimal(
            str(data.service_charge or 0)
        )

        food_charge = Decimal(str(food_charge))
        chef_charge = Decimal(str(chef_charge))

        amount_paid = Decimal("0.00")

        total_amount = (
            room_charge +
            food_charge +
            chef_charge +
            service_charge
        )

        booking.check_out = check_out.replace(tzinfo=None)
        booking.status = "Checked Out"
        booking.employee_id = employee.id
        cleaning_started = datetime.now(timezone.utc)
        cleaning_completed = (
            cleaning_started + timedelta(hours=1)
        )

        housekeeping = HouseKeeping(
            room_id=booking.room_id,
            booking_id=booking.id,
            employee_id=employee.id,
            service_charge=service_charge,
            status="In Progress",
            cleaning_started_at=cleaning_started.replace(
                tzinfo=None
            ),
            cleaning_completed_at=cleaning_completed.replace(
                tzinfo=None
            )
        )

        booking.room.status = "Cleaning"

        # Generate bill
        bill = Bill(
            booking_id=booking.id,
            room_charge=room_charge,
            food_charge=food_charge,
            chef_charge=chef_charge,
            service_charge=service_charge,
            amount_paid=amount_paid,
            total_amount=total_amount
        )

        # Save everything in one transaction
        db.add(bill)
        db.add(housekeeping)

        db.commit()

        db.refresh(bill)
        db.refresh(housekeeping)

        return {
            "status": "success",
            "booking_id": booking.id,
            "number_of_days": days,
            "room_price": str(booking.room.room_price),
            "room_charge": str(room_charge),
            "employee": employee.employee_name,
            "bill_id": bill.id,
            "housekeeping_id": housekeeping.id,
            "food_charge": str(food_charge),
            "chef_charge": str(chef_charge),
            "service_charge": str(service_charge),
            "total_amount": str(total_amount),
            "amount_paid": str(amount_paid),
            "pending_amount": str(total_amount - amount_paid),
            "room_status": "Cleaning",
            "message": "Checkout completed and bill generated successfully"
        }

    except HTTPException:
        db.rollback()
        raise

    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    except Exception:
        db.rollback()
        raise


def partial_booking(db: Session,booking_id: int,booking: BookingUpdate):

    try:

        db_booking = db.query(Booking).filter(Booking.id == booking_id).first()

        if not db_booking:
            raise HTTPException(status_code=404, detail="Booking not found")
        if booking.status != ["booked","check in"]:
            raise HTTPException(status_code=404, detail= "Invalid")
        
     
        update_data = booking.model_dump(exclude_unset=True)

        if "customer_id" in update_data:
            customer = db.query(Customer).filter(Customer.id == update_data["customer_id"] ).first()

            if not customer:
                raise HTTPException(status_code=404, detail="Customer not found")

        if "room_id" in update_data:
            room = db.query(Room).filter(Room.id == update_data["room_id"]).first()

            if not room:
                raise HTTPException(status_code=404, detail="Room not found")

            if room.status == "Maintenance":
                raise HTTPException(status_code=400, detail="Room under maintenance")
        if "check_in" in update_data:
            update_data["check_in"] = to_utc(update_data["check_in"]).replace(tzinfo=None)

        if "check_out" in update_data:
            update_data["check_out"] = to_utc(update_data["check_out"]).replace(tzinfo=None)

        new_room_id = update_data.get("room_id", db_booking.room_id)
        new_check_in = update_data.get("check_in", db_booking.check_in)
        new_check_out = update_data.get("check_out", db_booking.check_out)

        if new_check_in >= new_check_out:
            raise HTTPException(status_code=400,detail="Check-in must be earlier than check-out")

        existing_bookings = db.query(Booking).filter(Booking.room_id == new_room_id,Booking.id != booking_id,Booking.status != "Cancelled").all()

        for existing in existing_bookings:
            if (to_utc(new_check_in) < to_utc(existing.check_out) + timedelta(hours=1) and to_utc(new_check_out) > to_utc(existing.check_in)):
                raise HTTPException(status_code=400, detail="Room is not available")

        for key, value in update_data.items():
            setattr(db_booking, key, value)

        db.commit()
        db.refresh(db_booking)
        return db_booking
    except SQLAlchemyError as e:       
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


def delete_booking(db: Session, booking_id: int):
    try:
        booking = db.query(Booking).filter(
            Booking.id == booking_id
        ).first()

        if not booking:
            raise HTTPException(
                status_code=404,
                detail="Booking not found"
            )

        if booking.status == "Cancelled":
            raise HTTPException(
                status_code=400,
                detail="Booking is already cancelled"
            )

        if booking.status == "Checked Out":
            raise HTTPException(
                status_code=400,
                detail="Completed booking cannot be cancelled"
            )

        booking.status = "Cancelled"

        db.commit()
        db.refresh(booking)

        return {
            "message": "Booking cancelled successfully",
            "booking_id": booking.id,
            "status": booking.status
        }

    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    