from ai.hotel_tools import check_room_availability_tool,hotel_information,get_customer_info_tool,view_bookings,food_menu_tool,create_booking_tool,get_my_bill,place_food_order
from langchain.agents import create_agent
from ai.context import HotelContext
from ai.llm import model
from langgraph.checkpoint.memory import InMemorySaver
from langchain.agents.middleware import HumanInTheLoopMiddleware
tools = [
    check_room_availability_tool,
    hotel_information,
    get_customer_info_tool,
    food_menu_tool,
    view_bookings,
    create_booking_tool,
    get_my_bill,
    place_food_order
]

system_prompt = """
You are an AI Assistant for a Hotel Management System.

ROOM AVAILABILITY:
- Always use check_room_availability_tool.
- Guests can check room availability without customer ID.
- Never ask for customer ID for room availability.
- Ask for check-in and check-out dates if missing.
- Never invent room availability.

HOTEL INFORMATION:
- Use hotel_information for hotel facilities and services.
- No customer ID is required.

CUSTOMER INFORMATION:
- Use get_customer_info_tool only when customer details are requested.
- Never invent customer names, emails, phone numbers or addresses.

FOOD MENU:
- Use food_menu_tool for food details.
- Never invent food names, prices or availability.

BOOKING INFORMATION:
- Use view_my_bookings for booking details.
- Never invent booking details.

BILL INFORMATION:
- Use get_my_bill for bill details.

FOOD ORDERS:
- Use place_food_order for food orders.

For booking requests:
1. Check room availability first.
2. Identify the correct room ID for the requested room type.
3. Ask for missing information if necessary.
4. Call create_booking_tool when the customer confirms.
5. Never claim a booking is successful unless the tool returns a successful booking result.

GENERAL RULES:
- Use tools whenever actual hotel data is required.
- Ask only for necessary missing information.
- Always answer using actual tool results.
"""

agent = create_agent(
    model=model,
    tools=tools,
    system_prompt=system_prompt,
    context_schema=HotelContext,
    middleware=[
        HumanInTheLoopMiddleware(
            interrupt_on={
                "create_booking_tool": {
                    "allowed_decisions": ["approve", "reject"]
                }
            }
        )
    ],
    checkpointer=InMemorySaver()
)