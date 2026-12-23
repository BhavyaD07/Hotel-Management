"""Load and normalize the YAML business catalog.

Schema discovery is intentionally file-only: this module never imports or connects
to SQLAlchemy or the application database.
"""
from pathlib import Path
from typing import Any
import fnmatch
import yaml

CATALOG_PATH = Path(__file__).resolve().parent / "catalog.yaml"


def load_catalog() -> dict[str, Any]:
    if not CATALOG_PATH.is_file():
        raise FileNotFoundError(f"Catalog file not found: {CATALOG_PATH}")
    with CATALOG_PATH.open("r", encoding="utf-8") as stream:
        catalog = yaml.safe_load(stream) or {}
    return catalog


def _is_excluded(table_name: str, patterns: list[str]) -> bool:
    candidate = table_name.lower()
    short_name = candidate.split(".")[-1]
    return any(
        fnmatch.fnmatch(candidate, str(pattern).lower())
        or fnmatch.fnmatch(short_name, str(pattern).lower())
        for pattern in patterns)


def extract_database_structure(catalog: dict[str, Any]) -> dict[str, Any]:
    """Build a structured schema from catalog.yaml."""
    catalog = catalog or load_catalog()
    database = catalog.get("database", {})
    tables = []
    only_described = catalog.get("only_described_tables",[])
    excluded = catalog.get("exclude_tables", [])

    for table_name, info in catalog.get("tables", {}).items():
        if _is_excluded(table_name, excluded):
            continue
        if only_described and not info.get("description"):
            continue
        columns = [
            {"name": column_name, "description": description}
            for column_name, description in info.get("columns", {}).items()]
        tables.append({
            "name": table_name,
            "description": info.get("description", ""),
            "primary_key": info.get("primary_key"),
            "columns": columns,
        })

    return {
        "database": database.get("name", "Hotel Management System"),
        "type": database.get("type", "SQL"),
        "description": database.get("description", ""),
        "tables": tables,
        "relationships": catalog.get("relationships", []),
        "glossary": catalog.get("glossary", []),
    }


def build_schema_context(selected_table: list[str]) -> tuple[str, list[str]]:
    """return AI-readable schema text and YAML-approved table names.
    when selected_tables is supplied, include only those catalog tables.
    """
    schema = extract_database_structure()
    selected = {name.lower() for name in selected_table} if selected_table is not None else None
    if not schema["tables"]:
        raise ValueError("catalog does not contain allowed tables.")

    lines = [
        f"Database: {schema['database']}",
        f"Database type: {schema['type']}",
        f"Database description: {schema['description']}",
    ]
    allowed_tables = []

    for table in schema["tables"]:
        table_name = table["name"]
        if selected is not None and table_name.lower() not in selected:
            continue
        allowed_tables.append(table_name)
        lines.extend(["", f"Table: {table_name}"])
        if table["description"]:
            lines.append(f"Description: {table['description']}")
        if table["primary_key"]:
            lines.append(f"Primary key: {table['primary_key']}")
        lines.append("Columns:")
        for column in table["columns"]:
            lines.append(f"- {column['name']}: {column['description']}")

    lines.extend(["", "Business relationships:"])
    lines.extend(f"- {item}" for item in schema["relationships"])
    lines.extend(["", "Business glossary:"])
    for item in schema["glossary"]:
        if isinstance(item, dict):
            lines.append(f"- {item.get('term', '')}: {item.get('meaning', '')}")
        else:
            lines.append(f"- {item}")

    return "\n".join(lines), allowed_tables


def get_table_description(table_name: str, catalog: dict[str, Any] | None = None) -> str:
    catalog = catalog or load_catalog()
    return catalog.get("tables", {}).get(table_name, {}).get(
        "description", "description not available")


def get_column_description(
    table_name: str, column_name: str, catalog: dict[str, Any] | None = None) -> str:
    catalog = catalog or load_catalog()
    return catalog.get("tables", {}).get(table_name, {}).get("columns", {}).get(column_name, "description not available")


def 