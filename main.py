
from logging import exception
from apscheduler.schedulers.background import BackgroundScheduler
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends,HTTPException
from database import engine, SessionLocal
from models import Base, Customer,Room,Booking,Employee,HouseKeeping,FoodMenu,FoodOrder,FoodOrderItem,Bill
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func
from typing import Optional
from decimal import Decimal
from math import ceil 
from datetime import datetime,timezone,timedelta


def to_utc(dt: datetime):
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)

    return dt.astimezone(timezone.utc)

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

@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.start()
    yield
    scheduler.shutdown()

app = FastAPI(lifespan=lifespan)

scheduler = BackgroundScheduler()
scheduler.add_job(delete_old_bookings,"interval",hours=1,id="delete_old_bookings")

class CustomerCreate(BaseModel):
    customer_name: str
    phone: str 
    address:str

class CustomerUpdate(BaseModel):
    customer_name: Optional[str] = None
    phone: Optional[str] = None
    address:Optional[str] = None


class CustomerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_name: str
    phone: str
    address: str

class RoomCreate(BaseModel):
    room_number :int
    room_type:str
    status:str
    room_price:Decimal

class RoomUpdate(BaseModel):
    room_number:Optional[int] = None
    room_type:Optional[str] = None
    status:Optional[str] = None
    room_price:Optional[Decimal]= None

class RoomAvailabilityRequest(BaseModel):
    check_in: datetime
    check_out: datetime

class RoomResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:int
    room_number:int
    room_type:Optional[str] = None
    room_price:Optional[Decimal]=None
    status:Optional[str] = None
    room_price:Optional[Decimal]= None

class BookingCreate(BaseModel):
    customer_id: int
    room_id: int
    employee_id :int
    check_in: datetime
    check_out: datetime
    status: str

class CheckIn(BaseModel):
    check_in : datetime

class CheckoutRequest(BaseModel):
    check_out: datetime
    employee_id: int
    service_charge: Decimal

class BookingUpdate(BaseModel):
    customer_id: Optional[int] = None
    room_id: Optional[int] = None
    employee_id:Optional[int]= None
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None
    status: Optional[str] = None


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int
    room_id: int
    employee_id : int
    check_in: datetime
    check_out: datetime
    status: str

class EmployeeCreate(BaseModel):
    employee_name: str


class EmployeeUpdate(BaseModel):
    employee_name: Optional[str] = None


class EmployeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_name: str

class HouseKeepingCreate(BaseModel):
    room_id: int
    booking_id: int
    employee_id: int
    service_charge: Decimal
    status: str


class HouseKeepingUpdate(BaseModel):
    room_id: Optional[int] = None
    booking_id: Optional[int] = None
    employee_id: Optional[int] = None
    service_charge: Optional[Decimal] = None
    status: Optional[str] = None
    cleaning_started_at:Optional[datetime] = None
    cleaning_completed_at:Optional[datetime] = None



class HouseKeepingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_id: int
    booking_id: Optional[int]
    employee_id: Optional[int]
    service_charge: Optional[Decimal]
    status: Optional[str]
    cleaning_started_at:Optional[datetime]
    cleaning_ended_at:Optional[datetime]

class FoodMenuCreate(BaseModel):

    food_name : str
    food_category :str
    food_price : Decimal
    is_available :bool

class FoodMenuUpdate(BaseModel):

    food_name : Optional[str] = None
    food_category :Optional[str] = None
    food_price : Optional[Decimal] = None
    is_available :Optional[bool] = None

class FoodMenuResponse(BaseModel):
    model_config=ConfigDict(from_attributes=True)

    id: int
    food_name : Optional[str] = None
    food_category :Optional[str] = None
    food_price : Optional[Decimal] = None
    is_available :Optional[bool] = None

class FoodOrderItemCreate(BaseModel):
    menu_id: int
    quantity: int


class FoodOrderItemUpdate(BaseModel):
    menu_id: Optional[int] = None
    unit_price:Optional[Decimal] =None
    quantity: Optional[int] = None


class FoodOrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: int
    menu_id: int
    unit_price: Decimal
    quantity: int


class FoodOrderCreate(BaseModel):
    booking_id: int
    meal_type: str
    order_time: datetime
    chef_charge: Decimal
    items: list[FoodOrderItemCreate]

class FoodOrderUpdate(BaseModel):
    booking_id: Optional[int] = None
    meal_type: Optional[str] = None
    order_time: Optional[datetime] = None
    chef_charge: Decimal
    items: list[FoodOrderItemCreate]


class FoodOrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    booking_id: int
    meal_type: Optional[str] = None
    order_time: datetime
    chef_charge: Decimal
    total_amount: Decimal
    items: list[FoodOrderItemCreate]

class BillCreate(BaseModel):
    booking_id : int
    room_charge: Decimal
    food_charge : Decimal
    service_charge : Decimal
    chef_charge : Decimal
    total_amount : Decimal
    amount_paid : Decimal

class BillResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id : int
    booking_id : int
    room_charge: Decimal
    food_charge : Decimal
    service_charge : Decimal
    chef_charge : Decimal
    total_amount : Decimal
    amount_paid : Decimal


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def home():
    return {"Welcome to Customer API"}


@app.get("/customers", response_model=list[CustomerResponse])
def get_customers(db: Session = Depends(get_db)):
    try:
        return db.query(Customer).all()
    except SQLAlchemyError as e:
            db.rollback()
            raise HTTPException(status_code=500, detail=str(e))

@app.get("/customers/{customer_id}",response_model=CustomerResponse)
def get_customer(customer_id:int,db:Session=Depends(get_db)):
    try:
        customer=db.query(Customer).filter(Customer.id==customer_id).first()
        if not customer:
            raise HTTPException(status_code=404,detail="customer not found")
        return customer
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500,detail=str(e))

@app.post("/customers", response_model=CustomerResponse)
def create_customer(customer: CustomerCreate,db: Session = Depends(get_db)):
    try:
        new_customer = Customer(
        customer_name=customer.customer_name,
        phone=customer.phone,
        address=customer.address)
        db.add(new_customer)
        db.commit()
        db.refresh(new_customer)
        return new_customer
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/customers/{customer_id}",response_model=CustomerResponse)
def update_customer(customer_id:int,customer:CustomerCreate,db:Session=Depends(get_db)):
    try:
        db_customer= db.query(Customer).filter(Customer.id== customer_id).first()
        if not db_customer:
            raise HTTPException(status_code=404,detail="customer not found")
        db_customer.customer_name=customer.customer_name
        db_customer.phone=customer.phone
        db_customer.address=customer.address
        db.commit()
        db.refresh(db_customer)

        return db_customer
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    

@app.delete("/customers/{customer_id}")
def delete_customer(customer_id:int,db:Session=Depends(get_db)):
    try:
        del_customer = db.query(Customer).filter(Customer.id==customer_id).first()
        db.delete(del_customer)
        db.commit()
        return {"customer deleted"}
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/rooms",response_model=list[RoomResponse])
def get_room(db:Session=Depends(get_db)):
    try:
        return db.query(Room).all()
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/rooms", response_model=RoomResponse)
def create_room(room: RoomCreate, db: Session = Depends(get_db)):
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
            room_type=room.room_type,
            status=room.status,
            room_price=room.room_price)

        db.add(new_room)
        db.commit()
        db.refresh(new_room)

        return new_room
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500,detail="Database error occurred")
@app.put("/rooms/{room_id}",response_model=RoomResponse)
def update_room(room_id:int,room:RoomCreate,db:Session=Depends(get_db)):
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
        
        if room.status not in ["Available", "Occupied", "Maintenance", "Cleaning"]:
                raise HTTPException(status_code=400,detail="Invalid room status")
        if room.room_price <= 0:
            raise HTTPException(status_code=400,detail="Room price must be greater than zero")
        db_room.room_number=room.room_number
        db_room.room_type=room.room_type
        db_room.status=room.status
        db_room.room_price=room.room_price
        db.commit()
        db.refresh(db_room)
        return db_room
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/rooms/availability")
def check_room_availability(check_in: datetime,check_out: datetime,db: Session = Depends(get_db)):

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


@app.patch("/rooms/{room_id}", response_model=RoomResponse)
def partial_room(room_id: int,room: RoomUpdate,db: Session = Depends(get_db)):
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


@app.delete("/rooms/{room_id}")
def delete_room(room_id:int,db:Session=Depends(get_db)):
    try:
        dele_room= db.query(Room).filter(Room.id==room_id).first()
        db.delete(dele_room)
        db.commit()
        return {"room deleted"}
    except HTTPException as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/bookings",response_model=list[BookingResponse])
def get_booking(db:Session=Depends(get_db)):
    try:
        return db.query(Booking).all()
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/bookings", response_model=BookingResponse)
def create_booking(booking: BookingCreate,db: Session = Depends(get_db)):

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

