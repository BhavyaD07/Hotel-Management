from sqlalchemy import (Column, Integer, String, ForeignKey,DateTime, Numeric, Boolean)
from sqlalchemy.orm import relationship
from model.database import Base


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    customer_name = Column(String, nullable=False)
    phone = Column(String)
    address = Column(String)

    booking = relationship("Booking", back_populates="customer")


class Room(Base):
    __tablename__ = "rooms"

    id = Column(Integer, primary_key=True, index=True)
    room_number = Column(Integer,unique=True, nullable=False)
    room_type = Column(String, nullable=False)
    status = Column(String, nullable=False)
    room_price = Column(Numeric(10, 2), nullable=False)

    booking = relationship("Booking", back_populates="room")
    housekeeping_tasks = relationship("HouseKeeping", back_populates="room")


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    room_id = Column(Integer, ForeignKey("rooms.id"))
    employee_id = Column(Integer, ForeignKey("employees.id"))
    check_in = Column(DateTime, nullable=False)
    check_out = Column(DateTime, nullable=False)
    status = Column(String, nullable=False)

    customer = relationship("Customer", back_populates="booking")
    room = relationship("Room", back_populates="booking")
    employee = relationship("Employee", back_populates="booking")

    food_orders = relationship("FoodOrder", back_populates="booking")
    housekeeping_tasks = relationship( "HouseKeeping", back_populates="booking")
    bills = relationship("Bill", back_populates="booking")


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    employee_name = Column(String, nullable=False)

    booking = relationship("Booking", back_populates="employee")
    housekeeping_tasks = relationship("HouseKeeping", back_populates="employee")


class FoodMenu(Base):
    __tablename__ = "food_menu"

    id = Column(Integer, primary_key=True, index=True)
    food_name = Column(String, nullable=False)
    food_category = Column(String, nullable=False)
    food_price = Column(Numeric(10, 2), nullable=False)
    is_available = Column(Boolean, default=True)

    order_items = relationship("FoodOrderItem", back_populates="food_menu")


class FoodOrder(Base):
    __tablename__ = "food_order"

    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(Integer, ForeignKey("bookings.id"))
    meal_type = Column(String)
    order_time = Column(DateTime, nullable=False)
    chef_charge = Column(Numeric(10, 2))
    total_amount =Column(Numeric(10,2))

    booking = relationship("Booking", back_populates="food_orders")
    items = relationship("FoodOrderItem", back_populates="food_order" )


class FoodOrderItem(Base):
    __tablename__ = "food_order_item"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("food_order.id"))
    menu_id = Column(Integer, ForeignKey("food_menu.id"))
    unit_price = Column(Numeric(10, 2))
    quantity = Column(Integer)

    food_order = relationship("FoodOrder", back_populates="items")
    food_menu = relationship("FoodMenu", back_populates="order_items")


class HouseKeeping(Base):
    __tablename__ = "house_keeping"

    id = Column(Integer, primary_key=True, index=True)
    room_id = Column(Integer, ForeignKey("rooms.id"))
    booking_id = Column(Integer, ForeignKey("bookings.id"))
    employee_id = Column(Integer, ForeignKey("employees.id"))
    service_charge = Column(Numeric(10, 2))
    status = Column(String)
    cleaning_started_at = Column(DateTime)
    cleaning_completed_at = Column(DateTime)

    room = relationship("Room", back_populates="housekeeping_tasks")
    booking = relationship("Booking", back_populates="housekeeping_tasks")
    employee = relationship("Employee", back_populates="housekeeping_tasks")


class Bill(Base):
    __tablename__ = "bills"

    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(Integer, ForeignKey("bookings.id"))
    room_charge = Column(Numeric(10, 2), nullable=False)
    food_charge = Column(Numeric(10, 2), nullable=False)
    chef_charge = Column(Numeric(10, 2), nullable=False)
    service_charge = Column(Numeric(10, 2), nullable=False)
    total_amount = Column(Numeric(10, 2), nullable=False)
    amount_paid = Column(Numeric(10,2), nullable=False)

    booking = relationship("Booking", back_populates="bills")

class User(Base):

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="customer")