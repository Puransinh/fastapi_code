from sqlalchemy import Column,Integer,String,ForeignKey,DateTime
from sqlalchemy.orm import relationship
from database import  Base

class Court(Base):
    __tablename__='court'

    id=Column(Integer,primary_key=True)
    name=Column(String,unique=True,index=True)
    max_people=Column(Integer)

    games=relationship('Games',back_populates='court')

class User(Base):
    __tablename__='users'

    id=Column(Integer,primary_key=True)
    name=Column(String,unique=True,index=True)
    password_hash=Column(String)
    gender=Column(String)

    user_id=relationship('UserSession',back_populates='user_session_user_id')
    games_user_id=relationship("Games",back_populates="user")

class Games(Base):
    __tablename__='games'

    id=Column(Integer,primary_key=True)
    court_id=Column(Integer,ForeignKey('court.id'),nullable=False)
    created_date=Column(DateTime,default=None)
    user_id=Column(Integer,ForeignKey('users.id'),nullable=False)

    court=relationship('Court',back_populates= 'games')

    user = relationship('User', back_populates='games_user_id')


class Status(Base):
    __tablename__='status'

    id=Column(Integer,primary_key=True)
    name=Column(String)

    status_code=relationship('CourtStatus',back_populates='court_status')

class CourtStatus(Base):
    __tablename__='court_status'

    id=Column(Integer,primary_key=True)
    court_id=Column(Integer,ForeignKey('court.id'),nullable=False)
    status=Column(Integer,ForeignKey('status.id'))

    court_status=relationship('Status',back_populates='status_code')

class UserSession(Base):

    __tablename__='user_session'

    id=Column(Integer,primary_key=True)
    user_id=Column(Integer,ForeignKey('users.id'),nullable=False)
    access_token=Column(String,nullable=False,unique=True)
    created_date=Column(DateTime,default=None)
    expiry_date=Column(DateTime)

    user_session_user_id=relationship('User',back_populates='user_id')