@app.put("/bookings/{booking_id}", response_model=BookingResponse)
def update_booking(booking_id: int,booking: BookingCreate,db: Session = Depends(get_db)):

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

        existing_bookings = db.query(Booking).filter( Booking.room_id == booking.room_id,Booking.id==booking_id,Booking.status != "Cancelled").all()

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

@app.patch("/bookings/{booking_id}/check-in")
def check_in_booking(booking_id: int,booking: CheckIn,db: Session = Depends(get_db)):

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

@app.post("/bookings/{booking_id}/checkout")
def checkout_booking(booking_id: int,data: CheckoutRequest,db: Session = Depends(get_db)):
    try:
        booking = ( db.query(Booking).filter(Booking.id == booking_id).with_for_update().first())

        if not booking:
            raise HTTPException(status_code=404,detail="Booking not found")

        if booking.status != "Checked In":
            raise HTTPException(status_code=400,detail="Booking is not checked in")

        employee = db.query(Employee).filter(Employee.id == data.employee_id).first()
        existing_bill = db.query(Bill).filter(Bill.booking_id==booking.booking_id).first()
        if existing_bill:
            raise HTTPException(status_code=404,detail="Bill already Generated")

        if not employee:
            raise HTTPException(status_code=404,detail="Employee not found" )

        check_in = to_utc(booking.check_in)
        check_out = to_utc(data.check_out)

        if check_out <= check_in:
            raise HTTPException(status_code=400,detail="Invalid checkout time")

        duration = check_out - check_in 

        days = max(1,ceil(duration.total_seconds() / 86400))

        room_charge = booking.room.room_price * days

        booking.check_out = check_out.replace(tzinfo=None)
        booking.status = "Checked Out"
        booking.employee_id = employee.id

        cleaning_started = datetime.now(timezone.utc)

        housekeeping = HouseKeeping(
            room_id=booking.room_id,
            booking_id=booking.id,
            employee_id=employee.id,
            service_charge=data.service_charge,
            status="In Progress",
            cleaning_started_at=cleaning_started.replace(tzinfo=None),
            cleaning_completed_at= cleaning_started+timedelta(hours=1))

        booking.room.status = "Cleaning"

        food_charge = db.query(func.sum(FoodOrder.total_amount)).filter(FoodOrder.booking_id == booking_id).scalar() or Decimal("0.00")
        room_charge = Decimal(str(room_charge or 0))
        service_charge = Decimal(str(data.service_charge or 0))
        chef_charge = db.query(func.sum(FoodOrder.chef_charge)).filter(FoodOrder.booking_id == booking_id).scalar() or Decimal("0.00")
        if chef_charge is None:
            chef_charge = Decimal("0.00")
        amount_paid = Decimal("0.00")
        total_amount= (room_charge + food_charge + service_charge + chef_charge)
        bill = Bill(
            booking_id= booking.id,
            food_charge = food_charge,
            room_charge=room_charge,
            chef_charge=chef_charge,
            service_charge = service_charge,
            amount_paid= amount_paid,
            total_amount = total_amount)
        db.add(bill)

        db.add(housekeeping)
        db.commit()
        db.refresh(housekeeping)

        return {
            "booking_id": booking.id,
            "number_of_days": days,
            "room_price": booking.room.room_price,
            "room_charge": room_charge,
            "employee": employee.employee_name,
            "service_charge": data.service_charge,
            "room_status": "Cleaning",
            "cleaning_started_at": cleaning_started,
            "cleaning_end": cleaning_started+timedelta(hours=1),
            "message": "Housekeeping task created"
        }
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500,detail=str(e))
@app.patch("/bookings/{booking_id}", response_model=BookingResponse)
def partial_booking(booking_id: int,booking: BookingUpdate,db: Session = Depends(get_db)):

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
    

@app.delete("/bookings/{booking_id}/cancel")
def delete_booking(booking_id: int,db: Session = Depends(get_db)):
    try:
        dele_booking = db.query(Booking).filter( Booking.id == booking_id).first()

        if not dele_booking:
            raise HTTPException(status_code=404,detail="Booking not found")

        if dele_booking.status == "Cancelled":
            raise HTTPException(status_code=400,detail="Booking is already cancelled")

        dele_booking.status = "Cancelled"

        db.commit()
        db.refresh(dele_booking)

        return {"Booking cancelled successfully",}

    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500,detail=str(e))

    
