from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import func
from fastapi import HTTPException
from schemas.food import FoodMenuCreate,FoodMenuUpdate
from model.models import FoodMenu


def get_food_menu(db: Session):
    try:
        foods = db.query(FoodMenu).all()
        if not foods:
            raise HTTPException(status_code=404,detail="No food items found")
        return foods
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500,detail="Database error occurred")


def get_food(db: Session,food_id: int):
    try:
        if food_id <= 0:
            raise HTTPException(status_code=400,detail="Food ID must be greater than zero")

        food = db.query(FoodMenu).filter(FoodMenu.id == food_id).first()
        if not food:
            raise HTTPException( status_code=404,detail="Food not found")
        return food

    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Database error occurred")

def create_food(db: Session,food: FoodMenuCreate ):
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

def update_food(db: Session,food_id: int, food: FoodMenuUpdate):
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

def delete_food(db: Session,food_id: int):
    food = db.query(FoodMenu).filter(FoodMenu.id == food_id).first()

    if not food:
        raise HTTPException(status_code=404, detail="Food not found")

    db.delete(food)
    db.commit()

    return {"message": "Food deleted successfully"}