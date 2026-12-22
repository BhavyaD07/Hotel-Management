import json
import fnmatch
from ai.llm import model
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from catalog import load_catalog
import sqlglot
from sqlglot import exp

from dbconnect import get_database_engine,get_database_dialect
from schema_discovery import discover_database_schema,format_schema_for_ai

def build_schema_context(database_name="HotelManagement"):

    schema_data = discover_database_schema(database_name)
    catalog = load_catalog()
    schema_text = format_schema_for_ai(schema_data)
    allowed_tables = []

    excluded_patterns = catalog.get("exclude_tables", [])

    only_described = catalog.get("only_described_tables", False )

    for table in schema_data["tables"]:
        table_name = table["name"]

        excluded = any(
            fnmatch.fnmatch(table_name.lower(),pattern.lower() )
            for pattern in excluded_patterns)

        if excluded:
            continue

        if only_described and table_name not in catalog["tables"]:
            continue

        allowed_tables.append(table_name)

        description = catalog["tables"].get(table_name,{}).get("description", "")
        if description:
            schema_text += (f"\nBusiness description: {table_name}: "f"{description}")

    schema_text += "\n\nBusiness relationships:\n"

    for relationship in catalog["relationships"]:
        schema_text += f"\n{relationship}"

    schema_text += "\n\nBusiness glossary:\n"

    for item in catalog["glossary"]:
        schema_text += (f"\n{item.get('term')}: "f"{item.get('meaning')}")
    return schema_text, allowed_tables

def generate_sql(question, schema, dialect="postgres"):

    prompt = f"""
You are an expert SQL query generator.
Database schema:{schema}

User question:{question}

Rules:

1. Generate exactly one SELECT query.
2. Use only the provided tables and columns.
3. Never assume table or column names.
4. Use the provided foreign-key relationships.
5. Do not generate INSERT, UPDATE, DELETE or DDL.
6. Avoid SELECT *.
7. Use correct JOIN conditions.
8. Use appropriate aggregation and GROUP BY.
9. Use the correct SQL dialect: {dialect}.
10. Return only SQL without Markdown or explanation.
"""

    response = model.invoke(prompt)

    return response.content.strip()


def validate_sql(sql, allowed_tables, dialect="postgres"):

    if not sql or not sql.strip():
        raise ValueError("SQL query cannot be empty.")

    try:
        statements = sqlglot.parse(sql,read=dialect)

    except Exception:
        raise ValueError("Invalid SQL syntax.")

    if len(statements) != 1 or statements[0] is None:
        raise ValueError("Only one SQL statement is allowed.")

    parsed = statements[0]

    if not isinstance(parsed, exp.Select):
        raise ValueError("Only SELECT queries are allowed.")

    if parsed.args.get("into") or parsed.args.get("locks"):
        raise ValueError("Unsafe SELECT operation.")

    forbidden = {
        "insert", "update", "delete",
        "create", "drop", "alter",
        "command", "truncatetable"
    }

    for node in parsed.walk():
        if node.__class__.__name__.lower() in forbidden:
            raise ValueError("Data-changing operation detected.")

    allowed = {table.lower() for table in allowed_tables}

    cte_names = {cte.alias_or_name.lower() for cte in parsed.find_all(exp.CTE)}

    for table in parsed.find_all(exp.Table):

        table_name = table.name.lower()

        if table_name in cte_names:
            continue

        if table.catalog:
            raise ValueError("Cross-database table references are not allowed.")

        if table.db:

            full_name = (f"{table.db}.{table.name}").lower()

            if full_name not in allowed:
                raise ValueError(f"Table not allowed: {full_name}")
        else:

            matches = [name for name in allowed if name.split(".")[-1] == table_name]

            if len(matches) != 1:
                raise ValueError(f"Unknown or ambiguous table: {table.name}")

    return parsed.sql(dialect=dialect)


def execute_report_sql(sql,engine,allowed_tables,dialect="postgres",max_rows=500):

    safe_sql = validate_sql(sql,allowed_tables,dialect)

    try:

        with engine.connect() as connection:

            with connection.begin():
                if dialect == "postgres":
                    connection.execute(text("SET TRANSACTION READ ONLY"))
                    connection.execute(text("SET LOCAL statement_timeout = '10s'"))

                result = connection.execute(text(safe_sql))

                columns = list(result.keys())

                rows = result.fetchmany(max_rows + 1)
                truncated = len(rows) > max_rows
                rows = rows[:max_rows]

                data = [dict(zip(columns, row)) for row in rows]

        return {
            "sql": safe_sql,
            "columns": columns,
            "rows": data,
            "total_returned": len(data),
            "truncated": truncated
        }

    except SQLAlchemyError:
        raise RuntimeError("Database query execution failed.")


def generate_text_response(question, result):
    prompt = f"""
You are a hotel management reporting assistant.

User question:{question}

Database results:{json.dumps(result, default=str)}

Instructions:

1. Explain the results in simple English.
2. Mention important numbers.
3. Do not invent information.
4. If no records are found, mention that.
5. If results are truncated, mention that only the first
   returned records are being shown.
6. Give a concise answer.
"""

    response = model.invoke(prompt)
    return response.content.strip()

def run_report(question, database_name="HotelManagement"):

    schema, allowed_tables = build_schema_context(database_name)

    dialect = get_database_dialect(database_name)

    sql = generate_sql(question,schema,dialect)

    engine = get_database_engine(database_name)

    result = execute_report_sql(sql,engine,allowed_tables,dialect)

    answer = generate_text_response(question,result)

    return {
        "question": question,
        "database": database_name,
        "generated_sql": result["sql"],
        "columns": result["columns"],
        "rows": result["rows"],
        "total_returned": result["total_returned"],
        "truncated": result["truncated"],
        "answer": answer
    }