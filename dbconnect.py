from model.database import engine
from fastapi import HTTPException

def get_database_engine(database_name=None):
    """return the existing hotel management database engine.
    """
    if engine is None:
        raise ConnectionError("Database engine is not configured.")
    return engine

def get_database_name():
    """automatically extract the connected database name.
    """
    if engine is None:
        raise ConnectionError("Database engine is not configured.")
    database_name = engine.url.database

    if not database_name:
        raise ValueError("Could not detect database name.")

    return database_name


def get_database_dialect(database_name=None):
    """
    Automatically detect SQL dialect.
    """
    if engine is None:
        raise ConnectionError("Database engine is not configured.")

    dialect = engine.dialect.name
    if dialect == "postgresql":
        return "postgres"

    return dialect

def test_database_connection():
    """
    test the existing database connection.
    """
    try:
        with engine.connect() as connection:

            database_name = get_database_name()
            dialect = get_database_dialect()

            
            return True

    except Exception as e:
       raise HTTPException(status_code=500,detail= str(e))


if __name__ == "__main__":
    test_database_connection()
