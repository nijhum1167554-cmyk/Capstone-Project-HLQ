import os
import urllib.parse

from dotenv import load_dotenv

# PAMUDI: load a .env file if present so DB/JWT/CORS settings can be
# overridden per machine without editing this file. Defaults below match
# the values that were previously hardcoded, so nothing breaks if no
# .env file exists.
load_dotenv()

SERVER = os.environ.get("DB_SERVER", "localhost")
DATABASE = os.environ.get("DB_NAME", "HLQ_Database")

connection_string = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

DATABASE_URI = (
    "mssql+pyodbc:///?odbc_connect="
    + urllib.parse.quote_plus(connection_string)
)

# PAMUDI: JWT secret now comes from the environment (see .env.example);
# falls back to the previous hardcoded placeholder for local dev only.
JWT_SECRET_KEY = os.environ.get(
    "JWT_SECRET_KEY", "change-this-to-a-long-random-secret-key"
)

# PAMUDI: origins allowed to call this API when the frontend is served
# separately (decoupled setup). Comma-separated in .env, e.g.
# CORS_ORIGINS=http://localhost:8642,http://127.0.0.1:8642
CORS_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "CORS_ORIGINS",
        "http://localhost:8642,http://127.0.0.1:8642,"
        "http://localhost:5500,http://127.0.0.1:5500"
    ).split(",")
    if origin.strip()
]