@app.get("/employees", response_model=list[EmployeeResponse])
def get_employees(db: Session = Depends(get_db)):
    try:
        return db.query(Employee).all()
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/employees", response_model=EmployeeResponse)
def create_employee(employee: EmployeeCreate, db: Session = Depends(get_db)):
    try:
        new_employee = Employee(employee_name=employee.employee_name)

        db.add(new_employee)
        db.commit()
        db.refresh(new_employee)
        return new_employee

    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
@app.put("/employees/{employee_id}", response_model=EmployeeResponse)
def update_employee(employee_id: int,employee: EmployeeCreate,db: Session = Depends(get_db)):
    try:
        db_employee = db.query(Employee).filter(Employee.id == employee_id).first()

        if not db_employee:
            raise HTTPException(status_code=404, detail="Employee not found")
        db_employee.employee_name = employee.employee_name
        db.commit()
        db.refresh(db_employee)

        return db_employee
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.patch("/employees/{employee_id}", response_model=EmployeeResponse)
def partial_update_employee(employee_id: int,employee: EmployeeUpdate,db: Session = Depends(get_db)):
    try:
        db_employee = db.query(Employee).filter(Employee.id == employee_id).first()

        if not db_employee:
            raise HTTPException(status_code=404, detail="Employee not found")

        update_data = employee.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_employee, key, value)
        db.commit()
        db.refresh(db_employee)
        return db_employee
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
@app.delete("/employees/{employee_id}")

def delete_employee(employee_id: int,db: Session = Depends(get_db)):
    db_employee = db.query(Employee).filter(Employee.id == employee_id).first()

    if not db_employee:
        raise HTTPException(status_code=404,detail="Employee not found")

    db.delete(db_employee)
    db.commit()

    return {"message": "Employee deleted successfully"}

@app.get("/housekeepings",response_model=list[HouseKeepingResponse])
def get_housekeeping(db:Session=Depends(get_db)):
    try:
        housekeeping = db.query(HouseKeeping).all()
        if not housekeeping:
            raise HTTPException(status_code=404,detail=" housekeeping record not found")
        return housekeeping
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500, detail=str(e))
@app.post("/housekeepings", response_model=HouseKeepingResponse)
def create_housekeeping(housekeeping: HouseKeepingCreate,db: Session = Depends(get_db)):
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



@app.put("/housekeeping/{housekeeping_id}",response_model=HouseKeepingResponse)
def update_task(housekeeping_id: int,task: HouseKeepingUpdate,db: Session = Depends(get_db)):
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
        db_task.cleaning_completed_at = task.cleaning_completed_at

        db.commit()
        db.refresh(db_task)
        return db_task

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500,detail="Database error occurred")



@app.patch("/housekeeping/{housekeeping_id}",response_model=HouseKeepingResponse)
def partial_update(housekeeping_id:int,task:HouseKeepingUpdate,db:Session=Depends(get_db)):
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

@app.put("/housekeeping/{housekeeping_id}/complete")
def update_task(housekeeping_id: int,db: Session = Depends(get_db)):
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

@app.delete("/housekeeping/{housekeeping_id}")
def delete_housekeeping(housekeeping_id: int,db: Session = Depends(get_db)):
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

@app.get("/foodmenu", response_model=list[FoodMenuResponse])
def get_food_menu(db: Session = Depends(get_db)):
    try:
        foods = db.query(FoodMenu).all()
        if not foods:
            raise HTTPException(status_code=404,detail="No food items found")

        for food in foods:
            if not food.food_name or not food.food_name.strip():
                raise HTTPException(status_code=400,detail="Invalid food name found")

            if food.food_category not in ["morning", "afternoon", "evening", "night"]:
                raise HTTPException(status_code=400,detail="Invalid category for food ID")

            if food.food_price is None or food.food_price <= 0:
                raise HTTPException(status_code=400,detail="Invalid price for food ID")

        return foods
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500,detail="Database error occurred")
@app.get("/foodmenu/{food_id}", response_model=FoodMenuResponse)
def get_food(food_id: int, db: Session = Depends(get_db)):
    try:
        if food_id <= 0:
            raise HTTPException(status_code=400,detail="Food ID must be greater than zero")

        food = db.query(FoodMenu).filter(FoodMenu.id == food_id).first()

        if not food:
            raise HTTPException(status_code=404,detail="Food not found")

        if not food.food_name or not food.food_name.strip():
            raise HTTPException(status_code=400,detail="Invalid food name in database")

        if food.food_category not in ["morning", "afternoon", "evening", "night"]:
            raise HTTPException(status_code=400,detail="Invalid food category in database")

        if food.food_price is None or food.food_price <= 0:
            raise HTTPException(status_code=400,detail="Invalid food price in database")

        return food

    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error occurred")
