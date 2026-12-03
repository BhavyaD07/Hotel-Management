from pydantic import BaseModel,ConfigDict
from decimal import Decimal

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