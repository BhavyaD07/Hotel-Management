import json
import logging

import sqlglot
from sqlglot import exp
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from ai.llm import model
from catalog import build_schema_context
from dbconnect import get_database_engine, get_database_dialect, get_database_name

logger = logging.getLogger(__name__)


def select_relevant_tables(question: str, schema: str, allowed_tables: list[str]) -> list[str]:
    """ask the model to select catalog tables, then constrain its answer to YAML."""
    prompt = f"""
Choose only the database tables needed to answer the user's question.
Then return a JSON array of exact table names, with no Markdown or explanation.
Do not invent names and choose bridge tables when required by the relationships.

Available schema:
{schema}

Allowed table names: {json.dumps(allowed_tables)}

Question:
{question}
"""
    try:
        response = model.invoke(prompt)
        content = response.content.strip()
        content = content.replace("```json", "").replace("```", "").strip()
        selected = json.loads(content)
        if not isinstance(selected, list):
            raise ValueError("Table selector did not return a JSON array.")
        allowed_lookup = {name.lower(): name for name in allowed_tables}
        result = []
        for item in selected:
            if isinstance(item, str) and item.lower() in allowed_lookup:
                exact_name = allowed_lookup[item.lower()]
                if exact_name not in result:
                    result.append(exact_name)
        if result:
            return result
        logger.warning("ai table selection was empty")
    except Exception:
        logger.exception("ai table selection failed")
    return allowed_tables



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

def _allowed_table_names(allowed_tables: list[str]) -> tuple[set[str], dict[str, list[str]]]:
    full_names = {name.lower() for name in allowed_tables}
    short_names: dict[str, list[str]] = {}
    for name in full_names:
        short_names.setdefault(name.split(".")[-1], []).append(name)
    return full_names, short_names

def validate_sql(sql: str, allowed_tables: list[str], dialect: str = "postgres") -> str:
    if not sql or not sql.strip():
        raise ValueError("SQL query cannot be empty.")
    try:
        statements = sqlglot.parse(sql, read=dialect)
    except Exception as exc:
        raise ValueError(f"Invalid SQL syntax: {exc}") from exc

    if len(statements) != 1 or statements[0] is None:
        raise ValueError("Only one SQL statement is allowed.")

    parsed = statements[0]
    if not isinstance(parsed, exp.Select):
        raise ValueError("Only SELECT queries are allowed.")
    if parsed.args.get("into"):
        raise ValueError("SELECT INTO is not allowed.")

    allowed, short_names = _allowed_table_names(allowed_tables)
    cte_names = {cte.alias_or_name.lower() for cte in parsed.find_all(exp.CTE)}

    for table in parsed.find_all(exp.Table):
        table_name = table.name.lower()
        if table_name in cte_names:
            continue
        if table.catalog:
            raise ValueError("Catalog-qualified table references are not allowed.")
        if table.db:
            full_name = f"{table.db}.{table.name}".lower()
            if full_name not in allowed:
                raise ValueError(f"Table not allowed: {full_name}")
        else:
            matches = short_names.get(table_name, [])
            if len(matches) != 1:
                raise ValueError(f"Unknown or ambiguous table: {table.name}")

    return parsed.sql(dialect=dialect)


def execute_report_sql(
    sql: str, engine, allowed_tables: list[str], dialect: str = "postgres",max_rows: int = 500) -> dict:
    safe_sql = validate_sql(sql, allowed_tables, dialect)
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
            "truncated": truncated,
        }
    except SQLAlchemyError as exc:
        logger.exception("SQL execution failed")
        raise RuntimeError(f"Database query execution failed: {exc}") from exc


def generate_text_response(question: str, result: dict) -> str:
    prompt = f"""You are a professional hotel management reporting assistant.
USER QUESTION: {question}
DATABASE RESULTS: {json.dumps(result, default=str)}
Explain the results in simple English. 
Do not invent information. 
Mention when there are no records or when the displayed rows are truncated."""
    response = model.invoke(prompt)
    return response.content.strip()


def run_report(question: str) -> dict:
    if not question or not question.strip():
        raise ValueError("Provide a valid question.")

    logger.info("Starting AI report generation")

    schema, allowed_tables = build_schema_context()

    if not allowed_tables:
        raise ValueError("No tables are enabled in catalog.yaml.")

   
    selected_tables = select_relevant_tables(
        question,
        schema,
        allowed_tables)


    schema, selected_allowed_tables = build_schema_context(
        selected_tables)

    dialect = get_database_dialect()
    sql = generate_sql(question, schema, dialect)


    engine = get_database_engine()

    result = execute_report_sql(
        sql,
        engine,
        selected_allowed_tables,
        dialect
    )


    answer = generate_text_response(question, result)

    return {
        "question": question,
        "database": get_database_name(),
        "generated_sql": result["sql"],
        "columns": result["columns"],
        "rows": result["rows"],
        "total_returned": result["total_returned"],
        "truncated": result["truncated"],
        "answer": answer,
    }
