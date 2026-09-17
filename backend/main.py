from fastapi import FastAPI, Depends
from mysqlengine import Base, engine, get_db
from sqlalchemy.orm import Session

app = FastAPI()

Base.metadata.create_all(bind = engine)

@app.get('/sql')

def sql_testing(db:Session = Depends(get_db)):
    return {
        'message' : 'DB Table Created!'
    }
    

