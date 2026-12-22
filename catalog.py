import yaml
from pathlib import Path

catalog_path = Path(__file__).resolve().parent/"catalog.yaml"

def load_catalog():
    if not catalog_path.exists():
        raise FileNotFoundError("catalog.yaml file not found")
    
    with open(catalog_path,"r",encoding="utf-8") as file:
        catalog = yaml.safe_load(file) or {}
    validate_catalog(catalog)
    return catalog

def validate_catalog(catalog):

    if not isinstance(catalog, dict):
        raise ValueError("Invalid catalog format.")

    catalog.setdefault("tables", {})
    catalog.setdefault("relationships", [])
    catalog.setdefault("glossary", [])
    catalog.setdefault("exclude_tables", [])
    

    if not isinstance(catalog["tables"], dict):
        raise ValueError("catalog tables must be a dictionary.")

    if not isinstance(catalog["relationships"], list):
        raise ValueError("relationships must be a list.")

    if not isinstance(catalog["glossary"], list):
        raise ValueError("Glossary must be a list.")
    return True

def get_table_description(table_name, catalog=None):

    if catalog is None:
        catalog = load_catalog()
    table_info = catalog["tables"].get(table_name,{})

    return table_info.get("description", "No description available.")

def get_column_description(table_name,column_name,catalog=None):

    if catalog is None:
        catalog = load_catalog()

    table_info = catalog["tables"].get(table_name,{})

    columns = table_info.get("columns", {})

    return columns.get(column_name,"No description available.")

    
