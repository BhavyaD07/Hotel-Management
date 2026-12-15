
from langchain_core.tools import tool
from controller.room_controller import check_room_availability
from controller.customer_controller import get_by_id,create_customer,get_all
from controller.foodmenu_controller import get_food_menu
from controller.booking_controller import getby_id,create_booking,delete_booking,get_booking,checkout_booking
from model.database import SessionLocal
from model.models import Booking
from datetime import datetime
from schemas.booking import BookingCreate,CheckoutRequest
from schemas.food import FoodOrderCreate,FoodOrderUpdate
from controller.bill_controller import get_bill
from controller.foodorders_controller import create_food_order,update_order 
from ai.permissions import check_permission
from ai.context import HotelContext
from langchain.tools import ToolRuntime
from pydantic import BaseModel,Field
from typing import List
from controller.housekepeeing_controller import get_housekeeping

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
    print("user", user_type)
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
def create_booking_tool(
    customer_id: int,
    room_id: int,
    employee_id: int,
    check_in: str,
    check_out: str,
    status: str,
    runtime: ToolRuntime[HotelContext]):
    """Create a hotel room booking."""

    if not check_permission(runtime, ["customer", "admin"]):
        return {"error": "Access denied"}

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
@tool
def view_housekeeping_records(runtime: ToolRuntime[HotelContext]):
    """View all housekeeping records. Only admin users can access."""

    user_type = runtime.context.user_type

    print("HOUSEKEEPING TOOL CALLED")
    print("USER TYPE:", user_type)

    if user_type != "admin":
        return {"error": "Access denied. Admin only."}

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

class FoodOrderItemInput(BaseModel):
    menu_id: int
    quantity: int


