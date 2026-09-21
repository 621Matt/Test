from sqlalchemy.orm import relationship
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Boolean
from sql.database import Base



#grand parent class: stores the user info: id, username, email, password, and their calendar/calendars   
class Users(Base):
        __tablename__ = "users"
        id = Column(Integer, primary_key=True, index=True)
        username = Column(String(50), primary_key=False, index=True, unique=True)
        email = Column(String(50), primary_key=False, index=True, unique=True)
        password = Column(String(50), nullable=False, index=True)

        calendars = relationship(
             "Calendar",
             back_populates="user",
             cascade="all, delete-orphan"
        )

class Calendar(Base):
        __tablename__ = "calendars"

        #properties of a calendar:
        id = Column(Integer, primary_key=True, index=True)

        user_id = Column(
                Integer, 
                ForeignKey("users.id"), 
                nullable=False, 
                index=True
        )
        
        name = Column(String(100), nullable=False)


        #relationships of a calendar:
        User = relationship(
                "Users",
                back_populates= "calendars"
        )

        events = relationship(
                "Events",
                back_populates="calendar",
                cascade="all, delete-orphan"
        )

        courses = relationship(
                "Courses",
                back_populates="calendar",
                cascade="all, delete-orphan"
        )

        assignments = relationship(
                "Assignments",
                back_populates="calendar",
                cascade="all, delete-orphan"
        )

class Events(Base):
        __tablename__ = "events"

        #propeties of an event:
        id = Column(Integer, primary_key=True, index=True)

        calendar_id = Column(
                Integer,
                ForeignKey("calendars.id"),
                nullable=False,
                index=True
        )

        name = Column(String(100), nullable=False)
        time = Column(String(50))
        info = Column(String(500))

        #relationships of an event

        calendar = relationship(
                "Calendar",
                back_populates="events"
        )

class Courses(Base):
        __tablename__ = "courses"

        
        id = Column(Integer, primary_key=True, index=True)

        calendar_id = Column(
                Integer,
                ForeignKey("calendars.id"),
                nullable=False,
                index=True
        )
        
        #propeties of a course:
        name = Column(String(100), nullable=False)
        course_number = Column(Integer(4), nullable=False)
        info = Column(String(500))

        #relationships of a course:
        calendar = relationship(
                "Calendar",
                back_populates="events"
        )

class Assignments(Base):
        __tablename__ = "assignments"

        
        id = Column(Integer, primary_key=True, index=True)

        calendar_id = Column(
                Integer,
                ForeignKey("calendars.id"),
                nullable=False,
                index=True
        )

        #propeties of an assignment:
        name = Column(String(100), nullable=False)
        due_date = Column(String(50))


        #relationships of an assignment:
        calendar = relationship(
                "Calendar",
                back_populates="assignments"
        )