from fastapi import Depends,HTTPException,status
from model.database import SessionLocal
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session
from model.database import get_db
import os 
import jwt
from model.models import User
import jwt
from jwt.exceptions import (ImmatureSignatureError, ExpiredSignatureError,InvalidSignatureError,InvalidTokenError)

from datetime import datetime,timedelta,timezone
from dotenv import load_dotenv
load_dotenv()

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is missing from .env")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRY_MINUTES = 30
password_hash = PasswordHash.recommended()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")


def hash_password(password:str):
    return password_hash.hash(password)

def verify_hash_password(entered_password: str, hash_password:str):
    return password_hash.verify(entered_password,hash_password)
def create_token(data: dict):
    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRY_MINUTES)

    to_encode.update({
        "iat": datetime.now(timezone.utc),
        "exp": expire})

    try:
        return jwt.encode(to_encode,SECRET_KEY,algorithm=ALGORITHM)
    except TypeError as e:
        raise ValueError(f"JWT payload contains invalid data: {e}")

def get_current_user(token: str = Depends(oauth2_scheme),db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM])

        user_id = payload.get("sub")

        if user_id is None:
            raise HTTPException(status_code=401,detail="User ID missing from token")

        user_id = int(user_id)

    except ImmatureSignatureError:
         raise HTTPException(status_code=401,detail="Check server time.")

    except ExpiredSignatureError:
         raise HTTPException(status_code=401,detail="Token has expired")

    except jwt.InvalidSignatureError:
            raise HTTPException(status_code=401,detail="Check SECRET_KEY.")
    
    except jwt.InvalidTokenError:
            raise HTTPException(status_code=401,detail="invalid JWT")

    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=401,detail="User not found")

    return user

def admin_user(current_user:User=Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=401,detail="Invalid User")
    return current_user
