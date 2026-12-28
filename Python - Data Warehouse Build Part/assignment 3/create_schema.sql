-- Assignment 3 - Data warehouse schema, Group 18
-- Star schema (constellation): 5 dimensions and 2 fact tables that share dim_post.
--   fact_event : one row per event (CR = creation, LI = like, RET = re-truth, REP = reply)
--   fact_media : one row per pair (file, post)
-- dim_user is used twice by fact_event (role-playing dimension): as the user who performs the action
-- (user_key) and as the author of the post (author_key).
-- Dates and hours are in US Eastern time (the time of the users), not in UTC.
-- Test tables: every name starts with es_, so the project tables (_python and _IS) are not touched.
-- Run it in SQL Server Management Studio. The dimensions come first, because the facts point at them.

USE Group_ID_18_DB;

CREATE TABLE es_dim_date (
    date_key      INT          NOT NULL,   -- YYYYMMDD, every day 2022-01-01 to 2026-12-31; 0 = Unknown
    full_date     DATE         NULL,       -- NULL only for the Unknown row
    year          SMALLINT     NOT NULL,   -- hierarchy: year > quarter > month > day
    quarter       TINYINT      NOT NULL,
    month         TINYINT      NOT NULL,
    month_name    NVARCHAR(10) NOT NULL,
    day           TINYINT      NOT NULL,
    weekday       TINYINT      NOT NULL,   -- 1 = Monday ... 7 = Sunday
    weekday_name  NVARCHAR(10) NOT NULL,
    season        NVARCHAR(10) NOT NULL,   -- hierarchy: season_year > season (A18)
    season_year   SMALLINT     NOT NULL,   -- December goes with the winter of the following year
    CONSTRAINT PK_es_dim_date PRIMARY KEY (date_key)
);

CREATE TABLE es_dim_time (
    time_key   SMALLINT     NOT NULL,      -- hour 0-23 in US Eastern time; -1 = Unknown (0 is midnight)
    hour_label NVARCHAR(10) NOT NULL,      -- '00:00' ... '23:00', 'Unknown'
    day_part   NVARCHAR(10) NOT NULL,      -- 'Night' (20:00-07:59), 'Day' (08:00-19:59), 'Unknown' (A8)
    CONSTRAINT PK_es_dim_time PRIMARY KEY (time_key)
);

CREATE TABLE es_dim_user (
    user_key        INT           NOT NULL,   -- user id of the source; 0 = Unknown user
    username        NVARCHAR(150) NULL,
    follower_count  INT           NULL,       -- NULL = not known; used to choose the big accounts (A12)
    following_count INT           NULL,
    creation_date   DATE          NULL,
    CONSTRAINT PK_es_dim_user PRIMARY KEY (user_key)
);

CREATE TABLE es_dim_post (
    post_key            INT          NOT NULL,   -- 0 = Unknown post
    short_id            INT          NULL,       -- id of the post in truths.csv; NULL for the posts only in the ARFF
    long_id             BIGINT       NULL,       -- id of the post on Truth Social; NULL for 1 post of truths.csv
    author_key          INT          NOT NULL,   -- who wrote the post (0 = Unknown); also in fact_event. A7 reads it here
    category            NVARCHAR(50) NOT NULL,   -- name from Assignment 2 ('Unknown' for post 0); A9, A10, A11, A17, A18
    is_retruth          TINYINT      NULL,       -- 1, 0, NULL = not known (A9, A11)
    is_reply            TINYINT      NULL,
    original_author_key INT          NULL,       -- author of the original of a re-truth
    is_confirmed_trump_repost TINYINT NOT NULL,  -- 1 = re-truth whose original is by Donald Trump (A11); 0 = not
    scraped_year        SMALLINT     NULL,       -- year the post was collected: used by A7 for the time zone
    CONSTRAINT PK_es_dim_post PRIMARY KEY (post_key)
);

CREATE TABLE es_dim_media_file (
    media_key  INT            NOT NULL,      -- one row per distinct file
    media_type NVARCHAR(10)   NOT NULL,      -- JPG, PNG, GIF, UNKNOWN (A16)
    media_url  NVARCHAR(2048) NOT NULL,
    CONSTRAINT PK_es_dim_media_file PRIMARY KEY (media_key)
);

CREATE TABLE es_fact_event (
    event_id       BIGINT      NOT NULL,
    event_type     NVARCHAR(3) NOT NULL,     -- CR, LI, RET, REP
    like_count     INT         NOT NULL,     -- 1 if event_type = 'LI', else 0
    retruth_count  INT         NOT NULL,     -- 1 if event_type = 'RET', else 0
    reply_count    INT         NOT NULL,     -- 1 if event_type = 'REP', else 0
    creation_count INT         NOT NULL,     -- 1 if event_type = 'CR', else 0
    post_key       INT         NOT NULL,     -- the post the action is about
    user_key       INT         NOT NULL,     -- who performs the action; 0 = Unknown user
    author_key     INT         NOT NULL,     -- who wrote the post; 0 = Unknown user
    date_key       INT         NOT NULL,     -- date of the event (US Eastern); 0 = Unknown
    time_key       SMALLINT    NOT NULL,     -- hour of the event (US Eastern); -1 = Unknown
    CONSTRAINT PK_es_fact_event PRIMARY KEY (event_id),
    CONSTRAINT FK_es_fact_event_post   FOREIGN KEY (post_key)   REFERENCES es_dim_post (post_key),
    CONSTRAINT FK_es_fact_event_user   FOREIGN KEY (user_key)   REFERENCES es_dim_user (user_key),
    CONSTRAINT FK_es_fact_event_author FOREIGN KEY (author_key) REFERENCES es_dim_user (user_key),
    CONSTRAINT FK_es_fact_event_date   FOREIGN KEY (date_key)   REFERENCES es_dim_date (date_key),
    CONSTRAINT FK_es_fact_event_time   FOREIGN KEY (time_key)   REFERENCES es_dim_time (time_key)
);

CREATE TABLE es_fact_media (
    media_key  INT      NOT NULL,            -- the file
    truth_id   INT      NOT NULL,            -- id of the post in media.json (40% of the rows have no post in the corpus)
    post_key   INT      NOT NULL,            -- 0 = post not in the corpus
    media_year SMALLINT NOT NULL,            -- year of the post, or year read from the URL (A16)
    size_kb    INT      NULL,                -- estimate of A16: JPG 400, PNG 2048, GIF 10240; NULL = UNKNOWN
    CONSTRAINT PK_es_fact_media PRIMARY KEY (media_key, truth_id),
    CONSTRAINT FK_es_fact_media_file FOREIGN KEY (media_key) REFERENCES es_dim_media_file (media_key),
    CONSTRAINT FK_es_fact_media_post FOREIGN KEY (post_key)  REFERENCES es_dim_post (post_key)
);

-- indexes on the columns used to group and join (A8-A13 and the cube)
CREATE INDEX IX_es_fact_event_date   ON es_fact_event(date_key);
CREATE INDEX IX_es_fact_event_post   ON es_fact_event(post_key);
CREATE INDEX IX_es_fact_event_user   ON es_fact_event(user_key);
CREATE INDEX IX_es_fact_event_author ON es_fact_event(author_key);
CREATE INDEX IX_es_dim_post_category ON es_dim_post(category);
