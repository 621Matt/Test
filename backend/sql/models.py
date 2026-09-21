from sql.database import Base
from sqlalchemy import Column, Integer, String, Boolean

        
class Accounts(Base):
        __tablename__ = "users"
        id = Column(Integer, primary_key=True, index=True)
        username = Column(String(50), primary_key=False, index=True, unique=True)
        email = Column(String(50), primary_key=False, index=True, unique=True)
        password = Column(String(50), nullable=False, index=True)

# -- Will do soon -- 
# class Calendar(Base):
        # __tablename__ = "calender"