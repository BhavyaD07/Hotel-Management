from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException
from model.models import FoodOrderItem,FoodOrder,FoodMenu
from decimal import Decimal
from sqlalchemy import func
from schemas.food import FoodOrderItemUpdate


def get_fooditems(db: Session):
    try:
        food_items = db.query(FoodOrderItem).all()

        if not food_items:
            raise HTTPException(status_code=404,detail="No food order items found")

        return food_items
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500,detail="Database error occurred")


def update_food_order_item(db: Session,item_id: int,item: FoodOrderItemUpdate):
    try:
        food_item = db.query(FoodOrderItem).filter(FoodOrderItem.id == item_id).first()

        if not food_item:
            raise HTTPException(status_code=404,detail="Food order item not found")

        update_data = item.model_dump(exclude_unset=True)

        if not update_data:
            raise HTTPException(status_code=400,detail="Provide at least one field to update")

        if "menu_id" in update_data:
            if update_data["menu_id"] <= 0:
                raise HTTPException(status_code=400,detail="Invalid menu ID")

            menu = db.query(FoodMenu).filter(FoodMenu.id == update_data["menu_id"]).first()

            if not menu:
                raise HTTPException(
                    status_code=404,detail="Food menu not found")

            if not menu.is_available:
                raise HTTPException(status_code=400,detail="Food item is unavailable")

            food_item.menu_id = menu.id
            food_item.unit_price = menu.food_price

        if "quantity" in update_data:
            if update_data["quantity"] <= 0:
                raise HTTPException(status_code=400,detail="Quantity must be greater than zero")

            food_item.quantity = update_data["quantity"]

        db.flush()

        order = db.query(FoodOrder).filter(FoodOrder.id == food_item.order_id).first()

        if not order:
            raise HTTPException(status_code=404,detail="Food order not found")

        food_total = db.query(func.sum(FoodOrderItem.unit_price * FoodOrderItem.quantity)).filter( FoodOrderItem.order_id == order.id).scalar() or Decimal("0.00")

        order.total_amount = food_total + order.chef_charge

        db.commit()
        db.refresh(food_item)

        return food_item

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500,detail="Database error occurred")


def delete_food_order_item(db: Session,item_id: int):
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
