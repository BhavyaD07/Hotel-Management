from apscheduler.schedulers.background import BackgroundScheduler
from contextlib import asynccontextmanager
from fastapi import FastAPI,Depends,HTTPException,Request
from model.database import engine, Base
from controller.scheduler_controller import delete_old_bookings
from auth import get_current_user
from pydantic import BaseModel
from schemas.room import RoomAvailabilityRequest
from controller.room_controller import check_room_availability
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
from ai.llm import model
from sqlalchemy.orm import Session
from model.database import get_db
from langgraph.types import Command
import os
#from fastapi.security import APIKeyHeader
import secrets
from fastapi import Security
from dotenv import load_dotenv
from ai.ai_agent import create_hotel_agent
from ai.context import HotelContext
from ai.permissions import check_permission
from typing import Literal
from ai_sql_service import generate_sql, get_database_schema
from pydantic import BaseModel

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
    app.state.hotel_agents = {}
    for role in ["guest", "customer", "admin"]:
        app.state.hotel_agents[role] = await create_hotel_agent(role)
    yield
    scheduler.shutdown()

app = FastAPI(lifespan=lifespan)
hotel_agent = create_hotel_agent
app.add_middleware(
    JwtAuthMiddleware,
    secret_key=SECRET_KEY,
    algorithms=["HS256"],
    public_paths=[
        "/login",
        "/register",
        "/docs",
        "/openapi.json",
        "/ai/ask","/ai-report"])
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

class AIQuestion(BaseModel):
    question: str = ""
    user_type: Literal["guest", "customer", "admin"]
    decision: str | None = None
    thread_id: str
from fastapi import HTTPException



@app.post("/ai/ask")
async def ask_hotel_ai(data: AIQuestion):
    try:
        user_role = data.user_type
        if user_role not in ["guest", "customer", "admin"]:
            raise HTTPException(status_code=403,detail="Invalid user role")
        hotel_agent = app.state.hotel_agents[user_role]
        runtime_context = HotelContext(user_type=user_role)
        if not data.thread_id:
            raise HTTPException(status_code=400,detail="thread_id is required" )
        runtime_context = HotelContext(user_type=user_role )
        config = {
            "configurable": {
                "thread_id": data.thread_id
            }
        }
        if data.decision:

            if data.decision not in ["approve", "reject"]:
                raise HTTPException(status_code=400,detail="Invalid approval decision")
            if user_role != "admin":
                raise HTTPException(status_code=403,detail="Only admins can approve bookings")

            response = await hotel_agent.ainvoke(
                Command(
                    resume={
                        "decisions": [
                            {"type": data.decision}
                        ]
                    }
                ),
                config=config,
                context=runtime_context
            )

        else:
            question = data.question.strip()

            if not question:
                raise HTTPException(
                    status_code=400,
                    detail="Question cannot be empty"
                )

            response = await hotel_agent.ainvoke(
                {
                    "messages": [
                        {
                            "role": "user",
                            "content": question
                        }
                    ]
                },
                config=config,
                context=runtime_context
            )
        if response.get("__interrupt__"):

            return {
                "status": "pending_approval",
                "message": "Booking requires human approval.",
                "thread_id": data.thread_id,
                "approval_details": str(
                    response["__interrupt__"]
                )
            }
        return {
            "status": "success",
            "answer": response["messages"][-1].content,
            "thread_id": data.thread_id
        }

    except Exception as e:
        raise HTTPException( status_code=502,detail="str(e)")

@app.post("/ai/rooms/availability")
def ai_room_availability(data: RoomAvailabilityRequest,db: Session = Depends(get_db),user=Depends(get_current_user)):
    try:
        result = check_room_availability(db,data.check_in,data.check_out)

        available_rooms = result["available_rooms"]
        room_count = len(available_rooms)

        prompt = f"""
        You are a hotel management AI assistant.

        Actual available room count: {room_count}

        Available room details:
        {available_rooms}

        Tell the customer how many rooms are available.
        Include room types and prices. """
        response = model.invoke(prompt)

        return {
            "available_room_count": room_count,
            "available_rooms": available_rooms,
            "ai_answer": response.content }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(status_code=502,detail="Unable to retrieve room availability")
from model.models import User
from ai_sql_service import (generate_sql,get_database_schema,execute_report_sql,generate_text_response)

# class AIReportRequest(BaseModel):
#     question: str
# @app.post("/ai-reports/generate")
# def generate_ai_report(request: AIReportRequest):
#     question = request.question.strip()
#     if not question:
#         raise HTTPException(status_code=400,detail="enter question.")
#     try:
#         schema = get_database_schema()
#         sql = generate_sql(question=question,schema=schema)

#         report_data = execute_report_sql(sql)
#         text_response = generate_text_response(question, report_data)
#         return {
#             "success": True,
#         "question": question,
#         "generated_sql": sql,
#         "columns": report_data["columns"],
#         "rows": report_data["rows"],
#         "total_returned": report_data["total_returned"],
#         "text_response" : text_response}
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=f"AI report generation failed: {str(e)}" )
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
from reporter import run_report

class AIReportRequest(BaseModel):
    question: str

@app.post("/ai-reporter")
def ai_reporter(data: AIReportRequest):

    try:
        question = data.question.strip()
        database_name = data.database

        if not question:
            raise HTTPException(status_code=400,detail="Please provide a question.")

        if database_name not in ("HotelManagement", "external"):
            raise HTTPException(status_code=400,detail="Database not found.")

        report = run_report(question=question, database_name=database_name)

        return {
            "success": True,
            "report": report
        }

    except HTTPException:
        raise
    except Exception:
        logger.exception("AI report generation failed")
        raise HTTPException(status_code=500,detail="Unable to generate the report. Check your database configuration.")

    