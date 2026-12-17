from mcp.server.fastmcp import FastMCP
from datetime import datetime

from model.database import SessionLocal
from controller.room_controller import check_room_availability
from schemas.customer import CustomerCreate
from controller.customer_controller import get_by_id,get_all,create_customer
from schemas.booking import BookingCreate,CheckoutRequest
from controller.booking_controller import getby_id,create_booking,delete_booking,checkout_booking
from controller.housekepeeing_controller import get_housekeeping
from controller.foodmenu_controller import get_food_menu
from schemas.food import FoodOrderCreate,FoodOrderUpdate
from controller.foodorders_controller import create_food_order,update_order
from model.models import Bill
from controller.bill_controller import get_bill                                                                
from pydantic import BaseModel
from typing import List
import logging
logging.basicConfig(level=logging.INFO)
logging.info("MCP Server started")
from ai.mcp_permissions import check_permission

mcp = FastMCP("Hotel Management MCP Server")

def authorize_tool(user_role:str,tool_name:str):
    if not check_permission(user_role,tool_name):
        return{"error": "Access Denied"}

@mcp.tool()
def hotel_information():
    """Get general information about hotel services, facilities, check-in and check-out policies."""
    return {
        "check_in": "12 PM",
        "check_out": "11  AM",
        "services": [
            "Room service",
            "Restaurant",
            "Housekeeping"
        ]
    }
@mcp.tool()
def check_room_availability_tool(check_in: str, check_out: str):
    """Check available hotel rooms between dates."""

    db = SessionLocal()

    try:
        check_in_date = datetime.strptime(check_in, "%Y-%m-%d")
        check_out_date = datetime.strptime(check_out, "%Y-%m-%d")

        if check_out_date <= check_in_date:
            return {"error": "Invalid dates"}

        return check_room_availability(
            db, check_in_date, check_out_date
        )

    finally:
        db.close()

@mcp.tool()
def get_customer_info_tool(customer_id: int):
    """Get customer information using customer ID."""
    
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

@mcp.tool()
def view_all_customers():
    """View all customer records. Only admins can access."""

    db = SessionLocal()

    try:
        customers = get_all(db)

        if not customers:
            return {"message": "No customers found"}

        return [
            {
                "customer_id": customer.id,
                "customer_name": customer.customer_name,
                "phone": customer.phone,
                "address": customer.address
            }
            for customer in customers
        ]

    except Exception as e:
        return {"error": str(e)}

    finally:
        db.close()

