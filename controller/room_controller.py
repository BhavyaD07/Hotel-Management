from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from fastapi import Depends,HTTPException
from model.database import get_db
from model.models import Room,Booking
from datetime import datetime,timedelta,timezone
from schemas.room import RoomCreate,RoomUpdate
from utils import to_utc


def get_all(db:Session):
    try:
        return db.query(Room).all()
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500, detail=str(e))

def create( db: Session,room: RoomCreate):
    try:
        if room.room_number <= 0:
            raise HTTPException(status_code=404,detail="Room number must be greater than zero")
        existing_room = db.query(Room).filter(Room.room_number == room.room_number).first()

        if existing_room:
            raise HTTPException(status_code=400,detail="Room number already exists")
        if not room.room_type.strip():
            raise HTTPException(status_code=400,detail="Room type cannot be empty")

        if room.room_type not in ["Single", "Double", "Deluxe", "Non Ac"]:
            raise HTTPException(status_code=400,detail="Invalid room type")

        if room.status not in ["Available", "Occupied", "Maintenance", "Cleaning"]:
            raise HTTPException(status_code=400,detail="Invalid room status")
        if room.room_price <= 0:
            raise HTTPException(status_code=400,detail="Room price must be greater than zero")
        new_room = Room(
            room_number=room.room_number,
            room_type=room.room_type.capitalize(),
            status=room.status.capitalize(),
            room_price=room.room_price)

        db.add(new_room)
        db.commit()
        db.refresh(new_room)

        return new_room
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500,detail="Database error occurred")

def update(db:Session,room_id:int,room:RoomUpdate):
    try:
        db_room = db.query(Room).filter(Room.id==room_id).first()
        if not db_room:
            raise HTTPException(status_code=404,detail="Room not found")
        if room.room_number <= 0:
            raise HTTPException(status_code=404,detail="Room number must be greater than zero")
        if not room.room_type.strip():
            raise HTTPException(status_code=400,detail="Room type cannot be empty")
        
        if room.room_type not in ["Single", "Double", "Deluxe", "Non Ac"]:
            raise HTTPException(status_code=400,detail="Invalid room type")
        
        if room.statusnot in ["Available", "Occupied", "Maintenance", "Cleaning"]:
                raise HTTPException(status_code=400,detail="Invalid room status")
        if room.room_price <= 0:
            raise HTTPException(status_code=400,detail="Room price must be greater than zero")
        db_room.room_number=room.room_number
        db_room.room_type=room.room_type.capitalize()
        db_room.status=room.status.capitalize()
        db_room.room_price=room.room_price
        db.commit()
        db.refresh(db_room)
        return db_room
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


def check_room_availability(db: Session,check_in:datetime,check_out: datetime):
    check_in = to_utc(check_in)
    check_out = to_utc(check_out)

    if check_in >= check_out:
        raise HTTPException(status_code=400,detail="Invalid booking dates")

    rooms = db.query(Room).filter(Room.status!= "Maintenance").all()
    available_rooms = []
    for room in rooms:
        bookings = db.query(Booking).filter(Booking.room_id == room.id,Booking.status != "Cancelled").all()
        is_available = True
        for existing in bookings:

            existing_check_in = to_utc(existing.check_in)
            existing_check_out = to_utc(existing.check_out)
            cleaning_end = existing_check_out + timedelta(hours=1)

            if (check_in < cleaning_end and check_out > existing_check_in ):
                is_available = False
                break

        if is_available:
            available_rooms.append({
                "room_id": room.id,
                "room_number": room.room_number,
                "room_type": room.room_type,
                "price_per_night": room.room_price})

    return { "available_rooms": available_rooms}


def partial_room(db: Session,room_id: int,room: RoomUpdate):
    try:
        if room_id <= 0:
            raise HTTPException(status_code=400,detail="Invalid room ID")
        db_room = db.query(Room).filter(Room.id == room_id).first()

        if not db_room:
            raise HTTPException(status_code=404,detail="Room not found")
        update_data = room.model_dump(exclude_unset=True)
        if not update_data:
            raise HTTPException(status_code=400,detail="Provide field to update")
        if "room_number" in update_data:
            if update_data["room_number"] <= 0:
                raise HTTPException(status_code=400,detail="Room number must be greater than zero")

        existing_room = db.query(Room).filter(Room.room_number == update_data["room_number"],Room.id != room_id).first()
        if existing_room:
            raise HTTPException(status_code=400,detail="Room number already exists")

        if "room_type" in update_data:
            if update_data["room_type"] not in ["Single", "Double", "Deluxe", "Non Ac"]:
                raise HTTPException(status_code=400,detail="Invalid room type")
        if "status" in update_data:
            if update_data["status"] not in ["Available", "Occupied", "Maintenance", "Cleaning"]:
                raise HTTPException(status_code=400,detail="Invalid room status")
        if "room_price" in update_data:
            if update_data["room_price"] <= 0:
                raise HTTPException(status_code=400,detail="Room price must be greater than zero")
        for key, value in update_data.items():
            setattr(db_room, key, value)

        db.commit()
        db.refresh(db_room)

        return db_room

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500,detail="Database error occurred")


def delete_room(db: Session,room_id:int):
    try:
        dele_room= db.query(Room).filter(Room.id==room_id).first()
        db.delete(dele_room)
        db.commit()
        return {"room deleted"}
    except HTTPException as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))