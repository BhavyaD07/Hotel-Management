
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

BASE_DIR = Path(__file__).resolve().parent

PYTHON_PATH = BASE_DIR / "venv" / "Scripts" / "python.exe"

SERVER_PATH = BASE_DIR / "mcp_server.py"

server_params = StdioServerParameters(
    command=str(PYTHON_PATH),
    args=["-u", str(SERVER_PATH)],cwd=str(BASE_DIR))

print("Python:", PYTHON_PATH)
print("Server:", SERVER_PATH)


async def main():

    async with stdio_client(server_params) as (read, write):

        async with ClientSession(read, write) as session:

            print("Initializing MCP connection...")

            await session.initialize()

            print("Connected successfully!")

            tools = await session.list_tools()

            print("\nAvailable MCP Tools:")

            for tool in tools.tools:
                print(tool.name)

            hotel_information_result = await session.call_tool("hotel_information",arguments={})
            food_menu_result = await session.call_tool("food_menu_tool",arguments={})
            check_available_rooms_result = await session.call_tool("check_room_availability_mcp",arguments={})
            get_customer_info_result = await session.call_tool("get_customer_info_tool",arguments={})
            view_all_customers_result = await session.call_tool("view_all_customers",arguments={})
            create_customer_result = await session.call_tool("create_customer_tool",arguments={})
            get_bookings_byid_result = await session.call_tool("getby_id",arguments={})
            create_bookings_result = await session.call_tool("create_booking_tool",arguments={})
            view_bookings_result = await session.call_tool("view_bookings",arguments={})
            view_housekeeping_result = await session.call_tool("view_housekeeping_records",arguments={})
            place_food_order_result = await session.call_tool("place_food_order",arguments={})
            update_food_order_result = await session.call_tool("update_food_order_tool",arguments={})
            cancel_booking_result = await session.call_tool("cancel_booking_tool",arguments={})
            check_out_booking_result = await session.call_tool("check_out_booking_tool",arguments={})
            generate_bill_result = await session.call_tool("generate_bill_tool",arguments={})
            get_my_bill_result = await session.call_tool("get_my_bill",arguments={})


            print(food_menu_result)
            print(check_available_rooms_result)
            print(hotel_information_result)
            print(get_customer_info_result)
            print(view_all_customers_result)
            print(create_customer_result)
            print(view_bookings_result)
            print(get_bookings_byid_result)
            print(create_bookings_result)
            print(view_housekeeping_result)
            print(place_food_order_result)
            print(update_food_order_result)
            print(cancel_booking_result)
            print(check_out_booking_result)
            print(generate_bill_result)
            print(get_my_bill_result)


if __name__ == "__main__":
    asyncio.run(main())
