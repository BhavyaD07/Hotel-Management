from fastapi import APIRouter
from sqlalchemy.orm import Session
from fastapi import Depends
from model.database import get_db
from controller import foodmenu_controller
from schemas.food import FoodMenuResponse,FoodMenuUpdate,FoodMenuCreate

router=APIRouter(prefix="/foodmenu",tags=["FoodMenu"])

@router.get("/",response_model=list[FoodMenuResponse])
def get_all(db:Session=Depends(get_db)):
    return foodmenu_controller.get_food_menu(db)

@router.get("/{food_id}",response_model=FoodMenuResponse)
def get_menu(food_id: int,db:Session=Depends(get_db)):
    return foodmenu_controller.get_food(db,food_id)

@router.post("/",response_model=FoodMenuResponse)
def create_foodmenu(food:FoodMenuCreate,db:Session=Depends(get_db)):
    return foodmenu_controller.create_food(db,food)

@router.put("/food_id",response_model=FoodMenuResponse)
def update_foodmenu(food_id:int,food:FoodMenuUpdate,db:Session=Depends(get_db)):
    return foodmenu_controller.update_food(db,food_id,food)

@router.delete("{food_id}")
def delete_menu(food_id: int,db:Session=Depends(get_db)):
    return foodmenu_controller.delete_food(db,food_id)