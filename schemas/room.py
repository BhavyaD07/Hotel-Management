from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime
from decimal import Decimal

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