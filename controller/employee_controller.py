from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException
from model.models import Employee
from schemas.employee import EmployeeCreate,EmployeeUpdate



def get_employees(db: Session):
    try:
        return db.query(Employee).all()
    
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500, detail=str(e))

def create_employee(db: Session,employee: EmployeeCreate):
    try:
        new_employee = Employee(employee_name=employee.employee_name)

        db.add(new_employee)
        db.commit()
        db.refresh(new_employee)
        return new_employee

    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


def update_employee(db: Session,employee_id: int,employee: EmployeeUpdate):
    try:
        db_employee = db.query(Employee).filter(Employee.id == employee_id).first()

        if not db_employee:
            raise HTTPException(status_code=404, detail="Employee not found")
        db_employee.employee_name = employee.employee_name
        db.commit()
        db.refresh(db_employee)

        return db_employee
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


def partial_update_employee(db: Session,employee_id: int,employee: EmployeeUpdate):
    try:
        db_employee = db.query(Employee).filter(Employee.id == employee_id).first()

        if not db_employee:
            raise HTTPException(status_code=404, detail="Employee not found")

        update_data = employee.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_employee,key,value)
        db.commit()
        db.refresh(db_employee)
        return db_employee
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


def delete_employee(db: Session,employee_id: int):
    db_employee = db.query(Employee).filter(Employee.id == employee_id).first()

    if not db_employee:
        raise HTTPException(status_code=404,detail="Employee not found")

    db.delete(db_employee)
    db.commit()

    return {"message": "Employee deleted successfully"}