from fastapi import HTTPException
from sqlalchemy.orm import Session
from model.models import User
from auth import (hash_password,verify_hash_password,create_token)


def register_user( db: Session,user_data):

    existing_user = db.query(User).filter(User.email == user_data.email).first()

    if existing_user:
        raise HTTPException(status_code=400,detail="Email already registered")

    new_user = User(
        name=user_data.name,
        email=user_data.email,
        hashed_password=hash_password(user_data.hash_password),
        role=user_data.role)

    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


def login_user( db: Session,email: str, password: str):

    user = db.query(User).filter(User.email == email).first()

    if not user or not verify_hash_password(password,user.hashed_password):
        raise HTTPException(status_code=401,detail="Invalid email or password")

    token = create_token({"sub": str(user.id)})

    return {"access_token": token,"token_type": "bearer"}


