from ai_sql_service import execute_report_sql

sql = """
SELECT COUNT(*) AS total_bookings
FROM bookings
"""

result = execute_report_sql(sql)

print(result)