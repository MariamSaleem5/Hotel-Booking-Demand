# Hotel Booking Demand — Reproducible Data Processing and Analysis

A Python project that inspects, cleans, and analyzes a real-world hotel-booking CSV dataset using **Pandas** and **NumPy**. The original CSV is preserved; the cleaning script writes a separate processed copy.

## Project structure

```text
hotel-project/
├── data/
│   ├── raw/hotel_bookings.csv              # Original data; never overwritten
│   └── cleaned/hotel_bookings_clean.csv    # Generated cleaned data
├── outputs/
│   ├── cleaning_log.txt                    # Before/after cleaning record
│   └── analysis_results.txt                # Statistics and analysis questions
├── clean.py
├── analysis.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Dataset and attribution

Dataset: **Hotel Booking Demand** by Nuno Antonio, Ana de Almeida, and Luis Nunes, published in *Data in Brief* (2019), volume 22, pages 41–49. The project package includes the CSV used for this analysis. Cite the original dataset publication and follow the license/attribution terms shown at the dataset's original download source when redistributing it.

## Requirements

- Python 3.10 or later
- NumPy
- Pandas
- Git (for version-control evidence)

## Setup and run

Run these commands from the `hotel-project` directory.

### Windows (PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python clean.py
python analysis.py
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python clean.py
python analysis.py
```

Run `clean.py` first. It reads `data/raw/hotel_bookings.csv`, writes `data/cleaned/hotel_bookings_clean.csv`, and creates `outputs/cleaning_log.txt`. Then `analysis.py` reads the cleaned CSV and creates `outputs/analysis_results.txt`.

## Cleaning decisions

- Remove exact duplicate rows. The dataset has no unique booking identifier, so rows identical across all columns are treated as duplicate records.
- Fill missing `children` with 0; fill missing `agent` and `company` with 0 to represent no recorded agent/company; fill missing `country` with `Unknown` rather than guessing.
- Replace `Undefined` meal values with `SC` (no meal package); replace `Undefined` market segment and distribution channel values with `Unknown`.
- Convert `reservation_status_date` to a date type.
- Remove records with zero guests and records with ADR below 0 or above 1,000 as data-quality anomalies. The raw data remains unchanged, and all row counts are recorded in the cleaning log.

These choices are documented for transparency and can be changed if the dataset owner or instructor provides a different interpretation.

## Analysis questions

1. How does the cancellation rate differ between City Hotel and Resort Hotel?
2. How does cancellation rate vary across lead-time groups?
3. How does average daily rate (ADR) vary by month and hotel for non-canceled bookings?

NumPy vectorized operations calculate stay length, ADR statistics, and an approximate booking value. The approximate value is ADR multiplied by the number of nights; it should not be interpreted as audited revenue.

## Version control

The repository contains the development commits and a feature-branch merge. Inspect them with:

```bash
git status
git log --oneline --graph --all
```

## AI assistance disclosure

ChatGPT was used to assist with code review, project organization, and documentation. The student should ensure this disclosure matches the assistance actually used and the instructor's academic-integrity requirements.
