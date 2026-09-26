# How To Test Backend (as of 9/17)

### Reminder: 
I have yet to add a command for the "pycache" folders, so in the meantime, make sure to delete them and do not commit them; otherwise, changes you make can be disregarded and will not be noticed by FastAPI during testing.

### Command Line (pip) Installs
* FastAPI
* uvicorn
* SQLAlchemy
* Pydantic
* PyMySQL
* PyJWT

```
pip install fastapi uvicorn sqlalchemy pydantic pymysql PyJWT
```

# VSCode Steps

After you've installed everything, simply launch a terminal in VSCode and run ```uvicorn main:app --reload```; everything should start up.

### The Backend currently can:
* Create an Account
* Find an account by username
* Login + Credential Check

To test the functions, I suggest watching [this video](https://www.youtube.com/watch?v=zzOwU41UjTM&t=878s) and skipping to the part where he's accessing the FastAPI server.
