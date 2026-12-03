from apscheduler.schedulers.background import BackgroundScheduler
from contextlib import asynccontextmanager
from fastapi import FastAPI
from model.database import engine, Base
from controller.scheduler_controller import delete_old_bookings

from view import customer_routes
from view import room_routes
from view import booking_routes
from view import employee_routes
from view import housekeeping_routes 
from view import foodmenu_routes
from view import foodorder_routes 
from view import foororderitems_routes 
from view import bill_routes 


scheduler = BackgroundScheduler()
scheduler.add_job(delete_old_bookings,"interval",hours=1,id="delete_old_bookings")

@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.start()
    yield
    scheduler.shutdown()

app = FastAPI(lifespan=lifespan)


@app.get("/")
def home():
    return {"Welcome to Customer API"}

app.include_router(customer_routes.router)
app.include_router(room_routes.router)
app.include_router(booking_routes.router)
app.include_router(employee_routes.router)
app.include_router(housekeeping_routes.router)
app.include_router(foodmenu_routes.router)
app.include_router(foodorder_routes.router)
app.include_router(foororderitems_routes.router)
app.include_router(bill_routes.router)
