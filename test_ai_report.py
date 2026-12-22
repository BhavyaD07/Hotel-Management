# from ai_sql_service import execute_report_sql

# sql = """
# SELECT COUNT(*) AS total_bookings
# FROM bookings
# """
# result = execute_report_sql(sql)

# from dbconnect import get_database_engine

# database_name = "HotelManagement"

# try:
#     engine = get_database_engine(database_name)

#     with engine.connect() as connection:
#         print("Database connected successfully!")

# except Exception as e:
#     print("Database connection failed:", e)
from reporter import run_report

try:
    result = run_report(
        question="show hotel total revenue",
        database_name="HotelManagement"
    )

    print("\nAI REPORT:")
    print(result)

except Exception as e:
    print("\nERROR:", str(e))
    raise