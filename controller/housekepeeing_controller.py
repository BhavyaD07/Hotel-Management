from sqlalchemy.orm import Session
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from schemas.housekeeping import HouseKeepingCreate,HouseKeepingUpdate
from model.models import HouseKeeping,Room,Booking,Employee
from datetime import timezone,timedelta,datetime


def get_housekeeping(db:Session):
    try:
        print("fetching records")
        housekeeping = db.query(HouseKeeping).all()
        if not housekeeping:
            raise HTTPException(status_code=404,detail=" housekeeping record not found")
        return housekeeping
        print("housekeeping")
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500, detail=str(e))


def create_housekeeping(db: Session,housekeeping: HouseKeepingCreate):
    try:
        if housekeeping.room_id <= 0:
            raise HTTPException(status_code=400,detail="Room ID must be greater than zero")

        room = db.query(Room).filter(Room.id == housekeeping.room_id).first()

        if not room:
            raise HTTPException(status_code=404,detail="Room not found")
        booking = db.query(Booking).filter( Booking.id == housekeeping.booking_id).first()

        if not booking:
            raise HTTPException(status_code=404,detail="Booking not found" )
        if booking.room_id != housekeeping.room_id:
            raise HTTPException(status_code=400,detail="Room does not belong to this booking" )
        employee = db.query(Employee).filter(Employee.id == housekeeping.employee_id).first()

        if not employee:
            raise HTTPException(status_code=404,detail="Employee not found" )
        if housekeeping.service_charge < 0:
            raise HTTPException(status_code=400, detail="Service charge cannot be negative" )

        if booking.status != "Checked Out":
            raise HTTPException(status_code=400,detail="Housekeeping can only be created after checkout")

        if housekeeping.status not in ["Pending", "In Progress"]:
            raise HTTPException(status_code=400,detail="Invalid housekeeping status")
        if room.status != "Cleaning":
            raise HTTPException(status_code=400,detail="Room is not ready for housekeeping")

        cleaning_started_at = datetime.now(timezone.utc).replace(tzinfo=None)

        new_task = HouseKeeping(
            **housekeeping.model_dump(),
            cleaning_started_at=cleaning_started_at,
            cleaning_completed_at=cleaning_started_at + timedelta(hours=1))

        db.add(new_task)
        db.commit()
        db.refresh(new_task)

        return new_task
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500,detail="Database error occurred")


def update_task(db: Session,housekeeping_id: int,task: HouseKeepingUpdate):
    try:
        if housekeeping_id <= 0:
            raise HTTPException(status_code=400,detail="Invalid housekeeping ID")

        db_task = db.query(HouseKeeping).filter(HouseKeeping.id == housekeeping_id).first()

        if not db_task:
            raise HTTPException(status_code=404,detail="Housekeeping task not found")
        room = db.query(Room).filter(Room.id == task.room_id).first()

        if not room:
            raise HTTPException(status_code=404,detail="Room not found")

        booking = db.query(Booking).filter(Booking.id == task.booking_id).first()

        if not booking:
            raise HTTPException(status_code=404,detail="Booking not found")
        if booking.room_id != task.room_id:
            raise HTTPException(status_code=400,detail="Room does not belong to this booking")
        employee = db.query(Employee).filter(Employee.id == task.employee_id).first()

        if not employee:
            raise HTTPException(status_code=404,detail="Employee not found")

        if booking.status != "Checked Out":
            raise HTTPException(status_code=400,detail="Booking must be checked out")

        if task.status not in ["Pending", "In Progress", "Completed"]:
            raise HTTPException(status_code=400,detail="Invalid housekeeping status")
        if task.service_charge < 0:
            raise HTTPException(status_code=400,detail="Service charge cannot be negative")

        db_task.room_id = task.room_id
        db_task.booking_id = task.booking_id
        db_task.employee_id = task.employee_id
        db_task.status = task.status
        db_task.cleaning_started_at = task.cleaning_started_at
        db_task.cleaning_completed_at = task.cleaning_completed_at + timedelta(hours=1)

        db.commit()
        db.refresh(db_task)
        return db_task

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500,detail="Database error occurred")


def partial_update(db: Session,housekeeping_id:int,task:HouseKeepingUpdate):
    try:
        db_task= db.query(HouseKeeping).filter(HouseKeeping.id==housekeeping_id).first()
        if not db_task:
            raise HTTPException(status_code=500,details=f" {e}")
        update_task= task.model_dump(exclude_unset=True)
        if "room_id" in update_task:
            room = db.query(Room).filter(Room.id==update_task["room_id"]).first()
            if not room :
                raise HTTPException(status_code=404,detail="Room not found")
        if "booking_id" in update_task:
            booking = db.query(Booking).filter(Booking.id==update_task["booking_id"]).first()
            if not booking:
                raise HTTPException(status_code=404,detail="booking not found")
        if "employee_id" in update_task:
            employee = db.query(Employee).filter(Employee.id==update_task["employee_id"]).first()
            if not employee:
                raise HTTPException(status_code=404,detail="employee not found")
        if booking.status == "check out":
            task.status not in ["cleaning","inprocess"]
            raise HTTPException (status_code=404,detail="Invalid status")

        for key,value in update_task.items():
            setattr(db_task,key,value)

        db.commit()
        db.refresh(db_task)
        return db_task
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500, detail=str(e))


def update_task_complete(db: Session,housekeeping_id: int):
    try:
        housekeeping = db.query(HouseKeeping).filter(HouseKeeping.id == housekeeping_id).first()

        if not housekeeping:
            raise HTTPException(status_code=404,detail="Housekeeping task not found")

        room = db.query(Room).filter(Room.id == housekeeping.room_id).first()

        housekeeping.status = "completed"
        if room:
            room.status = "available"
        db.commit()

        return {"Housekeeping task completed successfully"}

    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

def delete_housekeeping(db: Session,housekeeping_id: int):
    try:
        db_task = db.query(HouseKeeping).filter(HouseKeeping.id == housekeeping_id ).first()

        if not db_task:
            raise HTTPException(status_code=404,detail="Housekeeping task not found")
        db.delete(db_task)
        db.commit()

        return {"message": "Housekeeping task deleted"}
    except SQLAlchemyError as e:
            db.rollback()
            raise HTTPException(status_code=500, detail=str(e))
