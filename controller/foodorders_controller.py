from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException
from model.models import FoodOrder,Booking,FoodMenu,FoodOrderItem
from schemas.food import FoodOrderCreate,FoodOrderUpdate
from utils import to_utc
from decimal import Decimal

def get_foodorders(db:Session):
    try:
        return db.query(FoodOrder).all()
    except SQLAlchemyError as e :
        raise HTTPException(status_code=500,detail=str(e))


def create_food_order(db: Session,order: FoodOrderCreate):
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


def update_order(db: Session,order_id: int,order: FoodOrderUpdate):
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


