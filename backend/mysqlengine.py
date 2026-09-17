from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
import urllib.parse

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