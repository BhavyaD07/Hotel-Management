from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException
from model.models import Bill

def get_bills(db:Session):
    try:
        return db.query(Bill).all()
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500,detail=str(e))


def get_bill(db: Session,bill_id:int):
    try:
        db_bill = db.query(Bill).filter(Bill.id==bill_id).first()
        if not db_bill:
            raise HTTPException (status_code=404,detail=" bill not found")
        return db_bill
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500,detail=str(e))
