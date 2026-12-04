from fastapi import Depends,HTTPException
from model.database import SessionLocal
from fastapi.security import OAuth2PasswordBearer
from passlib.context import bcrypt
from sqlalchemy.orm import Session


