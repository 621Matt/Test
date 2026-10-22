# How To Test Backend (as of 9/26)

### Command Line (pip) Installs
* FastAPI
* uvicorn
* SQLAlchemy
* Pydantic
* PyMySQL
* PyJWT
* Requests

```
pip install fastapi uvicorn sqlalchemy pydantic pymysql PyJWT requests
```

# VSCode Steps

After you've installed everything, simply launch a terminal in VSCode and run ```uvicorn main:app --reload```; everything should start up.

### The Backend currently can:
* Create an Account
* Find an account by username
* Login + Credential Check
* Import Canvas calendar events from an HTTPS Calendar Feed (ICS) URL. Sign in, open the Calendar page, choose **Import Canvas Calendar**, then paste the Calendar Feed URL found in Canvas under Calendar.

To test the functions, I suggest watching [this video](https://www.youtube.com/watch?v=zzOwU41UjTM&t=878s) and skipping to the part where he's accessing the FastAPI server.