@app.post("/foodmenu", response_model=FoodMenuResponse)
def create_food(food: FoodMenuCreate, db: Session = Depends(get_db)):
    try:
        if not food.food_name.strip():
            raise HTTPException(status_code=400,detail="Food name cannot be empty")

        if food.food_category not in ["morning", "afternoon", "evening", "night"]:
            raise HTTPException(status_code=400,detail="Invalid food category")

        if food.food_price <= 0:
            raise HTTPException(status_code=400,detail="Food price should be greater zero")

        existing_food = db.query(FoodMenu).filter(func.lower(FoodMenu.food_name) == food.food_name.strip().lower()).first()

        if existing_food:
            raise HTTPException(status_code=400,detail="Food already exists")
        new_food = FoodMenu(
            food_name=food.food_name.strip(),
            food_category=food.food_category.strip(),
            food_price=food.food_price,
            is_available=food.is_available)

        db.add(new_food)
        db.commit()
        db.refresh(new_food)

        return new_food

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500,detail="Database error occurred")

@app.put("/foodmenu/{food_id}", response_model=FoodMenuResponse)
def update_food(food_id: int, food: FoodMenuUpdate, db: Session = Depends(get_db)):
    try:
        db_food = db.query(FoodMenu).filter(FoodMenu.id == food_id).first()

        if not db_food:
            raise HTTPException(status_code=404,detail="Food not found")

        update_data = food.model_dump(exclude_unset=True)

        if not update_data:
            raise HTTPException(status_code=400,detail="Provide field to update")

        if "food_name" in update_data:
            if not update_data["food_name"].strip():
                raise HTTPException(status_code=400,detail="Food name cannot be empty")

        if "food_category" in update_data:
            if update_data["food_category"] not in ["morning", "afternoon", "evening", "night"]:
                raise HTTPException(status_code=400,detail="Invalid food category")

        if "food_price" in update_data:
            if update_data["food_price"] <= 0:
                raise HTTPException(status_code=400,detail="Food price must be greater than zero")

        for key, value in update_data.items():
            setattr(db_food, key, value)

        db.commit()
        db.refresh(db_food)

        return db_food

    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database error")
@app.delete("/foodmenu/{food_id}")
def delete_food(food_id: int, db: Session = Depends(get_db)):
    food = db.query(FoodMenu).filter(FoodMenu.id == food_id).first()

    if not food:
        raise HTTPException(status_code=404, detail="Food not found")

    db.delete(food)
    db.commit()

    return {"message": "Food deleted successfully"}

@app.get("/foodorders",response_model=list[FoodOrderResponse])
def get_foodorders(db:Session=Depends(get_db)):
    try:
        return db.query(FoodOrder).all()
    except SQLAlchemyError as e :
        raise HTTPException(status_code=500,detail=str(e))


@app.post("/foodorders", response_model=FoodOrderResponse)
def create_food_order(order: FoodOrderCreate,db: Session = Depends(get_db)):
    try:
        if order.booking_id <= 0:
            raise HTTPException(status_code=400,detail="Invalid booking ID")

        booking = db.query(Booking).filter(Booking.id == order.booking_id).first()

        if not booking:
            raise HTTPException(status_code=404,detail="Booking not found")
        if booking.status != "Checked In":
            raise HTTPException( status_code=400,detail="Booking is not active")

        if order.chef_charge < 0:
            raise HTTPException(status_code=400,detail="Chef charge cannot be negative")
        if order.meal_type not in ["morning", "afternoon", "evening", "night"]:
            raise HTTPException(status_code=400,detail="Invalid meal type")
        if not order.items:
            raise HTTPException(status_code=400,detail="Order must contain at least one food item")

        new_order = FoodOrder(
            booking_id=order.booking_id,
            meal_type=order.meal_type,
            order_time=to_utc(order.order_time).replace(tzinfo=None),
            chef_charge=order.chef_charge,
            total_amount=Decimal("0.00"))

        db.add(new_order)
        db.flush()

        food_total = Decimal("0.00")

        for item in order.items:

            if item.menu_id <= 0:
                raise HTTPException(status_code=400,detail="Invalid food menu ID")
            if item.quantity <= 0:
                raise HTTPException(status_code=400,detail="Quantity must be greater than zero")

            menu = db.query(FoodMenu).filter(FoodMenu.id == item.menu_id).first()

            if not menu:
                raise HTTPException(status_code=404,detail="Food menu not found")
            if not menu.is_available:
                raise HTTPException(status_code=400,detail="is not available")
            item_total = menu.food_price * item.quantity
            food_total += item_total

            new_item = FoodOrderItem(
                order_id=new_order.id,
                menu_id=menu.id,
                unit_price=menu.food_price,
                quantity=item.quantity)

            db.add(new_item)
        new_order.total_amount = food_total + order.chef_charge

        db.commit()
        db.refresh(new_order)

        return new_order
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500,detail="Database error occurred")


