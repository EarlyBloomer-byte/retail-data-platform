import os
from dotenv import load_dotenv

load_dotenv()

SOURCE_DB = {
    "host": os.getenv("SOURCE_DB_HOST"),
    "port": os.getenv("SOURCE_DB_PORT"),
    "database": os.getenv("SOURCE_DB_NAME"),
    "username": os.getenv("SOURCE_DB_USER"),
    "password": os.getenv("SOURCE_DB_PASSWORD"),
}

WAREHOUSE_DB = {
    "host": os.getenv("WAREHOUSE_DB_HOST"),
    "port": os.getenv("WAREHOUSE_DB_PORT"),
    "database": os.getenv("WAREHOUSE_DB_NAME"),
    "username": os.getenv("WAREHOUSE_DB_USER"),
    "password": os.getenv("WAREHOUSE_DB_PASSWORD"),
}