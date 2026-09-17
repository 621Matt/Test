from mysqlengine import Base
from sqlalchemy import Column, Integer, String

# class User(Base):
#         __tablename__ ='users'

#         id = Column(Integer, primary_key = True, index=True) 
#         first_name = Column(String, primary_key = False, index=True)
#         last_name = Column(String, primary_key = False, index=True)
#         password = Column(String, primary_key = False, index=True)
#         user_id = Column(Integer)
        
class User(Base):
        __tablename__ = "users"
        id = Column(Integer, primary_key=True, index=False)
        username = Column(String, primary_key=False, index=True)
        password = Column(String, nullable=False)
    