# =============================================================================
#   ASSIGNMENT 3  -  DATA WAREHOUSE SCHEMA
#   Creates the two copies of the tables (_python and _IS) in Group_ID_18_DB
# =============================================================================
# The CREATE TABLE statements are written once in create_schema.sql, with the
# prefix es_ in every table name. Here we read that file and replace es_dim_date
# with dim_date_python (first copy) and dim_date_IS (second copy).

import getpass

import pyodbc

server = '131.114.50.57'
database = 'Group_ID_18_DB'
username = 'Group_ID_18'

SCHEMA = r"D:\Documenti\Python\lab DS\Progetto LAB DS\Progetto\assignment 3\create_schema.sql"
COPIES = ["python", "IS"]

# dimensions first, the fact tables need them for the foreign keys
TABLES = ["dim_date", "dim_time", "dim_user", "dim_post", "dim_media_file", "fact_event", "fact_media"]


def read_statements(copy):
    """Returns the statements of create_schema.sql with the table names of the given copy."""
    # read the file without the comments (everything after --)
    text = ""
    with open(SCHEMA, encoding="utf-8") as f:
        for line in f:
            if "--" in line:
                line = line[:line.index("--")] + "\n"
            text = text + line

    # rename the tables (and their keys): es_dim_date -> dim_date_python
    for table in TABLES:
        text = text.replace("es_" + table, table + "_" + copy)

    # split on ';', USE is skipped because we are already connected to the database
    statements = []
    for statement in text.split(";"):
        statement = statement.strip()
        if statement != "" and not statement.startswith("USE"):
            statements.append(statement)
    return statements


password = getpass.getpass(f"Password of {username}: ")
connectionString = ('DRIVER={ODBC Driver 17 for SQL Server};SERVER=' + server + ';DATABASE=' + database +
                    ';UID=' + username + ';PWD=' + password)
cnxn = pyodbc.connect(connectionString)
cursor = cnxn.cursor()

existing = []
for row in cursor.tables(tableType="TABLE"):
    existing.append(row.table_name)

for copy in COPIES:
    # we only create tables: if this copy is already (even partly) there we skip it
    already = []
    for table in TABLES:
        if table + "_" + copy in existing:
            already.append(table + "_" + copy)
    if len(already) > 0:
        print("These tables already exist, nothing created for", copy, ":", already)
        continue

    for statement in read_statements(copy):
        cursor.execute(statement)
        print("  " + statement.split("(")[0].strip())
    cnxn.commit()
    print("created the tables of", copy)

# final check
existing = []
for row in cursor.tables(tableType="TABLE"):
    existing.append(row.table_name)
print("\nTables in the database:")
for copy in COPIES:
    for table in TABLES:
        name = table + "_" + copy
        if name in existing:
            print("   present ", name)
        else:
            print("   MISSING ", name)

cursor.close()
cnxn.close()
