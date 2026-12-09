import os

import pyodbc

connection = pyodbc.connect(
    "DRIVER={ODBC Driver 18 for SQL Server};"
    f"SERVER={os.environ['DB_SERVER']},{os.environ['DB_PORT']};"
    f"DATABASE={os.environ['DB_NAME']};"
    f"UID={os.environ['DB_USER']};PWD={os.environ['DB_PASSWORD']};"
    "TrustServerCertificate=yes",
    timeout=15,
)
row = connection.execute("SELECT DB_NAME(), SUSER_SNAME()").fetchone()
print(f"connected: database={row[0]} login={row[1]}")
connection.close()