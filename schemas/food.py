from pydantic import BaseModel,ConfigDict
from typing import Optional
from decimal import Decimal
from datetime import datetime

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
    quantity: Optional[int] = None


class FoodOrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: Optional[int] = None
    menu_id: Optional[int] = None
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
    chef_charge: Optional[Decimal] = None
    items: Optional[list[FoodOrderItemCreate]] = None


class FoodOrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    booking_id: Optional[int] = None
    meal_type: Optional[str] = None
    order_time: datetime
    chef_charge: Decimal
    total_amount: Decimal
    items: list[FoodOrderItemResponse]


