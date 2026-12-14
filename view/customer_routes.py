from fastapi import APIRouter,Depends
from schemas.customer import CustomerResponse,CustomerCreate
from model.database import get_db
from sqlalchemy.orm import Session
from controller import customer_controller
from auth import get_current_user


router= APIRouter(prefix="/customers",tags=["Customer"],dependencies=[Depends(get_current_user)])

@router.get("/",response_model = list[CustomerResponse])
def get_all(db:Session=Depends(get_db)):
    return customer_controller.get_all(db)

# @router.post("/",response_model = CustomerResponse)
# def create_customer(customer:CustomerCreate,db:Session=Depends(get_db)):
#     return customer_controller.create_customer(db,customer)

