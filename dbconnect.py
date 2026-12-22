from sqlalchemy import create_engine
import os

DatabaseConfi = {
     "external": {
            "url": os.getenv("EXTERNAL_DATABASE_URL"),
            "dialect": os.getenv("EXTERNAL_DATABASE_DIALECT","postgres")
    }
}



def get_database_engine(database_name = "HotelManagement"):
     if database_name not in DatabaseConfi:
          raise ValueError(f"unknown database : {database_name}")
     config = DatabaseConfi[database_name]
     if not config["url"]:
        raise ValueError("database url not found") 
     return DatabaseConfi[database_name]

def get_database_dialect(database_name = "HotelManagement"):
    if database_name not in DatabaseConfi:
        raise ValueError("database not found")
    return DatabaseConfi[database_name]
