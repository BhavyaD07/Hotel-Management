from pydantic import BaseModel,ConfigDict
from typing import Optional
from decimal import Decimal
from datetime import datetime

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
    customer_id: Optional[int] = None
    room_id: Optional[int] = None
    employee_id : Optional[int] = None
    check_in: datetime
    check_out: datetime
    status: str