@tool
def place_food_order(
    booking_id: int,
    meal_type: str,
    order_time: str,
    chef_charge: float,
    items: List[FoodOrderItemInput],
    runtime: ToolRuntime[HotelContext]
):
    """Place a food order for a checked-in customer."""

    user_type = runtime.context.user_type

    if user_type not in ["customer", "admin"]:
        return {"error": "Access denied"}

    db = SessionLocal()

    try:
        if chef_charge < 0:
            return {"error": "Chef charge cannot be negative"}

        order_data = FoodOrderCreate(
            booking_id=booking_id,
            meal_type=meal_type,
            order_time=datetime.strptime(
                order_time, "%Y-%m-%d %H:%M"
            ),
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


@tool
def update_food_order_tool(
    order_id: int,
    items: List[FoodOrderItemInput],
    runtime: ToolRuntime[HotelContext]
):
    """Update food items in an existing food order."""

    user_type = runtime.context.user_type

    if user_type not in ["customer", "admin"]:
        return {"error": "Access denied"}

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


@tool
def cancel_booking_tool(
    booking_id: int,
    runtime: ToolRuntime[HotelContext]
):
    """Cancel an existing hotel booking after user confirmation."""

    print("CANCEL BOOKING TOOL CALLED")
    print("BOOKING ID:", booking_id)

    user_type = runtime.context.user_type

    if user_type not in ["customer", "admin"]:
        return {"error": "Access denied"}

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

@tool
def view_all_bookings(runtime: ToolRuntime[HotelContext]):
    """View all hotel bookings. Only admins can access."""

    user_type = runtime.context.user_type

    if user_type != "admin":
        return {"error": "Access denied. Admin only."}

    db = SessionLocal()

    try:
        bookings = get_booking(db)

        if not bookings:
            return {"message": "No bookings found"}

        return [
            {
                column.name: str(getattr(booking, column.name))
                for column in booking.__table__.columns
            }
            for booking in bookings
        ]

    finally:
        db.close()

from controller.customer_controller import create_customer
from schemas.customer import CustomerCreate

@tool
def create_customer_tool(
    customer_name: str,
    phone: str,
    address: str,
    runtime: ToolRuntime[HotelContext]
):
    """Create a new hotel customer. Only admins can create customers."""

    if runtime.context.user_type != "admin":
        return {"error": "Access denied. Admin only."}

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



@tool
def view_all_customers(runtime: ToolRuntime[HotelContext]):
    """View all customer records. Only admins can access."""

    if runtime.context.user_type != "admin":
        return {"error": "Access denied. Admin only."}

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



class CheckoutToolInput(BaseModel):
    booking_id: int = Field(
        description="The booking primary key ID. Always use booking_id, never id."
    )

    check_out: str = Field(
        description="Checkout date and time in YYYY-MM-DD HH:MM format."
    )

    employee_id: int = Field(
        description="Employee ID performing checkout."
    )

    service_charge: float = Field(
        description="Service charge for checkout."
    )


@tool(args_schema=CheckoutToolInput)
def checkout_booking_tool(
    booking_id: int,
    check_out: str,
    employee_id: int,
    service_charge: float,
    runtime: ToolRuntime[HotelContext]
):
    """
    Checkout a hotel booking, generate the bill,
    and automatically create a housekeeping task.

    Always pass booking_id as the booking primary key.
    """

    if runtime.context.user_type != "admin":
        return {"error": "Access denied. Admin only."}

    db = SessionLocal()

    try:
        checkout_data = CheckoutRequest(
            check_out=datetime.strptime(
                check_out, "%Y-%m-%d %H:%M"
            ),
            employee_id=employee_id,
            service_charge=service_charge
        )

        result = checkout_booking(
            db,
            booking_id,
            checkout_data
        )

        return {
            "status": "success",
            "message": "Checkout completed successfully",
            "booking_id": result["booking_id"],
            "bill_id": result["bill_id"],
            "housekeeping_id": result["housekeeping_id"],
            "total_amount": result["total_amount"],
            "room_status": result["room_status"]
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()



from model.models import Bill, Payment
from decimal import Decimal
from sqlalchemy import select


# 1. Generate / View bill

@tool
def generate_bill_tool(
    booking_id: int,
    runtime: ToolRuntime[HotelContext]
):
    """Retrieve bill for a booking. Admin only."""

    if runtime.context.user_type != "admin":
        return {"error": "Admin access only"}

    db = SessionLocal()

    try:
        bill = db.query(Bill).filter(
            Bill.booking_id == booking_id
        ).first()

        if not bill:
            return {"error": "Bill not found. Checkout first."}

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

    finally:
        db.close()


# 2. Show unpaid bills

@tool
def pending_payments_tool(
    runtime: ToolRuntime[HotelContext]
):
    """Show all unpaid bills. Admin only."""

    if runtime.context.user_type != "admin":
        return {"error": "Access denied"}

    db = SessionLocal()

    try:
        bills = db.query(Bill).filter(
            Bill.amount_paid < Bill.total_amount
        ).all()

        return {
            "status": "success",
            "total_pending_bills": len(bills),
            "bills": [
                {
                    "bill_id": b.id,
                    "booking_id": b.booking_id,
                    "total_amount": str(b.total_amount),
                    "amount_paid": str(b.amount_paid),
                    "pending_amount": str(
                        b.total_amount - b.amount_paid
                    )
                }
                for b in bills
            ]
        }

    finally:
        db.close()


# 3. Customer pending amount

@tool
def my_pending_amount_tool(
    runtime: ToolRuntime[HotelContext]
):
    """Show logged-in customer's pending amount."""

    if runtime.context.user_type != "customer":
        return {"error": "Customer access only"}

    customer_id = runtime.context.customer_id

    if customer_id is None:
        return {"error": "Customer ID not found"}

    db = SessionLocal()

    try:
        from model.models import Booking

        bills = (
            db.query(Bill)
            .join(Booking, Bill.booking_id == Booking.id)
            .filter(
                Booking.customer_id == customer_id,
                Bill.amount_paid < Bill.total_amount
            )
            .all()
        )

        total = sum(
            (
                b.total_amount - b.amount_paid
                for b in bills
            ),
            Decimal("0")
        )

        return {
            "status": "success",
            "customer_id": customer_id,
            "total_pending_amount": str(total),
            "bills": [
                {
                    "bill_id": b.id,
                    "booking_id": b.booking_id,
                    "pending_amount": str(
                        b.total_amount - b.amount_paid
                    )
                }
                for b in bills
            ]
        }

    finally:
        db.close()


# 4. Record payment

@tool
def make_payment_tool(
    bill_id: int,
    amount: float,
    runtime: ToolRuntime[HotelContext]
):
    """Record a verified payment. Admin only."""

    if runtime.context.user_type != "admin":
        return {"error": "Admin access only"}

    db = SessionLocal()

    try:
        amount = Decimal(str(amount))

        if amount <= 0:
            return {"error": "Amount must be positive"}

        bill = db.query(Bill).filter(
            Bill.id == bill_id
        ).with_for_update().first()

        if not bill:
            return {"error": "Bill not found"}

        pending = bill.total_amount - bill.amount_paid

        if amount > pending:
            return {"error": "Amount exceeds pending balance"}

        payment = Payment(
            bill_id=bill_id,
            amount=amount,
            status="Success"
        )

        bill.amount_paid += amount

        db.add(payment)
        db.commit()
        db.refresh(payment)

        return {
            "status": "success",
            "message": "Payment recorded successfully",
            "payment_id": payment.id,
            "bill_id": bill_id,
            "amount_paid": str(amount),
            "total_paid": str(bill.amount_paid),
            "pending_amount": str(
                bill.total_amount - bill.amount_paid
            )
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()


# 5. Payment history

@tool
def payment_history_tool(
    bill_id: int,
    runtime: ToolRuntime[HotelContext]
):
    """Show payment history for a bill. Admin only."""

    if runtime.context.user_type != "admin":
        return {"error": "Access denied"}

    db = SessionLocal()

    try:
        bill = db.query(Bill).filter(
            Bill.id == bill_id
        ).first()

        if not bill:
            return {"error": "Bill not found"}

        payments = db.query(Payment).filter(
            Payment.bill_id == bill_id
        ).order_by(Payment.payment_date.desc()).all()

        return {
            "status": "success",
            "bill_id": bill_id,
            "total_amount": str(bill.total_amount),
            "amount_paid": str(bill.amount_paid),
            "pending_amount": str(
                bill.total_amount - bill.amount_paid
            ),
            "payments": [
                {
                    "payment_id": p.id,
                    "amount": str(p.amount),
                    "payment_date": str(p.payment_date),
                    "status": p.status
                }
                for p in payments
            ]
        }

    finally:
        db.close()
