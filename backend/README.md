# How To Test Backend (as of 9/17)

### Reminder: 
I have yet to add a command for the "pycache" folders, so in the meantime, make sure to delete them and do not commit them; otherwise, changes you make can be disregarded and will not be noticed by FastAPI during testing.

### Required to Install
* SQL WorkBench Application & Server [(latest ver)](https://dev.mysql.com/downloads/installer/)
### Command Line (pip) Installs
* FastAPI
* uvicorn
* SQLAlchemy
* Pydantic
* PyMySQL
* python-dotenv

```
pip install fastapi uvicorn sqlalchemy pydantic pymysql python-dotenv
```

### Note:
_Upon installing SQL Workbench, set up a localhost server. This is what the backend will connect to_

### Additionally:
Copy `.env.example` (in the project root) to a new file named `.env`, then fill in the settings for YOUR SQL Server:
```
DB_USER=root
DB_PASSWORD=your_mysql_password_here
DB_HOST=localhost
DB_PORT=3306
DB_NAME=nineratlas
```
**Don't put your password in database.py — it reads these values from `.env`, which git ignores so your password never gets committed. Without a correct `.env`, the backend will not connect.**

The `nineratlas` database must exist before starting the backend (`CREATE DATABASE nineratlas;`). The tables are created automatically on startup.

# VSCode Steps

After you've installed everything, simply launch a terminal in VSCode and run ```uvicorn main:app --reload```; everything should start up.

> MAKE SURE YOU HAVE THE SQL SERVER AND FASTAPI SERVER RUNNING BEFORE TESTING THE FUNCTIONS!!

### The Backend currently can:
* Create an Account
* Find an account by username
* Login + Credential Check

To test the functions, I suggest watching [this video](https://www.youtube.com/watch?v=zzOwU41UjTM&t=878s) and skipping to the part where he's accessing the FastAPI server.
