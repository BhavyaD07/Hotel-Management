from pydantic import BaseModel,ConfigDict
from typing import Optional

class EmployeeCreate(BaseModel):
    employee_name: str


class EmployeeUpdate(BaseModel):
    employee_name: Optional[str] = None


class EmployeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_name: Optional[str] = None
