# =============================================================================
#   ASSIGNMENT 5  -  DATA UPLOADING
#   Loads the CSV files of A4 into the _python tables
# =============================================================================
# Each CSV file has the same name and the same columns as its table,
# so the INSERT query is built from the file name and its header.

import csv
import getpass
import os

import pyodbc

server = '131.114.50.57'
database = 'Group_ID_18_DB'
username = 'Group_ID_18'

TABLES_PATH = r"D:\Documenti\Python\lab DS\Progetto LAB DS\Progetto\assignment 4\csv"
COPY = "python"                           # "es" to load the test tables es_<table>
BATCH = 10_000                          # rows sent in one executemany

# dimensions before facts, because of the foreign keys
LOAD_ORDER = ["dim_date", "dim_time", "dim_user", "dim_post", "dim_media_file", "fact_event", "fact_media"]

csv.field_size_limit(10_000_000)        # the media URLs are long


def table_name(table):
    """Returns the name of the table in the database (es_dim_date or dim_date_python)."""
    return f"es_{table}" if COPY == "es" else f"{table}_{COPY}"


def insert_csv_rows(cursor, connection, table):
    """
    Inserts the rows of <table>.csv into its table. The connection is
    needed to close everything cleanly if an insert fails.
    """
    with open(os.path.join(TABLES_PATH, f"{table}.csv"), encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        # empty strings are inserted as NULL
        rows = [[None if value == "" else value for value in row] for row in reader]

    query = f"INSERT INTO {table_name(table)} ({', '.join(header)}) VALUES ({', '.join('?' for _ in header)})"

    # Inserting one row at a time is too slow for millions of rows,
    # so the rows are sent in batches with fast_executemany.
    # setinputsizes gives the max length of each column (values are sent as text);
    # without it a NULL in the first row makes the driver guess the wrong type.
    cursor.fast_executemany = True
    sizes = [max([len(row[i]) for row in rows if row[i] is not None] + [1]) for i in range(len(header))]
    cursor.setinputsizes([(pyodbc.SQL_WVARCHAR, size, 0) for size in sizes])

    for start in range(0, len(rows), BATCH):
        try:
            cursor.executemany(query, rows[start:start + BATCH])
        except Exception as e:
            print(f"Insertion into {table_name(table)} failed between rows {start} and {start + BATCH}:\n{e}")
            cursor.close()
            connection.close()
            raise SystemExit(1)
        connection.commit()
        print(f"  {table_name(table)}: {min(start + BATCH, len(rows)):,} / {len(rows):,}", end="\r")
    print(f"  {table_name(table)}: {len(rows):,} rows inserted            ")
    return len(rows)


def main():
    password = getpass.getpass(f"Password of {username}: ")
    connectionString = ('DRIVER={ODBC Driver 17 for SQL Server};SERVER=' + server + ';DATABASE=' + database +
                        ';UID=' + username + ';PWD=' + password)
    connection = pyodbc.connect(connectionString)
    cursor = connection.cursor()

    inserted = {}
    for table in LOAD_ORDER:
        # a table that is not empty is not loaded again (duplicate primary keys)
        already = cursor.execute(f"SELECT COUNT(*) FROM {table_name(table)}").fetchone()[0]
        if already > 0:
            print(f"{table_name(table)} already has {already:,} rows: empty the table before loading it again")
            break
        print(f"Inserting rows into {table_name(table)}...")
        inserted[table] = insert_csv_rows(cursor, connection, table)

    # the number of rows in each table must match its CSV file
    print("\nRows in the database:")
    for table in inserted:
        in_db = cursor.execute(f"SELECT COUNT(*) FROM {table_name(table)}").fetchone()[0]
        print(f"  {'OK   ' if in_db == inserted[table] else 'ERROR'} {table_name(table):<22} {in_db:>9,}")

    cursor.close()
    connection.close()


if __name__ == "__main__":
    main()
