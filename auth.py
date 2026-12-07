from fastapi import Depends,HTTPException
from model.database import SessionLocal
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session
from model.database import get_db
import os 
import jwt
from datetime import datetime,timedelta,timezone
from dotenv import load_dotenv
load_dotenv()

SECRET_KEY = os.getenv["JWT_SECRET_KEY"]
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRY_MINUTES = 30

password_hash = PasswordHash.recommended()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def hash_password(password:str):
    return password_hash.hash(password)

def verify_hash_password(entered_password: str, hash_password:str):
    return password_hash.verify(entered_password,hash_password)

def create_token(data:dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc)+timedelta(minutes=ACCESS_TOKEN_EXPIRY_MINUTES)
    to_encode.update({
        "issued_at" : datetime.now(timezone.utc),
        "exp" : expire
    }
    )
    return jwt.encode(
        to_encode,SECRET_KEY,ALGORITHM
    )

def get_current_user(token: str = Depends(oauth2_scheme),db: Session=Depends(get_db)):
    
