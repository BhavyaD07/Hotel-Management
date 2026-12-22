
from ai.llm import model
import sqlglot
from sqlglot import exp
from sqlalchemy import text
from model.database import engine
from sqlalchemy import inspect
from model.database import engine
import json

def generate_sql(question: str, schema: str) -> str:
    prompt = f"""
You are an expert query generator for a hotel management system.
Database schema:{schema}
Generate exactly one PostgreSQL SELECT query.
2. Use only the tables and columns provided in the schema.
3. Never assume column names or relationships.
4. Use foreign keys to determine JOIN conditions.
5. Do not use unnecessary joins.
6. Use appropriate JOIN types based on the question.
7. Use COUNT, SUM, AVG and GROUP BY correctly.
8. Handle NULL values using IS NULL or IS NOT NULL.
9. For date-based questions, use appropriate PostgreSQL date filters.
10. Do not confuse booking dates with check-in or check-out dates.
11. Do not return unrelated records.
12. Do not use INSERT, UPDATE, DELETE, DROP, ALTER,CREATE or TRUNCATE.
13. Avoid SELECT *; select only relevant columns.
14. Use DISTINCT when necessary to avoid duplicate records.
15. Return only SQL without Markdown or explanations.
user question:{question}

"""
    response = model.invoke(prompt)
    return response.content.strip()

allowedtables = [
    "customers",
    "rooms",
    "bookings",
    "employees",
    "food_menu",
    "food_order",
    "food_order_item",
    "house_keeping",
    "bills"]


def get_database_schema():
    inspector = inspect(engine)
    existing_tables = inspector.get_table_names()
    schema_details = []
    for table in allowedtables:
        if table not in existing_tables:
            continue
        columns = inspector.get_columns(table)
        column_details = []
        for column in columns:
            column_details.append(f"{column['name']} ({column['type']})" )
        schema_details.append(f"Table: {table}\n" f"Columns: {', '.join(column_details)}")
        foreign_keys = inspector.get_foreign_keys(table)
        for fk in foreign_keys:
            schema_details.append(
                f"Foreign key: {table}.{fk['constrained_columns']} "
                f"references {fk['referred_table']}."
                f"{fk['referred_columns']}")
            
    if not schema_details:
        raise RuntimeError("allowed database tables were not found.")
    return "\n\n".join(schema_details)

def validate_sql(sql: str) -> str:
    """Validate AI-generated sql before postgresql execution."""
    if not sql or not sql.strip():
        raise ValueError("SQL query cannot be empty.")
    try:
        statements = sqlglot.parse(sql, read="postgres")
    except Exception:
        raise ValueError("Invalid PostgreSQL SQL syntax.")
    if len(statements) != 1 or statements[0] is None:
        raise ValueError("Only one SQL statement is allowed.")

    parsed = statements[0]

    if not isinstance(parsed, exp.Select):
        raise ValueError("Only SELECT queries are allowed.")
    
    allowed_tables = {table.lower() for table in allowedtables}
    for table in parsed.find_all(exp.Table):
        if table.name.lower() not in allowed_tables:
            raise ValueError(f"Table not allowed: {table.name}")

        if table.db or table.catalog:
            raise ValueError("Schema-qualified table references are not allowed.")
    if parsed.args.get("into"):
        raise ValueError("SELECT INTO is not allowed.")
    return parsed.sql(dialect="postgres")

def execute_report_sql(sql: str):
    safe_sql = validate_sql(sql)
    with engine.connect() as connection:
        connection.execute(text("SET TRANSACTION READ ONLY"))
        connection.execute(text("SET LOCAL STATEMENT_TIMEOUT = '10s'"))
        result = connection.execute(text(safe_sql))
        columns = list(result.keys())
        rows = result
        data = [dict(zip(columns, row))for row in rows]

    return {
        "columns": columns,
        "rows": data,
        "total_returned": len(data)}

def generate_text_response(question: str, result: dict):

    prompt = f"""
    You are a hotel management reporting assistant.

    User question:
    {question}

    Database results:
    {json.dumps(result, default=str)}

    Instructions:
    1. Explain the results in simple English.
    2. Mention important numbers.
    3. Do not invent information.
    4. If no records are found, mention that.
    5. Give a concise answer.
    """

    response = model.invoke(prompt)

    return response.content.strip()
