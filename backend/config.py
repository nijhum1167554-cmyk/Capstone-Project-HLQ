import urllib.parse

from dotenv import load_dotenv
import os

load_dotenv()

SERVER = os.getenv("DB_SERVER", "localhost")
DATABASE = os.getenv("DB_DATABASE", "HLQ_Database")
USER = os.getenv("DB_USER", "")
PASSWORD = os.getenv("DB_PASSWORD", "")

if USER:
    # Azure / hosted SQL Server: username + password login
    DATABASE_URI = (
        f"mssql+pymssql://{USER}:{urllib.parse.quote_plus(PASSWORD)}"
        f"@{SERVER}:1433/{DATABASE}?charset=utf8"
    )
else:
    # Local development: your original Windows login setup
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