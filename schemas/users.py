from pydantic import BaseModel, EmailStr


class UserRegister(BaseModel):

    name: str
    email: EmailStr
    password: str
    role:str

class UserResponse(BaseModel):

    id: int
    name: str
    email: EmailStr
    role: str

    model_config = {"from_attributes": True}

class TokenResponse(BaseModel):

    access_token: str
    token_type: str










  