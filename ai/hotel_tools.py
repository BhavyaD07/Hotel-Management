
from langchain_core.tools import tool
from controller.room_controller import check_room_availability
from controller.customer_controller import get_by_id
from controller.foodmenu_controller import get_food_menu
from controller.booking_controller import getby_id,create_booking
from model.database import SessionLocal
from model.models import Booking
from datetime import datetime
from schemas.booking import BookingCreate
from schemas.food import FoodOrderCreate
from controller.bill_controller import get_bill
from controller.foodorders_controller import create_food_order
from ai.permissions import check_permission
from ai.context import HotelContext
from langchain.tools import ToolRuntime
from pydantic import BaseModel
from typing import List

@tool
def hotel_information(runtime:ToolRuntime[HotelContext]):
    """Get general information about hotel services, facilities, check-in and check-out policies."""
    if not check_permission(
                runtime,["guest","customer","admin"]):
                return "Access Denied"
    return {
        "check_in": "12 PM",
        "check_out": "11 AM",
        "services": [
            "Room service",
            "Restaurant",
            "Housekeeping"
        ]
    }

@tool
def check_room_availability_tool(
    runtime: ToolRuntime[HotelContext],check_in: str,check_out: str):
    """Check available hotel rooms between check-in and check-out dates."""

    user_type = runtime.context.user_type
    print("bill access user", user_type)
    if user_type not in["customer", "admin","guest"]:
        return {"error": "Access denied"}

    db = SessionLocal()
    try:
        check_in_date = datetime.strptime(check_in, "%Y-%m-%d")
        check_out_date = datetime.strptime(check_out, "%Y-%m-%d")

        if check_out_date <= check_in_date:
            return {"error": "Check-out must be after check-in"}

        return check_room_availability(db, check_in_date, check_out_date)
    except ValueError:
        return {"error": "Invalid date format. Use YYYY-MM-DD"}
    finally:
        db.close()



@tool
def get_customer_info_tool(customer_id: int, runtime: ToolRuntime[HotelContext]):
    """Get customer information using customer ID."""

    user_type = runtime.context.user_type
    print("bill access user", user_type)
    if user_type not in["customer", "admin"]:
        return {"error": "Access denied"}
    db = SessionLocal()
    try:
        result = get_by_id(db, customer_id)
        if not result:
            return {"error": "Customer not found"}

        return {
            "customer_id": result.id,
            "customer_name": result.customer_name,
            "phone": result.phone,
            "address": result.address
        }
    finally:
        db.close()

@tool
def food_menu_tool(runtime: ToolRuntime[HotelContext]):
    """Get all food items from hotel food menu."""

    user_type = runtime.context.user_type
    print("bill access user", user_type)
    if user_type not in["customer", "admin","guest"]:
        return {"error": "Access denied"}
    db = SessionLocal()
    try:
        menu = get_food_menu(db)

        if not menu:
            return {"message": "No food items found."}

        return [
            {
                "food_id": item.id,
                "food_name": item.food_name,
                "food_category": item.food_category,
                "food_price": item.food_price,
                "is_available": item.is_available
            }
            for item in menu]
    finally:
        db.close()

@tool
def view_bookings(booking_id: int,runtime: ToolRuntime[HotelContext]):
    """Fetch booking details using booking ID."""

    user_type = runtime.context.user_type
    print("bill access user", user_type)
    if user_type not in["customer", "admin"]:
        return {"error": "Access denied"}

    db = SessionLocal()
    try:
        booking = getby_id(db, booking_id)

        if not booking:
            return {"error": "Booking not found"}

        return {
            "booking_id": booking.id,
            "customer_id": booking.customer_id,
            "room_id": booking.room_id,
            "employee_id": booking.employee_id,
            "check_in": str(booking.check_in),
            "check_out": str(booking.check_out),
            "status": booking.status
        }
    finally:
        db.close()
    
@tool
def create_booking_tool(customer_id: int,room_id: int,check_in: str,check_out: str,runtime: ToolRuntime[HotelContext]):
    """Create a hotel room booking."""

    if not check_permission(runtime, ["customer", "admin"]):
        return {"error": "Access denied"}

    db = SessionLocal()

    try:
        print("BOOKING TOOL EXECUTED")

        check_in_date = datetime.strptime(check_in, "%Y-%m-%d")

        check_out_date = datetime.strptime(check_out, "%Y-%m-%d")

        if check_out_date <= check_in_date:
            return {"error": "Invalid booking dates"}

        booking_data = BookingCreate(
            customer_id=customer_id,
            room_id=room_id,
            check_in=check_in_date,
            check_out=check_out_date
        )

        booking = create_booking(db, booking_data)

        print("BOOKING CREATED:", booking.id)

        return {
            "status": "success",
            "message": "Booking created successfully",
            "booking_id": booking.id,
            "customer_id": booking.customer_id,
            "room_id": booking.room_id
        }

    except Exception as e:
        db.rollback()
        print("BOOKING ERROR:", str(e))
        return {"error": str(e)}

    finally:
        db.close()
@tool
def get_my_bill(bill_id: int,runtime: ToolRuntime[HotelContext]):
    """Get bill details using bill ID."""
    user_type = runtime.context.user_type
    print("bill access user", user_type)
    if user_type not in["customer", "admin"]:
        return {"error": "Access denied"}

    db = SessionLocal()

    try:
        bill = get_bill(db, bill_id)

        if not bill:
            return {"error": "Bill not found"}

        return {
            "status": "success",
            "bill_details": {
                column.name: str(getattr(bill, column.name))
                for column in bill.__table__.columns
            } }

    finally:
        db.close()
class FoodOrderItem(BaseModel):
    food_id: int
    quantity: int

@tool
def place_food_order(
    booking_id: int,items: List[FoodOrderItem],runtime: ToolRuntime[HotelContext]):
    """Place a food order containing multiple food items."""
    if not check_permission(runtime, ["customer", "admin"]):
        return {"error": "Access denied"}

    db = SessionLocal()
    try:
        booking = db.query(Booking).filter(Booking.id == booking_id ).first()

        if not booking:
            return {"error": "Booking not found"}

        if booking.status != "check in":
            return {
                "error": "Food orders are available only for checked-in customers"
            }

        results = []

        for item in items:

            if item.quantity <= 0:
                return {"error": "Quantity must be greater than zero"}

            order_data = FoodOrderCreate(
                booking_id=booking_id,
                food_id=item.food_id,
                quantity=item.quantity)

            result = create_food_order(db, order_data)

            results.append({
                column.name: str(getattr(result, column.name))
                for column in result.__table__.columns
            })

        return {
            "status": "success",
            "message": "Food order placed successfully",
            "orders": results
        }

    except Exception as e:
        db.rollback()
        return {"status": "error", "message": str(e)}

    finally:
        db.close()



