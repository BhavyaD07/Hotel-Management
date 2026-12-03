from fastapi import APIRouter,Depends
from model.database import get_db
from sqlalchemy.orm import Session
from schemas.housekeeping import HouseKeepingResponse,HouseKeepingCreate,HouseKeepingUpdate
from controller import housekepeeing_controller

router=APIRouter(prefix="/housekeepings",tags=["HouseKeeping"])

@router.get("/",response_model=list[HouseKeepingResponse])
def get_all_housekeeping(db:Session=Depends(get_db)):
    return housekepeeing_controller.get_housekeeping(db)

@router.post("/",response_model=HouseKeepingResponse)
def create_task(housekeeping:HouseKeepingCreate,db:Session=Depends(get_db)):
    return housekepeeing_controller.create_housekeeping(db,housekeeping)

@router.put("/{housekeeping_id}",response_model=HouseKeepingResponse)
def update_task(housekeeping_id:int,task:HouseKeepingUpdate,db:Session=Depends(get_db)):
    return housekepeeing_controller.update_task(db,housekeeping_id,task)

@router.patch("/{housekeeping_id}",response_model=HouseKeepingResponse)
def partial_update_task(housekeeping_id:int,task:HouseKeepingUpdate,db:Session=Depends(get_db)):
    return housekepeeing_controller.partial_update(db,housekeeping_id,task)

@router.put("/{housekeeping_id}/complete")
def update_completed_task(housekeeping_id:int,db:Session=Depends(get_db)):
    return housekepeeing_controller.update_task_complete(db,housekeeping_id)


@router.delete("/{housekeeping_id}")
def delete_task(housekeeping_id:int,db:Session=Depends(get_db)):
    return housekepeeing_controller.delete_housekeeping(db,housekeeping_id)
