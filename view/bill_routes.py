from fastapi import APIRouter,Depends
from sqlalchemy.orm import Session
from model.database import get_db
from schemas.bill import BillResponse
from controller import bill_controller

router = APIRouter(prefix="/bills",tags=["Bill"])

@router.get("/",response_model=list[BillResponse])
def get_all_bills(db:Session=Depends(get_db)):
    return bill_controller.get_bills(db)

@router.get("/{bill_id}")
def get_bill(bill_id:int,db:Session=Depends(get_db)):
    return bill_controller.get_bills(db,bill_id)