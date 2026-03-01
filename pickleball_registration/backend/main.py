import http

from fastapi import FastAPI, Depends, HTTPException, status,APIRouter,Header
from sqlalchemy.orm import Session
from jose import JWTError, jwt
from typing import List
import  logging
from sqlalchemy import func
import requests
from models import User,Court,CourtStatus,Status,UserSession,Games
import  models,schemas,auth
from database import engine,SessionLocal
from datetime import datetime,timedelta

models.Base.metadata.create_all(bind=engine)


def get_db():
    db=SessionLocal()

    try:
        yield db
    finally:
        db.close()
def validate_token(authorization=Header(None),db:Session=Depends(get_db)):
    scheme, token = authorization.split()
    if scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Invalid scheme")
    exp_date=db.query(UserSession.expiry_date).filter(UserSession.access_token==token).first()
    if not exp_date or  exp_date.expiry_date <=datetime.utcnow():
        raise HTTPException(status_code=401,detail="Token Expired")
    else:
        return {"token":token}

app=FastAPI()

protected_router=APIRouter(prefix='/api',dependencies=[Depends(validate_token)])
public_router=APIRouter()

@public_router.post("/singup")
def signup(user: schemas.UserCreate,db:Session=Depends(get_db)):
    if db.query(User).filter(User.name==user.name).first():
        raise HTTPException(status_code=400,detail="User Already Exist")
    new_user=User(
        name=user.name,
        password_hash=auth.hash_pwd(user.password),
        gender=user.gender
    )

    db.add(new_user)
    db.commit()

    return {"message":"user created successfully"}

@public_router.post("/login",response_model=schemas.Token)
def login(user_name,password,db:Session=Depends(get_db)):
    db_user=db.query(User.id.label('user_id'),User.password_hash).filter(User.name==user_name).first()
    if not db_user or not auth.verify_pwd(password,db_user.password_hash):
        raise HTTPException(status_code=401,detail='Invalid Credentials')

    token=auth.create_access_token({"sub":user_name})
    if token:
        session_data={"user_id":db_user.user_id,"access_token":token}
        update_user_session(session_data,db)
    return {"access_token":token,"token_type":'bearer',"user_id":db_user.user_id}

@protected_router.post("/create_court")
def create_court(court:schemas.CourtCreate,db:Session=Depends(get_db)):
    court_name=db.query(Court).filter(Court.name==court.name).first()
    if court_name:
        return {"response":"Court is Already Exist"}
    else:
       new_court=Court(name=court.name,max_people=court.max_people)
       db.add(new_court)
       db.commit()
       return {'response':f'Court {court.name} is created successfully'}

@protected_router.get("/get_court_name",response_model=schemas.CourtResponse)
def get_court_name(name:str,db:Session=Depends(get_db)):
    court_name = db.query(Court).filter(Court.name == name).first()
    if not court_name:
        return HTTPException(status_code=404,detail=f'{name} does not Exist')

    return court_name

@protected_router.get("/get_all_courts")
def get_all_available_court(db:Session=Depends(get_db)):
    data_dict={}
    response=[]
    avail_courts=db.query(Court.name,Court.max_people,Status.name.label('status'),func.max(Games.created_date.label('last_booked_date')))\
        .join(CourtStatus,CourtStatus.court_id==Court.id)\
        .join(Status,Status.id==CourtStatus.status)\
        .outerjoin(Games,Games.court_id==Court.id)\
        .group_by(
        Court.name,
        Court.max_people,
        Status.name).all()
    if len(avail_courts)>0:
        for name,max_people,status,last_booked_date in  avail_courts:
            if last_booked_date is not None:
                booked_time = round(((datetime.utcnow() - last_booked_date).total_seconds() / 60))
                avail_time=30-booked_time
                if avail_time <=0:
                    avail_time = 0
                    update_court_booking_status(name,1,db)
                else:
                    avail_time = avail_time
                response.append(
                    {
                        "name": name,
                        "max_people": max_people,
                        "status": status,
                        "available_in": avail_time
                    }
                )

            else:
                response.append(
                    {
                        "name": name,
                        "max_people": max_people,
                        "status": status,
                        "available_in": 0
                    }
                )

    return response

@protected_router.post("/create_status")
def create_status(status: schemas.CreateStatus,db:Session=Depends(get_db)):
    status_val=db.query(Status).filter(Status.name==status.name).first()
    if status_val:
        raise HTTPException(status_code=400,detail=f'{status.name} Already Exist')

    new_status=Status(
        name=status.name
    )

    db.add(new_status)
    db.commit()

    return {"response":f'status {status.name} created successfully'}

@protected_router.post("/update_court_status")
def update_court_status(update_status: schemas.UpdateCourtStatus,db:Session=Depends(get_db)):
    update_court_booking_status(update_status.court_name,update_status.status,db)
    court_id=db.query(Court.id).filter(Court.name==update_status.court_name).first()
    update_games(court_id[0],update_status.user_id,db)
    return {"response":f'{update_status.status} update for {update_status.court_name}',
            "status":"success"}

@protected_router.get("/get_court_status")
def get_court_status(court_id,db:Session=Depends(get_db)):
    court_status=db.query(CourtStatus.status,Status.name).join(Status,CourtStatus.status==Status.id).filter(CourtStatus.court_id==court_id).first()
    if not court_status:
        raise HTTPException(status_code=404,detail=f'{court_id} does not Exist')
    return {"response":court_status,
            "status":"success"}


def update_user_session(session_data:dict,db:Session=Depends(get_db)):
    data=UserSession(
        user_id=session_data.get("user_id"),
        access_token=session_data.get("access_token"),
        created_date=datetime.utcnow(),
        expiry_date=datetime.utcnow()+timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES))

    db.add(data)
    db.commit()

def update_games(court_id,user_id,db:Session):

    try:
        add_games=Games(
            court_id=court_id,
        created_date = datetime.utcnow(),
        user_id = user_id
        )

        db.add(add_games)
        db.commit()

    except:
        raise HTTPException(status_code=400,detail="Error in updating DB")


def update_court_booking_status(court_name,status,db:Session):
    update_status_val = db.query(CourtStatus).join(Court, Court.id == CourtStatus.court_id).filter(
        Court.name == court_name).first()

    update_status_val.status = status
    db.commit()
    db.refresh(update_status_val)


app.include_router(protected_router)
app.include_router(public_router)