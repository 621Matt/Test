from pydantic import BaseModel
from datetime import datetime
from typing import Optional

# Validates the recieved data matches the format in models.py
class AccountValidation(BaseModel):
    username : str
    email : str
    password : str
    
class LoginRequest(BaseModel):
    username: str
    password: str

class CalendarObjectValidation(BaseModel):
    name: str
    time: datetime
    place: Optional[str] = None
    info: str
    type: str