from fastapi import APIRouter,Depends
from sqlalchemy.orm import Session
from model.database import get_db
from schemas.food import FoodOrderItemResponse,FoodOrderItemUpdate
from controller import foodorderitems_controller

router= APIRouter(prefix="/foodorderitems",tags=["FoodOrderItem"])


@router.get("/",response_model=list[FoodOrderItemResponse])
def get_all(db:Session=Depends(get_db)):
    return foodorderitems_controller.get_fooditems(db)

@router.patch("/item_id",response_model=FoodOrderItemResponse)
def update_foodorder_items(item_id:int,item:FoodOrderItemUpdate,db:Session=Depends(get_db)):
    return foodorderitems_controller.update_food_order_item(db,item_id,item)


@router.delete("/item_id")
def delete_fooditem(item_id:int,db:Session=Depends(get_db)):
    return foodorderitems_controller.delete_food_order_item(db,item_id)