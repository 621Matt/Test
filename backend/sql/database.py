from __future__ import annotations

from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm import declarative_base
import os
from datetime import datetime, timezone
from typing import Annotated
from sqlalchemy.orm import Session
from fastapi import Depends, HTTPException
from zoneinfo import ZoneInfo

from sql.validation import AccountValidation, CalendarObjectValidation

from sql.security import hash_password, verify_password
from auth import create_token

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'niner_atlasDB.db')
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{DB_FILE}")
engine_options = {"connect_args": {"check_same_thread": False}} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, **engine_options)


Local_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

Base = declarative_base()

# Import models only after Base exists; models import Base from this module.
from sql import models  # noqa: E402


def get_db():
    db = Local_session()
    try:
        yield db
    finally:
        db.close()
        
db_dependency = Annotated[Session, Depends(get_db)]


# ----- functions for navigating the database -----

def CreateAccount(user: AccountValidation, db: Session):
    query = select(models.Accounts).where(
        (models.Accounts.username == user.username) |
        (models.Accounts.email == user.email)
    )
    existing_user = db.execute(query).scalar_one_or_none()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Username or email already exists."
        )

    #encryption from security.py
    hashed_pw = hash_password(user.password)
        
    new_user = models.Accounts(
        username=user.username,
        email=user.email,
        password=hashed_pw
        )


    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {
        'message' : 'User was created successfully'
    }
        
def FindUser(username: str, db: Session):
    query = select(models.Accounts).where(models.Accounts.username == username)
    result = db.execute(query)
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def LoginCredentials(username: str, password: str, db: Session):
    user = FindUser(username, db)

    # takes ecrypted password, decrypts it, and checks against the one the user entered
    if not verify_password(password, user.password):
        raise HTTPException(status_code=401, detail="The Username or Password is incorrect")

    token = create_token({'sub': user.username})

    return {
        'message' : 'Login Successful', 
        'access_token' : token,
        'token_type' : 'bearer',
        'username' : user.username
    }

def GetProfile(username, db, payload):
    auth_user = payload.get('sub')
    if auth_user != username:
        raise HTTPException(status_code=403, detail="Access denied!")

    user = FindUser(username, db)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "username": user.username,
        "email": user.email
    }

def _as_utc_naive(value: datetime) -> datetime:
    if value.tzinfo is None:
        value = value.replace(tzinfo=ZoneInfo("America/New_York"))
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def serialize_calendar_object(item: models.Calendar_Object) -> dict:
    def iso_utc(value: datetime | None):
        if value is None:
            return None
        return value.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")

    return {
        "id": item.id,
        "name": item.name,
        "start_time": iso_utc(item.start_time),
        "end_time": iso_utc(item.end_time),
        "place": item.place,
        "info": item.info,
        "type": item.type,
        "source_kind": item.source_kind,
        "source_id": item.source_id,
        "source_url": item.source_url,
        "owner_id": item.owner_id,
    }


def CreateCalendarObject(owner_id: int, item: CalendarObjectValidation, db: Session):
    # confirm the owner exists before attaching a row to them
    owner = db.get(models.Accounts, owner_id)
    if owner is None:
        raise HTTPException(status_code=404, detail="User not found")

    new_object = models.Calendar_Object(
        name=item.name,
        start_time=_as_utc_naive(item.start_time),
        end_time=_as_utc_naive(item.end_time),
        place=item.place,
        info=item.info,
        type=item.type,
        source_kind=item.source_kind or "custom",
        source_id=item.source_id,
        source_url=item.source_url,
        owner_id=owner_id
    )

    try:
        db.add(new_object)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="This imported event is already on your calendar") from error
    db.refresh(new_object)
    return serialize_calendar_object(new_object)

def GetCalendarObjectById(object_id: int, db: Session):
    query = select(models.Calendar_Object).where(models.Calendar_Object.id == object_id)
    result = db.execute(query)
    calendar_object = result.scalar_one_or_none()
    if calendar_object is None:
        raise HTTPException(status_code=404, detail="Calendar object not found")
    return calendar_object

def GetCalendarObjectsByUser(owner_id: int, db: Session):
    query = select(models.Calendar_Object).where(models.Calendar_Object.owner_id == owner_id)
    result = db.execute(query)
    return result.scalars().all()

def GetCalendarObjectsByMonth(owner_id: int, db: Session):
    eastern_now = datetime.now(ZoneInfo("America/New_York"))
    current_month = eastern_now.month
    if current_month == 12:
        startOfThisMonth = datetime(eastern_now.year, current_month, 1, tzinfo=ZoneInfo("America/New_York"))
        startOfNextMonth = datetime(eastern_now.year + 1, 1, 1, tzinfo=ZoneInfo("America/New_York"))
    else:
        startOfThisMonth = datetime(eastern_now.year, current_month, 1, tzinfo=ZoneInfo("America/New_York"))
        startOfNextMonth = datetime(eastern_now.year, current_month + 1, 1, tzinfo=ZoneInfo("America/New_York"))
    startOfThisMonth = startOfThisMonth.astimezone(timezone.utc).replace(tzinfo=None)
    startOfNextMonth = startOfNextMonth.astimezone(timezone.utc).replace(tzinfo=None)
    
    query = select(models.Calendar_Object).where(models.Calendar_Object.owner_id == owner_id, models.Calendar_Object.start_time < startOfNextMonth, models.Calendar_Object.start_time >= startOfThisMonth)
    result = db.execute(query)
    return result.scalars().all()


def updateCalendarObjectById(owner_id: int, object_id: int, item: CalendarObjectValidation, db: db_dependency):
    query = select(models.Calendar_Object).where(models.Calendar_Object.owner_id == owner_id, models.Calendar_Object.id == object_id)
    result = db.execute(query).scalar_one_or_none()

    if not result:
        raise HTTPException(status_code=404, detail="Calendar object not found")

    result.name = item.name or result.name
    result.start_time = _as_utc_naive(item.start_time) if item.start_time else result.start_time
    result.end_time = _as_utc_naive(item.end_time) if item.end_time else result.end_time
    result.place = item.place or result.place
    result.info = item.info or result.info
    result.type = item.type or result.type
    result.source_kind = item.source_kind or result.source_kind
    result.source_id = item.source_id if item.source_id is not None else result.source_id
    result.source_url = item.source_url if item.source_url is not None else result.source_url

    db.add(result)
    db.commit()
    db.refresh(result)
    return serialize_calendar_object(result)
    
def deleteCalendarObjectById(owner_id: int, object_id: int, db: Session):
    query = select(models.Calendar_Object).where(models.Calendar_Object.owner_id == owner_id, models.Calendar_Object.id == object_id)
    result = db.execute(query).scalar_one_or_none()
    if not result:
        raise HTTPException(status_code=404, detail="Calendar object not found")
    db.delete(result)
    db.commit()
    return result.name
