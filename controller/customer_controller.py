from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from fastapi import Depends,HTTPException
from model.database import get_db
from model.models import Customer


def get_all(db: Session):
    try:
        return db.query(Customer).all()
    except SQLAlchemyError as e:
            db.rollback()
            raise HTTPException(status_code=500, detail=str(e))


def get_by_id(db:Session,customer_id):
    try:
        customer=db.query(Customer).filter(Customer.id==customer_id).first()
        if not customer:
            raise HTTPException(status_code=404,detail="customer not found")
        return customer
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500,detail=str(e))

def create_customer(db: Session,customer):
    try:
        new_customer = Customer(
        customer_name=customer.customer_name,
        phone=customer.phone,
        address=customer.address)
        db.add(new_customer)
        db.commit()
        db.refresh(new_customer)
        return new_customer
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

def update(db:Session,customer_id,customer):
    try:
        db_customer= db.query(Customer).filter(Customer.id== customer_id).first()
        if not db_customer:
            raise HTTPException(status_code=404,detail="customer not found")
        db_customer.customer_name=customer.customer_name
        db_customer.phone=customer.phone
        db_customer.address=customer.address
        db.commit()
        db.refresh(db_customer)

        return db_customer
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

def delete(db:Session,customer_id):
    try:
        del_customer = db.query(Customer).filter(Customer.id==customer_id).first()
        db.delete(del_customer)
        db.commit()
        return {"customer deleted"}
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

