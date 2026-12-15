
def check_permission(runtime, allowed_roles: list[str]):

    if hasattr(runtime, "context"):
        user_type = runtime.context.user_type
    else:
        user_type = runtime.user_type

    if user_type not in allowed_roles:
        return False

    return True