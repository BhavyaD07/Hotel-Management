import json
import fnmatch
import logging

from ai.llm import model
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from catalog import load_catalog

import sqlglot
from sqlglot import exp

from dbconnect import (get_database_engine,get_database_dialect,get_database_name)

from schema_discovery import (discover_database_schema,format_schema_for_ai)
logger = logging.getLogger(__name__)


def build_schema_context():

    database_name = get_database_name()

    schema_data = discover_database_schema()
    catalog = load_catalog()
    schema_text = format_schema_for_ai(schema_data)
    allowed_tables = []
    excluded_patterns = catalog.get("exclude_tables", [])

    only_described = catalog.get("only_described_tables", False)
    catalog_tables = catalog.get("tables", {})
    for table in schema_data["tables"]:
        table_name = table["name"]

        excluded = any(fnmatch.fnmatch(table_name.lower(),pattern.lower())
            for pattern in excluded_patterns )

        if excluded:
            continue
        if only_described and table_name not in catalog_tables:
            continue
        allowed_tables.append(table_name)

        description = catalog_tables.get(table_name, {}).get("description", "")

        if description:
            schema_text += (f"{table_name}: {description}")

    schema_text += "\n\nBusiness relationships:\n"

    for relationship in catalog.get("relationships", []):
        schema_text += f"\n{relationship}"

    schema_text += "\n\nBusiness glossary:\n"

    for item in catalog.get("glossary", []):

        schema_text += (f"\n{item.get('term')}: "f"{item.get('meaning')}")

    return schema_text, allowed_tables



def generate_sql(question,schema,dialect="postgres"):
    prompt = f"""
You are an expert SQL query generator for a hotel management system.
DATABASE SCHEMA:{schema}

USER QUESTION:{question}

RULES:
1. Generate exactly one SELECT query.
2. Use only the provided tables and columns.
3. Never assume table or column names.
4. Use the provided foreign-key relationships.
5. Never generate INSERT, UPDATE, DELETE or DDL.
6. void SELECT *.
7. use correct JOIN conditions.
8. Use appropriate aggregation and GROUP BY.
9. Use the correct SQL dialect: {dialect}.
"""

    response = model.invoke(prompt)

    sql = response.content.strip()

    sql = sql.replace("```sql", "").replace("```", "").strip()
    return sql


def validate_sql(sql,allowed_tables,dialect="postgres"):

    if not sql or not sql.strip():
        raise ValueError("sql query cannot be empty.")
    try:
        statements = sqlglot.parse(sql,read=dialect)
    except Exception as e:
        raise ValueError(f"invalid SQL syntax: {e}")

    if len(statements) != 1 or statements[0] is None:
        raise ValueError("Only one SQL statement is allowed.")

    parsed = statements[0]

    if not isinstance(parsed, exp.Select):
        raise ValueError("only SELECT queries are allowed.")

    if parsed.args.get("into") or parsed.args.get("locks"):
        raise ValueError("Unsafe SELECT operation.")

    forbidden = {
        "insert",
        "update",
        "delete",
        "create",
        "drop",
        "alter",
        "command",
        "truncatetable"}

    for node in parsed.walk():

        if node.__class__.__name__.lower() in forbidden:
            raise ValueError("data changed .")

    allowed = {table.lower()for table in allowed_tables}

    cte_names = {cte.alias_or_name.lower() for cte in parsed.find_all(exp.CTE)}

    for table in parsed.find_all(exp.Table):
        table_name = table.name.lower()
        if table_name in cte_names:
            continue
        if table.catalog:
            raise ValueError(" table references are not allowed." )
        if table.db:

            full_name = (f"{table.db}.{table.name}").lower()

            if full_name not in allowed:
                raise ValueError(f"Table not allowed: {full_name}")

        else:

            matches = [
                name
                for name in allowed
                if name.split(".")[-1] == table_name]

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
                rows = rows[:max_rows]
                data = [dict(zip(columns, row))
                    for row in rows]

        return {
            "sql": safe_sql,
            "columns": columns,
            "rows": data,
            "total_returned": len(data)
        }

    except SQLAlchemyError as e:
        logger.exception("SQL execution failed")
        raise RuntimeError(f"database query execution failed: {str(e)}")


def generate_text_response(question, result):
    prompt = f"""You are a professional hotel management reporting assistant.

USER QUESTION:{question}

DATABASE RESULTS:{json.dumps(result, default=str)}

1. Explain the results in simple English.
2. Do not invent information.
3. If no records are found, mention that.
4. If results are truncated, mention that only the first returned records are being shown.
5. Give a professional answer.
"""
    response = model.invoke(prompt)

    return response.content.strip()

def run_report(question):

    if not question or not question.strip():
        raise ValueError("provide a valid question.")

    logger.info("starting ai report generation")

    database_name = get_database_name()
    logger.info("Connected database: %s",database_name)
    schema, allowed_tables = build_schema_context()
    if not allowed_tables:
        raise ValueError("table is not allowed")
    
    dialect = get_database_dialect()

    sql= generate_sql(question,schema,dialect)
    logger.info("Generated SQL: %s", sql)

    engine = get_database_engine()

    result = execute_report_sql(sql,engine,allowed_tables,dialect)
    answer = generate_text_response(question, result)
    logger.info("AI report generated successfully")

    return {
        "question": question,
        "database": database_name,
        "generated_sql": result["sql"],
        "columns": result["columns"],
        "rows": result["rows"],
        "total_returned": result["total_returned"],
        "answer": answer
    }
