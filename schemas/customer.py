from pydantic import BaseModel, ConfigDict
from typing import Optional

class CustomerCreate(BaseModel):
    customer_name: str
    phone: str 
    address:str

class CustomerUpdate(BaseModel):
    customer_name: Optional[str] = None
    phone: Optional[str] = None
    address:Optional[str] = None


class CustomerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_name: Optional[str] = None
    phone: str
    address: str