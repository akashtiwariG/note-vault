
from fastapi import FastAPI 
from app.config import settings 
from app.database import SessionDep 
from sqlalchemy import text 
from app.routers import notes,auth,users

app = FastAPI(title=settings.app_name, debug=settings.debug) 
app.include_router(notes.router)
app.include_router(auth.router)
app.include_router(users.router)

@app.get("/")
def root(): 
    return  {"message": f"Welcome to {settings.app_name}!!"} 

@app.get("/health") 
def health(): 
    return {"status" : "OK"} 

@app.get("/health/db") 
def health_db(db:SessionDep): 
    res = db.execute(text("SELECT VERSION()")) 
    mysql_version = res.scalar() 
    return {"database": "OK", "mysql_version": mysql_version}