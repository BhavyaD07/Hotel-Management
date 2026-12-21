
from ai.llm import model
import sqlglot
from sqlglot import exp
from sqlalchemy import text
from model.database import engine

def generate_sql(question: str, schema: str) -> str:
    prompt = f"""
You are an expert query generator for a hotel management system.

Database schema:
{schema}

Rules:
1. Generate only PostgreSQL SELECT queries.
2. Never generate INSERT, UPDATE, DELETE, DROP,ALTER, CREATE or TRUNCATE statements.
3. Use only tables and columns in the supplied schema.
4. Do not invent table or column names.
5. Return only the SQL query.
6. Do not include Markdown code fences or explanations.
User question:
{question}
"""

    response = model.invoke(prompt)

    return response.content.strip()

from sqlalchemy import inspect
from model.database import engine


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
        raise RuntimeError("No allowed database tables were found.")

    return "\n\n".join(schema_details)

def validate_sql(sql: str) -> str:
    """Validate AI-generated SQL before PostgreSQL execution."""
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
            raise ValueError(
                f"Table not allowed: {table.name}"
            )

        if table.db or table.catalog:
            raise ValueError("Schema-qualified table references are not allowed.")
    if parsed.args.get("into"):
        raise ValueError("SELECT INTO is not allowed.")
    if parsed.args.get("locks"):
        raise ValueError("Locking queries are not allowed.")

    return parsed.sql(dialect="postgres")

def execute_report_sql(sql: str):
    safe_sql = validate_sql(sql)

    with engine.connect() as connection:

        connection.execute(text("SET TRANSACTION READ ONLY"))

        connection.execute(
            text("SET LOCAL statement_timeout = '10s'"))

        result = connection.execute(text(safe_sql))

        columns = list(result.keys())
        rows = result.fetchmany(500)
        data = [dict(zip(columns, row))for row in rows]

    return {
        "columns": columns,
        "rows": data,
        "total_returned": len(data)}