@app.put("/foodorders/{order_id}", response_model=FoodOrderResponse)
def update_order(order_id: int,order: FoodOrderUpdate,db: Session = Depends(get_db)):
    try:

        db_order = db.query(FoodOrder).filter(FoodOrder.id == order_id).first()

        if not db_order:
            raise HTTPException(status_code=404,detail="Food order not found")

        booking = db.query(Booking).filter( Booking.id == order.booking_id ).first()

        if not booking:
            raise HTTPException(status_code=404,detail="Booking not found")

        if booking.status != "Checked In":
            raise HTTPException(status_code=400,detail="Booking is not active")

        if order.chef_charge < 0:
            raise HTTPException(status_code=400,detail="Invalid chef charge")

        if not order.items:
            raise HTTPException(status_code=400,detail="Order must contain items")

        if order.meal_type not in ["morning","afternoon","evening","night"]:
            raise HTTPException(400, detail="Invalid meal_type")

        food_total = Decimal("0.00")
    
        for item in order.items:
            if item.menu_id <= 0:
                raise HTTPException(status_code=400,detail="Invalid food menu ID")

            if item.quantity <= 0:
                raise HTTPException(status_code=400,detail="Invalid quantity")

            menu = db.query(FoodMenu).filter(FoodMenu.id == item.menu_id).first()
            print("menu", menu)
            if not menu:
                raise HTTPException(status_code=404,detail=f"Food item not found")

            if not menu.is_available:
                raise HTTPException(status_code=400,detail=f"unavailable")
            quantitys=item.quantity
            food_total += menu.food_price * quantitys           

            new_item = FoodOrderItem(
                order_id=order_id,
                menu_id=menu.id,
                unit_price=menu.food_price,
                quantity=quantitys)

            db.add(new_item)
        db_order.meal_type = order.meal_type
        db_order.order_time = to_utc( order.order_time).replace(tzinfo=None)
        db_order.chef_charge = order.chef_charge
        db_order.total_amount = food_total + order.chef_charge
        print("db order", db_order)

        db.commit()
        db.refresh(db_order)
        return db_order

    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/foodordersitems/items/{item_id}")
def delete_food_order_item(item_id: int,db: Session = Depends(get_db)):
    try:
        food_item = db.query(FoodOrderItem).filter(FoodOrderItem.id == item_id).first()
        if not food_item:
            raise HTTPException(status_code=404,detail="Food item not found")

        order = db.query(FoodOrder).filter(FoodOrder.id == food_item.order_id).first()
        if not order:
            raise HTTPException(status_code=404,detail="Food order not found")

        db.delete(food_item)
        db.flush()

        food_total = db.query(func.sum(FoodOrderItem.unit_price * FoodOrderItem.quantity)).filter(FoodOrderItem.order_id == order.id).scalar()

        if food_total is None:
            food_total = Decimal("0.00")
        order.total_amount = food_total + order.chef_charge

        db.commit()
        db.refresh(order)
        return "Food item deleted"
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500,detail=str(e))

@app.get("/foodorderitems", response_model=list[FoodOrderItemResponse])
def get_fooditems(db: Session = Depends(get_db)):
    try:
        food_items = db.query(FoodOrderItem).all()

        if not food_items:
            raise HTTPException(status_code=404,detail="No food order items found")

        return food_items
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500,detail="Database error occurred")

@app.get("/bills",response_model=list[BillResponse])
def get_bill(db:Session =Depends(get_db)):
    try:
        return db.query(Bill).all()
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500,detail=str(e))
@app.get("/bills/{bill_id}",response_model=BillResponse)
def get_bill(bill_id:int,db:Session=Depends(get_db)):
    try:
        db_bill = db.query(Bill).filter(Bill.id==bill_id).first()
        if not db_bill:
            raise HTTPException (status_code=404,detail=" bill not found")
        return db_bill
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500,detail=str(e))

        

    