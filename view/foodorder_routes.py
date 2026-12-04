from sqlalchemy.orm import Session
from model.database import get_db
from controller import foodorders_controller
from fastapi import APIRouter,Depends
from schemas.food import FoodOrderResponse,FoodOrderCreate,FoodOrderUpdate

router=APIRouter(prefix="/foodorders",tags=["FoodOrder"])

@router.get("/",response_model=list[FoodOrderResponse])
def get_all(db:Session=Depends(get_db)):
    return foodorders_controller.get_foodorders(db)

@router.post("/",response_model=FoodOrderResponse)
def create_foodOrder(order:FoodOrderCreate,db:Session=Depends(get_db)):
    return foodorders_controller.create_food_order(db,order)

@router.put("/{order_id}",response_model=FoodOrderResponse)
def update_foodorder(order_id:int,order:FoodOrderUpdate,db:Session=Depends(get_db)):
    return foodorders_controller.update_order(db,order_id,order)
