from fastapi import APIRouter,Depends
from schemas.booking import BookingResponse,BookingCreate,BookingUpdate,CheckIn,CheckoutRequest
from sqlalchemy.orm import Session
from model.database import get_db
from controller import booking_controller
from auth import get_current_user

router=APIRouter(prefix="/bookings",tags=["Booking"],dependencies=[Depends(get_current_user)])


@router.get("/",response_model=list[BookingResponse])
def get_all(db:Session=Depends(get_db)):
    return booking_controller.get_booking(db)

@router.get("/{booking_id}",response_model = BookingResponse)
def get_by_id(booking_id:int,db:Session=Depends(get_db)):
    return booking_controller.getby_id(db,booking_id)
@router.post("/",response_model=BookingResponse)
def create_bookings(booking:BookingCreate,db:Session=Depends(get_db)):
    return booking_controller.create_booking(db,booking)

@router.put("/{boooking_id}",response_model=BookingResponse)
def update_bookings(booking_id:int,booking:BookingUpdate,db:Session=Depends(get_db)):
    return booking_controller.update_booking(db,booking_id,booking)

@router.patch("/{booking_id}/check-in")
def update_check_in(booking_id:int,booking:CheckIn,db:Session=Depends(get_db)):
    return booking_controller.check_in_booking(db,booking_id,booking)

@router.post("/{booking_id/check_out}")
def check_out_bookings(booking_id: int,data: CheckoutRequest,db: Session=Depends(get_db)):
    return booking_controller.checkout_booking(db,booking_id,data)


@router.patch("/booking_id",response_model=BookingResponse)
def partial_update_bookings(booking_id:int,booking:BookingUpdate,db:Session=Depends(get_db)):
    return booking_controller.partial_booking(db,booking_id,booking)

@router.delete("/booking_id")
def cancel_booking(booking_id:int,db:Session=Depends(get_db)):
    return booking_controller.delete_booking(db,booking_id)
