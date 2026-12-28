# Laboratory of Data Science 2026/27 - Group 18

Data warehouse and OLAP analysis of a Truth Social dataset, built for the Laboratory of Data Science course at the University of Pisa.

The project covers the full pipeline: cleaning and integrating nine heterogeneous source files in Python, designing and loading a constellation schema on SQL Server, rebuilding the load with SSIS, answering six analytical questions with SSIS packages, building an SSAS cube, querying it in MDX, and presenting two findings as Power BI dashboards.

The written report is `Lds_report_Group18.pdf` (Italian).

## Schema

A constellation schema at event grain. `fact_event` holds one row per observed action with four 0/1 additive measures (`creation_count`, `like_count`, `retruth_count`, `reply_count`) plus an `event_type` discriminator (CR, LI, RET, REP). `fact_media` holds the media files.

`dim_user` is a role-playing dimension: it enters `fact_event` twice, as `user_key` for the account that performed the action and as `author_key` for the author of the post it was performed on. That separation is what makes Assignment 21 possible.

Two copies of every table exist: `_python`, loaded from the local sample, and `_IS`, loaded by SSIS from the course server and holding 39,457,587 events.

![Schema](Figures/schema.png)

## Layout

| Folder | Contents |
| --- | --- |
| `Python - Data Warehouse Build Part/` | Assignments 1-6: source cleaning and integration notebooks, keyword categorisation, schema creation, CSV preparation, loading, and the stratified 5% sample download |
| `SSIS - Integration Service Part/` | Assignment 7 (server-side load) and Assignments 8-13 (analytical packages), with their result files under `results/` |
| `SSAS - Analysis Service Part/` | The `Group_ID_18_cube` Analysis Services project: five physical dimensions exposed as seven cube dimensional objects |
| `MDX - Analysis Queries/` | Assignments 15-19 as `.mdx`, with their results exported under `csv/` |
| `Power BI - Dashboard Part/` | Assignments 20 and 21 as a single `.pbix` with two report pages |
| `Figures/` | Figures used in the report |

## Running the code

The Python scripts connect to the course SQL Server and prompt for the password with `getpass`; no credentials are stored in this repository. Paths at the top of each script point at a local working directory and need adjusting.

The raw dataset is **not** included: it is about 1.1 GB and `truths.csv` alone is 393 MB, well past GitHub's 100 MB per-file limit.

## Notes on the data

Two artefacts affect every cross-year comparison and are discussed in the report. Collection density is very uneven (35.1M events in 2022, 202K in 2023, 3.5M in 2024), and the data is right censored at October 2024. Figures from different years therefore describe relative composition, not platform-wide popularity.

Categorisation is keyword-based and ignores the meaning of the text. The concentration scores in Assignment 13 flag unusual activity patterns; on their own they do not establish that an account is automated.

## Authors

Group 18: Ivane Maeva, Andrea Lazzaroni, Iacopo Toni.
