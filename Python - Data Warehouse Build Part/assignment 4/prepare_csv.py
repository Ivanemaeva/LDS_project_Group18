# =============================================================================
#   ASSIGNMENT 4  -  DATA PREPARATION
#   Builds one CSV file for every table of the data warehouse
# =============================================================================
# Input : the cleaned files of A1 (dati_puliti/finali) and the categories of A2.
# Output: assignment 4/csv/<table>.csv, same name and same columns as the tables
#         of create_schema.sql. An empty field becomes NULL in the database.
#
# Times are converted from UTC to US Eastern time, because most users of
# Truth Social live in the US and the night of A8 has to be their night.

import csv
import os
import shutil
from datetime import date, datetime, timedelta

BASE = r"D:\Documenti\Python\lab DS\Progetto LAB DS"
CLEAN = os.path.join(BASE, "Progetto", "dati_puliti", "finali")
CATEGORIES = os.path.join(BASE, "Progetto", "assignment 2", "truths_categorized.csv")
OUT = os.path.join(BASE, "Progetto", "assignment 4", "csv")

TRUMP = "27"                                                          # user_id of Donald Trump
SIZE_KB = {"JPG": 400, "PNG": 2048, "GIF": 10240, "UNKNOWN": ""}      # file sizes given in A16
MEASURE = {"LI": "like_count", "RET": "retruth_count", "REP": "reply_count", "CR": "creation_count"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


# Daylight saving time in the US, written in UTC
# (second Sunday of March - first Sunday of November, at 2 a.m. local time)
DST_ROWS = [(2022, "2022-03-13 07:00:00", "2022-11-06 06:00:00"),
            (2023, "2023-03-12 07:00:00", "2023-11-05 06:00:00"),
            (2024, "2024-03-10 07:00:00", "2024-11-03 06:00:00"),
            (2025, "2025-03-09 07:00:00", "2025-11-02 06:00:00"),
            (2026, "2026-03-08 07:00:00", "2026-11-01 06:00:00")]

# year -> (start, end) as datetime objects
DST = {}
for year, start, end in DST_ROWS:
    DST[year] = (datetime.fromisoformat(start), datetime.fromisoformat(end))


def read_csv(filename, folder=CLEAN):
    """Reads a CSV file and returns its rows as a list of dictionaries."""
    with open(os.path.join(folder, filename), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(table, header, rows):
    """Writes the given rows to OUT/<table>.csv with the given header."""
    with open(os.path.join(OUT, table + ".csv"), "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)
    print("-", table + ".csv:", len(rows), "rows")


def to_eastern(utc_text):
    """Converts a UTC timestamp (text) to US Eastern time: -4 hours in summer, -5 in winter."""
    utc = datetime.fromisoformat(utc_text)
    start, end = DST[utc.year]
    if start <= utc < end:
        return utc - timedelta(hours=4)
    else:
        return utc - timedelta(hours=5)


def media_year(url):
    """
    Returns the upload year of a media file, read from its URL.
    The six number groups after /files/ form the file id, and
    id / 2**16 is the number of milliseconds since 1 January 1970.
    """
    after_files = url.split("/files/")[1]
    pieces = after_files.split("/")[:6]
    file_id = int("".join(pieces))
    milliseconds = file_id // 65536
    upload = datetime(1970, 1, 1) + timedelta(milliseconds=milliseconds)
    return upload.year


def season_of(month):
    """Returns the season of a month (December, January and February are winter)."""
    if month == 12 or month == 1 or month == 2:
        return "Winter"
    if month <= 5:
        return "Spring"
    if month <= 8:
        return "Summer"
    return "Autumn"


os.makedirs(OUT, exist_ok=True)
users = read_csv("users.csv")
posts = read_csv("posts.csv")
events = read_csv("events.csv")
media = read_csv("media.csv")

# ----- dim_date ---------------------------------------------------------------
# every day from 2022 to 2026, plus the row 0 for unknown dates
rows = [(0, "", 0, 0, 0, "Unknown", 0, 0, "Unknown", "Unknown", 0)]
d = date(2022, 1, 1)
while d <= date(2026, 12, 31):
    date_key = int(d.strftime("%Y%m%d"))           # e.g. 20221115
    quarter = (d.month - 1) // 3 + 1
    month_name = MONTHS[d.month - 1]
    weekday_name = WEEKDAYS[d.weekday()]            # weekday() is 0 on Monday
    # December is counted in the winter of the next year
    if d.month == 12:
        season_year = d.year + 1
    else:
        season_year = d.year
    rows.append((date_key, d.isoformat(), d.year, quarter, d.month, month_name, d.day,
                 d.isoweekday(), weekday_name, season_of(d.month), season_year))
    d = d + timedelta(days=1)
write_csv("dim_date", ["date_key", "full_date", "year", "quarter", "month", "month_name", "day",
                       "weekday", "weekday_name", "season", "season_year"], rows)

# ----- dim_time ---------------------------------------------------------------
# one row per hour; the unknown hour is -1 because 0 is midnight
rows = [(-1, "Unknown", "Unknown")]
for h in range(24):
    label = str(h).zfill(2) + ":00"
    if h >= 20 or h < 8:                            # night = from 8 p.m. to 8 a.m.
        part = "Night"
    else:
        part = "Day"
    rows.append((h, label, part))
write_csv("dim_time", ["time_key", "hour_label", "day_part"], rows)

# ----- dim_user ---------------------------------------------------------------
# the unknown user (id 0) is already in users.csv
rows = []
for u in users:
    rows.append((u["user_id"], u["username"], u["follower_count"], u["following_count"], u["creation_date"]))
write_csv("dim_user", ["user_key", "username", "follower_count", "following_count", "creation_date"], rows)

# ----- dim_post ---------------------------------------------------------------
# post_key -> category found in A2
category = {}
for r in read_csv(os.path.basename(CATEGORIES), folder=os.path.dirname(CATEGORIES)):
    category[r["post_key"]] = r["category"]

rows = [(0, "", "", 0, "Unknown", "", "", "", 0, "")]
author_of = {"0": "0"}                              # post_key -> author, needed later for fact_event
for p in posts:
    name = category[p["post_key"]]                  # KeyError = a post without category
    if p["author_id"] == "":
        author_of[p["post_key"]] = "0"
    else:
        author_of[p["post_key"]] = p["author_id"]
    # used in A11: re-truth of a post written by Trump
    if p["original_author_id"] == TRUMP:
        trump_repost = 1
    else:
        trump_repost = 0
    scraped_year = p["time_scraped"][:4]            # used in A7 for the time zone
    rows.append((p["post_key"], p["short_id"], p["long_id"], author_of[p["post_key"]], name,
                 p["is_retruth"], p["is_reply"], p["original_author_id"], trump_repost, scraped_year))
write_csv("dim_post", ["post_key", "short_id", "long_id", "author_key", "category", "is_retruth", "is_reply",
                       "original_author_key", "is_confirmed_trump_repost", "scraped_year"], rows)

# ----- dim_media_file ---------------------------------------------------------
# one row per file, even if the same file is used in more posts
files = {}
for m in media:
    if m["media_id"] not in files:
        files[m["media_id"]] = (m["media_id"], m["media_type"], m["media_url"])
    elif files[m["media_id"]][2] != m["media_url"]:
        print("ERROR: media_id", m["media_id"], "has two different files")
        exit()
write_csv("dim_media_file", ["media_key", "media_type", "media_url"], list(files.values()))

# ----- fact_event -------------------------------------------------------------
# each event has 1 in the measure of its type and 0 in the others,
# so summing a measure counts the events of that type
rows = []
for e in events:
    post = e["post_key"]
    if post == "":
        post = "0"

    if e["event_time_utc"] != "":                   # date and hour known
        local = to_eastern(e["event_date"] + " " + e["event_time_utc"])
        date_key = int(local.strftime("%Y%m%d"))
        time_key = local.hour
    elif e["event_date"] != "":                     # only the date is known
        date_key = int(e["event_date"].replace("-", ""))
        time_key = -1
    else:                                           # neither
        date_key = 0
        time_key = -1

    like = 0
    retruth = 0
    reply = 0
    creation = 0
    if e["event_type"] == "LI":
        like = 1
    elif e["event_type"] == "RET":
        retruth = 1
    elif e["event_type"] == "REP":
        reply = 1
    elif e["event_type"] == "CR":
        creation = 1
    else:
        print("ERROR: unknown event type", e["event_type"])
        exit()

    rows.append((e["event_id"], e["event_type"], like, retruth, reply, creation,
                 post, e["user_id"], author_of[post], date_key, time_key))
write_csv("fact_event", ["event_id", "event_type", "like_count", "retruth_count", "reply_count", "creation_count",
                         "post_key", "user_key", "author_key", "date_key", "time_key"], rows)

# ----- fact_media -------------------------------------------------------------
# size_kb is the measure of A16
rows = []
for m in media:
    post = m["post_key"]
    if post == "":
        post = "0"
    rows.append((m["media_id"], m["truth_id"], post, media_year(m["media_url"]), SIZE_KB[m["media_type"]]))
write_csv("fact_media", ["media_key", "truth_id", "post_key", "media_year", "size_kb"], rows)

# ----- extra files for SSIS (not tables of the data warehouse) ---------------
for name in ["post_id_map_short.csv", "post_id_map_long.csv"]:
    shutil.copyfile(os.path.join(CLEAN, name), os.path.join(OUT, name))
    print("-", name + ": copied (for SSIS, not a warehouse table)")
write_csv("us_eastern_dst", ["year", "dst_start_utc", "dst_end_utc"], DST_ROWS)

# ----- checks -----------------------------------------------------------------
# every foreign key must point to an existing row, otherwise the load fails
user_keys = set()
for u in users:
    user_keys.add(u["user_id"])

events_no_post = 0
events_no_user = 0
for e in events:
    post = e["post_key"]
    if post == "":
        post = "0"
    if post not in author_of:
        events_no_post = events_no_post + 1
    if e["user_id"] not in user_keys:
        events_no_user = events_no_user + 1

authors_no_user = 0
for author in author_of.values():
    if author not in user_keys:
        authors_no_user = authors_no_user + 1

media_no_post = 0
for m in media:
    post = m["post_key"]
    if post == "":
        post = "0"
    if post not in author_of:
        media_no_post = media_no_post + 1

print("\nChecks (all must be 0):")
print("  events whose post is not in dim_post   :", events_no_post)
print("  events whose user is not in dim_user   :", events_no_user)
print("  events whose author is not in dim_user :", authors_no_user)
print("  media whose post is not in dim_post    :", media_no_post)
print("\nDone.")
