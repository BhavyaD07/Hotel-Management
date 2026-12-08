from pydantic import BaseModel,ConfigDict
from typing import Optional
from decimal import Decimal
from datetime import datetime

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
    room_id: Optional[int] = None
    booking_id: Optional[int] = None
    employee_id: Optional[int] = None
    service_charge: Optional[Decimal]
    status: Optional[str]
    cleaning_started_at:Optional[datetime]
    cleaning_completed_at:Optional[datetime]