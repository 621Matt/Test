from sql.database import Base
from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime

class Accounts(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), index=True, unique=True)
    email = Column(String(50), index=True, unique=True)
    password = Column(String(255), nullable=False, index=True)

    # relationships
    calendar_objects = relationship("Calendar_Object", back_populates="owner",cascade="all, delete-orphan")


class Calendar_Object(Base):
    __tablename__ = "calendar_objects"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), index=True)
    start_time = Column(DateTime, index=True)
    end_time = Column(DateTime, index=True)
    place = Column(String(50), index=True, nullable=True)

    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    info = Column(String(255), nullable=False)
    type = Column(String(25), index=True)

    owner_id = Column(Integer, ForeignKey("users.id"))
    owner = relationship("Accounts", back_populates="calendar_objects")