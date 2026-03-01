from pydantic import BaseModel

class CourtCreate(BaseModel):
    name: str
    max_people: int

class UserCreate(BaseModel):
    name: str
    gender: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user_id:int

class CourtData(BaseModel):
    name:str
    max_people: int

class CourtResponse(BaseModel):
    name:str
    max_people: int
    status: str
    available_in:int
    class Config:
        orm_mode=True

class CreateStatus(BaseModel):
    name: str

class UpdateCourtStatus(BaseModel):
    court_name: str
    status: int
    user_id:int

class GetCourtStatus(BaseModel):
    court_id: int

