from fastapi import APIRouter,Depends
from schemas.customer import CustomerResponse,CustomerCreate,CustomerUpdate
from model.database import get_db
from sqlalchemy.orm import Session
from controller import customer_controller
from auth import get_current_user


router= APIRouter(prefix="/customers",tags=["Customer"],dependencies=[Depends(get_current_user)])

@router.get("/",response_model = list[CustomerResponse])
def get_all(db:Session=Depends(get_db)):
    return customer_controller.get_all(db)

@router.post("/",response_model = CustomerResponse)
def create_customer(customer:CustomerCreate,db:Session=Depends(get_db)):
    return customer_controller.create_customer(db,customer)

@router.put("/customer_id",response_model=CustomerResponse)
def update_customer(customer_id : int,customer:CustomerUpdate,db:Session= Depends(get_db)):
    return customer_controller.update(db,customer_id,customer)
@router.delete("/customer_id",response_model=CustomerResponse)
def delete_customer(customer_id:int,db:Session=Depends(get_db)):
    return customer_controller.delete(db,customer_id)
