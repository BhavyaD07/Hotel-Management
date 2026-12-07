from fastapi import APIRouter,Depends
from sqlalchemy.orm import Session
from schemas.users import UserResponse,UserRegister,TokenResponse
from jwt.exceptions import InvalidTokenError
from model.database import get_db
from controller.auth_controller import register_user,login_user
from fastapi.security import OAuth2PasswordRequestForm

router = APIRouter(tags=["Authentication"])

@router.post("/register",response_model=UserResponse)
def register(user_data: UserRegister,db: Session = Depends(get_db)):
    return register_user(db,user_data)


@router.post("/login",response_model =TokenResponse)
def login(db: Session=Depends(get_db),form_data: OAuth2PasswordRequestForm = Depends()):
    return login_user(db,form_data)
