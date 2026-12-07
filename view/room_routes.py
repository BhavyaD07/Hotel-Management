from fastapi import APIRouter,Depends
from schemas.room import RoomResponse,RoomCreate,RoomUpdate
from sqlalchemy.orm import Session
from model.database import get_db
from controller import room_controller
from datetime import datetime
from model.models import User
from auth import admin_user

router = APIRouter(prefix="/rooms",tags=["Room"])


@router.get("/admin",response_model=list[RoomResponse])
def get_rooms(db:Session=Depends(get_db),current_user: User = Depends(admin_user)):
    return room_controller.get_all(db)

@router.post("/admin", response_model=RoomResponse)
def admin_create_room(room: RoomCreate,db: Session = Depends(get_db),current_user: User = Depends(admin_user)):
    return room_controller.create(db, room)

@router.put("/{room_id}",response_model=RoomResponse)
def update_room(room_id:int,room:RoomUpdate,db:Session=Depends(get_db)):
    return room_controller.update(db,room_id,room)

@router.patch("/{room_id}",response_model=RoomResponse)
def partial_update(room_id:int,room:RoomUpdate,db:Session=Depends(get_db)):
    return room_controller.partial_room(db,room_id,room)

@router.delete("/{room_id}")
def delete_room(room_id:int,db:Session=Depends(get_db)):
    return room_controller.delete_room(db,room_id)

@router.post("/availability")
def room_availability(check_in:datetime,check_out:datetime,db:Session=Depends(get_db)):
    return room_controller.check_room_availability(db,check_in,check_out)