@mcp.tool()
def create_customer_tool(customer_name: str,phone: str,address: str):
    """Create a new hotel customer. Only admins can create customers."""

    db = SessionLocal()

    try:
        customer_data = CustomerCreate(
            customer_name=customer_name,
            phone=phone,
            address=address
        )

        result = create_customer(db, customer_data)

        return {
            "status": "success",
            "message": "Customer created successfully",
            "customer_id": result.id,
            "customer_name": result.customer_name,
            "phone": result.phone,
            "address": result.address
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()

@mcp.tool()
def view_bookings(booking_id: int):
    """Fetch booking details using booking ID."""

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
@mcp.tool()
def create_booking_tool(
    customer_id: int,
    room_id: int,
    employee_id: int,
    check_in: str,
    check_out: str,
    status: str):
    """Create a hotel room booking."""
    db = SessionLocal()

    try:
        check_in_date = datetime.strptime(check_in, "%Y-%m-%d")
        check_out_date = datetime.strptime(check_out, "%Y-%m-%d")

        if check_out_date <= check_in_date:
            return {"error": "Invalid booking dates"}

        booking_data = BookingCreate(
            customer_id=customer_id,
            room_id=room_id,
            employee_id=employee_id,
            check_in=check_in_date,
            check_out=check_out_date,
            status=status
        )

        booking = create_booking(db, booking_data)

        return {
            "status": "success",
            "message": "Booking created successfully",
            "booking_id": booking.id,
            "customer_id": booking.customer_id,
            "room_id": booking.room_id,
            "employee_id": booking.employee_id,
            "status": booking.status
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()

@mcp.tool()
def cancel_booking_tool(booking_id: int):
    """Cancel an existing hotel booking after user confirmation."""

    print("CANCEL BOOKING TOOL CALLED")
    print("BOOKING ID:", booking_id)

    db = SessionLocal()

    try:
        booking = getby_id(db, booking_id)

        if not booking:
            return {"error": "Booking not found"}

        if booking.status == "Cancelled":
            return {"error": "Booking is already cancelled"}

        delete_booking(db, booking_id)

        return {
            "status": "success",
            "message": "Booking cancelled successfully",
            "booking_id": booking_id
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()


@mcp.tool()
def checkout_booking_tool(
    booking_id: int,
    checkout_time: str,
    employee_id: int,
    service_charge: float):
    """Checkout a booking, generate its bill, and create housekeeping task. Admin only."""


    db = SessionLocal()

    try:
  
        checkout_data = CheckoutRequest(
            check_out=datetime.fromisoformat(checkout_time),
            employee_id=employee_id,
            service_charge=service_charge)

        checkout_result = checkout_booking( db=db,booking_id=booking_id,data=checkout_data)

        bill = db.query(Bill).filter(Bill.booking_id == booking_id).first()

        if not bill:
            raise Exception("Checkout completed but bill not found")

        return {
            "status": "success",
            "message": "Checkout completed and bill generated successfully",

            "checkout": {
                "booking_id": checkout_result["booking_id"],
                "number_of_days": checkout_result["number_of_days"],
                "room_price": str(checkout_result["room_price"]),
                "room_charge": str(checkout_result["room_charge"]),
                "employee": checkout_result["employee"],
                "room_status": checkout_result["room_status"]
            },

            "bill": {
                "bill_id": bill.id,
                "booking_id": bill.booking_id,
                "room_charge": str(bill.room_charge),
                "food_charge": str(bill.food_charge),
                "service_charge": str(bill.service_charge),
                "chef_charge": str(bill.chef_charge),
                "total_amount": str(bill.total_amount),
                "amount_paid": str(bill.amount_paid),
                "pending_amount": str(
                    bill.total_amount - bill.amount_paid
                )
            }
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()

@mcp.tool()
def view_housekeeping_records():
    """View all housekeeping records. Only admin users can access."""

    db = SessionLocal()

    try:
        records = get_housekeeping(db)

        if not records:
            return {"message": "No housekeeping records found."}

        return [
            {
                column.name: str(getattr(record, column.name))
                for column in record.__table__.columns
            }
            for record in records
        ]

    except Exception as e:
        return {
            "error": str(e)
        }

    finally:
        db.close()

@mcp.tool()
def food_menu_tool():
    """Get all food items from hotel food menu."""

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
                "food_price": float(item.food_price),
                "is_available": item.is_available
            }
            for item in menu
        ]

    finally:
        db.close()


class FoodOrderItemInput(BaseModel):
    menu_id: int
    quantity: int
@mcp.tool()
def place_food_order(
    booking_id: int,
    meal_type: str,
    order_time: str,
    chef_charge: float,
    items: List[FoodOrderItemInput]):
    """Place a food order for a checked-in customer."""
    db = SessionLocal()

    try:
        if chef_charge < 0:
            return {"error": "Chef charge cannot be negative"}

        order_data = FoodOrderCreate(
            booking_id=booking_id,
            meal_type=meal_type,
            order_time=datetime.strptime(order_time, "%Y-%m-%d %H:%M" ),
            chef_charge=chef_charge,
            items=[
                {
                    "menu_id": item.menu_id,
                    "quantity": item.quantity
                }
                for item in items
            ]
        )

        result = create_food_order(db, order_data)

        return {
            "status": "success",
            "message": "Food order placed successfully",
            "order_id": result.id,
            "booking_id": result.booking_id,
            "meal_type": result.meal_type,
            "order_time": str(result.order_time),
            "chef_charge": str(result.chef_charge),
            "total_amount": str(result.total_amount)
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()


@mcp.tool()
def update_food_order_tool(
    order_id: int,
    items: List[FoodOrderItemInput]):
    """Update food items in an existing food order."""

    db = SessionLocal()

    try:
        order_data = FoodOrderUpdate(
            items=[
                {
                    "menu_id": item.menu_id,
                    "quantity": item.quantity
                }
                for item in items
            ])

        result = update_order(db, order_id, order_data)

        return {
            "status": "success",
            "message": "Food order updated successfully",
            "order_id": result.id,
            "total_amount": str(result.total_amount)
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()


@mcp.tool()
def generate_bill_tool(booking_id: int):
    """Retrieve the generated bill for a booking. Admin only."""

    db = SessionLocal()

    try:
        
        bill = db.query(Bill).filter(Bill.booking_id == booking_id).first()

        if not bill:
            return {
                "status": "error",
                "message": "Bill not found. Checkout first."
            }

        return {
            "status": "success",
            "bill_id": bill.id,
            "booking_id": bill.booking_id,
            "room_charge": str(bill.room_charge),
            "food_charge": str(bill.food_charge),
            "service_charge": str(bill.service_charge),
            "chef_charge": str(bill.chef_charge),
            "total_amount": str(bill.total_amount),
            "amount_paid": str(bill.amount_paid),
            "pending_amount": str(
                bill.total_amount - bill.amount_paid
            )
        }

    except Exception as e:
        return {"error": str(e)}

    finally:
        db.close()


@mcp.tool()
def get_my_bill(bill_id: int):
    """Get bill details using bill ID."""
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




if __name__ == "__main__":
    mcp.run(transport="stdio")