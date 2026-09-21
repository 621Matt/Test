from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
import urllib.parse

from typing import Annotated
from sqlalchemy.orm import Session
from fastapi import Depends, HTTPException

# from sql.models import Users
import sql.models
from sql.validation import AccountValidation

# this imports the encryption algorithm for SHA-256 encryption stored ind encryption.py
from encryption import hash_password, verify_password

# These variables are hardcoded for my PC's settiongs for SQL Workbench CE.
# For now, you can modify these to the settings you may have for you,
# however the finished product should be a default global setting + script that auto connects to the database 

username = 'root'
password = urllib.parse.quote_plus('alpine55@')
host = 'localhost'
port = '3306'
db_name = 'nineratlas'
DATABASE_URL = f'mysql+pymysql://{username}:{password}@{host}:{port}/{db_name}'

engine = create_engine(DATABASE_URL)

Local_session = sessionmaker(bind=engine, autoflush=False)

Base = declarative_base()


def get_db():
    db = Local_session()
    try:
        return db
    finally:
        db.close()
        
db_dependency = Annotated[Session, Depends(get_db)]


# ----- functions for navigating the database -----

def CreateAccount(user: AccountValidation, db: Session):
    query = select(sql.models.Users).where(
        (sql.models.Users.username == user.username) | 
        (sql.models.Users.email == user.email)
    )
    existing_user = db.execute(query).scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Username or email already exists."
        )
        
    new_user = sql.models.Users(
        username=user.username,
        email=user.email,

        #encripts password before saving it on db
        password=hash_password(user.password)
    )

    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {
        'message' : 'User was created successfully'
    }
        
def FindUser(username: str, db: Session):
    query = select(sql.models.Users).where(sql.models.Users.username == username)
    result = db.execute(query)
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def LoginCredentials(username: str, password: str, db: Session):
    user = FindUser(username, db)

    #decripts password and compares it against plaintext version of it.
    if not verify_password(password, user.password):
        raise HTTPException(
            status_code=401,
            detail="The Username or Password is incorrect"
        )
    
    return {
        'message' : 'Login Successful'
    }