from fastapi import APIRouter,Depends
from model.database import get_db
from sqlalchemy.orm import Session
from schemas.employee import EmployeeCreate,EmployeeUpdate,EmployeeResponse
from controller import employee_controller

router=APIRouter(prefix="/employees",tags=["Employee"])

@router.get("/",response_model=list[EmployeeResponse])
def get_all_employees(db:Session=Depends(get_db)):
    return employee_controller.get_employees(db)

@router.post("/",response_model=EmployeeResponse)
def create_employees(employee:EmployeeCreate,db:Session=Depends(get_db)):
    return employee_controller.create_employee(db,employee)


@router.put("/{employee_id}",response_model=EmployeeResponse)
def update_employee(employee_id: int,employee:EmployeeUpdate,db:Session=Depends(get_db)):
    return employee_controller.update_employee(db,employee_id,employee)


@router.patch("/{employee_id}",response_model=EmployeeResponse)
def update_employee(employee_id: int,employee:EmployeeUpdate,db:Session=Depends(get_db)):
    return employee_controller.partial_update_employee(db,employee_id,employee)

@router.delete("/{employee_id}")
def delete_employees(employee_id:int,db:Session=Depends(get_db)):
    return employee_controller.delete_employee(db,employee_id)


