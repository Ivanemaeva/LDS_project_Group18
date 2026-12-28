# =============================================================================
#   ASSIGNMENT 6  -  DATA GATHERING
#   Downloads a 5% sample of the table events and saves it as JSON
# =============================================================================
# Stratified sampling on event_type: for each type we count the events and then
# take 5% of them at random, so the sample keeps the same proportions of
# CR, LI, RET and REP as the whole table.

import getpass
import json
import math
import os

import pyodbc

PERCENTAGE = 0.05
tableStrat = 'dbo.events'
columnStrat = 'event_type'
outputFile = r"D:\Documenti\Python\lab DS\Progetto LAB DS\Progetto\assignment 6\events_sample.json"

server = 'tcp:131.114.50.57'
database = 'ProjectAdditionalData2627'
username = 'Group_ID_18'
password = getpass.getpass(f"Password of {username}: ")
connectionString = ('DRIVER={ODBC Driver 17 for SQL Server};SERVER=' + server + ';DATABASE=' + database +
                    ';UID=' + username + ';PWD=' + password)
cnxn = pyodbc.connect(connectionString)
cnxnInn = pyodbc.connect(connectionString)      # second connection for the query inside the loop

# event_type is a TEXT column: it cannot be used in GROUP BY or with '=',
# so we cast it to VARCHAR
columnSql = "CAST(" + columnStrat + " AS VARCHAR(10))"

cursor = cnxn.cursor()
query = "SELECT " + columnSql + ", COUNT(*)" + " FROM " + tableStrat + " GROUP BY " + columnSql
cursor.execute(query)

# one random sample for each event type
sample = []
total = 0
for row in cursor:
    colValue = row[0]
    nRows = row[1]
    total += nRows
    selRows = math.ceil(nRows * PERCENTAGE)     # rounded up, so we never get less than 5%
    print(f"{colValue}: {nRows:,} events -> {selRows:,} taken")
    # ORDER BY newid() gives a random order in SQL Server.
    # The timestamp is converted to text on the server (JSON has no date type),
    # style 121 keeps the milliseconds.
    innerQuery = ("SELECT TOP " + str(selRows) + " event_id, event_type, truth_id, user_id, "
                  "CONVERT(VARCHAR(23), [timestamp], 121) AS timestamp"
                  " FROM " + tableStrat + " WHERE " + columnSql + "='" + colValue + "'" + " ORDER BY newid()")
    cursorInn = cnxnInn.cursor()
    rows = cursorInn.execute(innerQuery)
    columns = [x[0] for x in cursorInn.description]
    for r in rows:
        sample.append(dict(zip(columns, r)))
    cursorInn.close()
cursor.close()
cnxn.close()
cnxnInn.close()

# list of events, one JSON object each
os.makedirs(os.path.dirname(outputFile), exist_ok=True)
with open(outputFile, "w", encoding="utf-8") as f:
    json.dump(sample, f)

print(f"\n{len(sample):,} events out of {total:,} ({100 * len(sample) / total:.2f}%) saved in {outputFile}")
