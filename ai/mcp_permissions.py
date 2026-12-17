role_permissions = {
    "guest" : [
        "hotel_information",
        "check_room_availability_tool",
        "food_menu_tool"
    ],
    "customer":[
        "hotel_information",
        "check_room_availability_tool",
        "get_customer_info_tool",
        "cancel_booking_tool",
        "food_menu_tool",
        "place_food_order_tool",
        "get_my_bill"

    ],
    "admin":["*"]
}

def check_permission(user_role: str, tool_name: str):
    allowed_tools = role_permissions.get(user_role, [])

    return "*" in allowed_tools or tool_name in allowed_tools


def filter_tools_by_role(tools, user_role: str):
    return [
        tool for tool in tools
        if check_permission(user_role, tool.name)]