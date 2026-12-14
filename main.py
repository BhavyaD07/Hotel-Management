from apscheduler.schedulers.background import BackgroundScheduler
from contextlib import asynccontextmanager
from fastapi import FastAPI,Depends,HTTPException,Request
from model.database import engine, Base
from controller.scheduler_controller import delete_old_bookings
from auth import get_current_user

from view import customer_routes
from view import room_routes
from view import booking_routes
from view import employee_routes
from view import housekeeping_routes
from view import foodmenu_routes
from view import foodorder_routes 
from view import foororderitems_routes 
from view import bill_routes 
from view import auth_routes
import time
from auth import SECRET_KEY
from fastapi_auth_middlewares import JwtAuthMiddleware
from auth import ALGORITHM


import os
#from fastapi.security import APIKeyHeader
import secrets
from fastapi import Security
from dotenv import load_dotenv

load_dotenv()
# API_KEY= os.getenv("API_KEY")
# api_key_header= APIKeyHeader(name="x-api-key",auto_error=False)

# def verify_api_key(api_key: str = Security(api_key_header)):

#     if not api_key:
#         raise HTTPException(status_code=401,detail="api key is missing")

#     if not secrets.compare_digest(api_key,API_KEY):
#         raise HTTPException(status_code=403,detail="invalid api key")

#     return api_key

    
scheduler = BackgroundScheduler()
scheduler.add_job(delete_old_bookings,"interval",hours=1,id="delete_old_bookings")

@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    JwtAuthMiddleware,
    secret_key=SECRET_KEY,
    algorithms=["HS256"],
    public_paths=[
        "/login",
        "/register",
        "/docs",
        "/openapi.json"])
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.perf_counter()
    response = await call_next(request)
    end_time = time.perf_counter()
    process_time= end_time - start_time
    response.headers["Process-time"]  = str(process_time)
    return response

@app.get("/")
def home():
    return {"Welcome to Customer API"}


app.include_router(auth_routes.router)
app.include_router(customer_routes.router)
app.include_router(room_routes.router)
app.include_router(booking_routes.router)
app.include_router(employee_routes.router)
app.include_router(housekeeping_routes.router)
app.include_router(foodmenu_routes.router)
app.include_router(foodorder_routes.router)
app.include_router(foororderitems_routes.router)
app.include_router(bill_routes.router)