
# from sqlalchemy import inspect
# from dbconnect import get_database_engine

# def discover_database_schema():
#     engine = get_database_engine()
#     inspector = inspect(engine)

#     schema_result = {
#         "database": engine.url.database,
#         "tables": [],
#         "relationships": []}
#     schemas = inspector.get_schema_names()

#     for schema_name in schemas:

#         table_names = inspector.get_table_names(schema=schema_name )

#         for table_name in table_names:

#             columns = inspector.get_columns(table_name,schema=schema_name )
#             primary_keys = inspector.get_pk_constraint(table_name,schema=schema_name)

#             primary_key_columns = (primary_keys.get("constrained_columns") or [] )

#             column_details = []

#             for column in columns:

#                 column_details.append({
#                     "name": column["name"],
#                     "type": str(column["type"]),
#                     "primary_key": (column["name"] in primary_key_columns),
#                     "nullable": column.get("nullable", True)})

#             full_table_name = (f"{schema_name}.{table_name}")

#             schema_result["tables"].append({"name": full_table_name,"columns": column_details})

#             foreign_keys = inspector.get_foreign_keys(table_name,schema=schema_name)

#             for fk in foreign_keys:
#                 referred_schema = (fk.get("referred_schema") or schema_name)

#                 schema_result["relationships"].append({

#                     "from_table": full_table_name,"from_columns": (fk["constrained_columns"]),

#                     "to_table": (f"{referred_schema}.{fk['referred_table']}"),"to_columns": fk["referred_columns"]})

#     return schema_result

