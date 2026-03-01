from passlib.context import  CryptContext
from datetime import datetime,timedelta
from jose import jwt,JWTError


SECRET_KEY = "super-secret-key"  # move to env later
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


pwd_context=CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_pwd(password: str):
    return pwd_context.hash(password)

def verify_pwd(password,hashed):
    return pwd_context.verify(password,hashed)


def create_access_token(data: dict):
    to_encode=data.copy()
    expire=datetime.utcnow()+timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({'exp':expire})

    return jwt.encode(to_encode,SECRET_KEY,algorithm=ALGORITHM)