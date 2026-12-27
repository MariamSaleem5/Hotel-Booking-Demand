"""Clean and analyze the hotel-booking dataset in one script.

Run from anywhere:  python hotel_analysis.py
The raw CSV is never modified.
"""
from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
RAW_FILE = BASE_DIR / "data" / "raw" / "hotel_bookings.csv"
CLEAN_FILE = BASE_DIR / "data" / "cleaned" / "hotel_bookings_clean.csv"
LOG_FILE = BASE_DIR / "outputs" / "cleaning_log.txt"
RESULT_FILE = BASE_DIR / "outputs" / "analysis_results.txt"

MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def save_report(path: Path, lines: list[str]) -> None:
    """Write a text report and print it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines)
    path.write_text(text + "\n", encoding="utf-8")
    print(text, end="\n\n")

# ---------------------------------------------------------------- 1) CLEANING
def clean_data(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Return the cleaned data and a before/after log."""
    rows_before, cols_before = df.shape
    missing = df.isna().sum()
    missing = missing[missing > 0]

    dtypes_before = df.dtypes

    # Exact duplicates (the dataset has no booking ID).
    duplicate_count = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()
    rows_deduplicated = len(df)

    # Missing values: 0 = no children/agent/company, Unknown = no country.
    df["country"] = df["country"].fillna("Unknown")
    for column in ["children", "agent", "company"]:
        df[column] = df[column].fillna(0).astype("int64")

    # "Undefined" categories.
    undefined = {}
    for column, new_value in [
        ("meal", "SC"),
        ("market_segment", "Unknown"),
        ("distribution_channel", "Unknown"),
    ]:
        # Counted after deduplication: these are the rows actually changed.
        undefined[column] = (int(df[column].eq("Undefined").sum()), new_value)
        df[column] = df[column].replace("Undefined", new_value)

    df["reservation_status_date"] = pd.to_datetime(
        df["reservation_status_date"], errors="coerce"
    )

    # Invalid records.
    zero_guest = (df["adults"] + df["children"] + df["babies"]) == 0
    invalid_adr = (df["adr"] < 0) | (df["adr"] > 1000)
    df = df.loc[~(zero_guest | invalid_adr)].copy()

    log = [
        "HOTEL BOOKINGS DATA CLEANING LOG",
        "=================================",
        f"Rows and columns before: {rows_before:,} x {cols_before}",
        "Data types before cleaning:",
        dtypes_before.to_string(),
        "Missing values by column before:",
        missing.to_string() if not missing.empty else "None",
        f"Exact duplicate rows removed: {duplicate_count:,}",
        f"Rows after duplicate removal: {rows_deduplicated:,}",
        *[
            f"Undefined {column} values changed to {new}: {count:,}"
            for column, (count, new) in undefined.items()
        ],
        f"Rows with zero guests removed: {int(zero_guest.sum()):,}",
        f"Rows with ADR below 0 or above 1,000 removed: {int(invalid_adr.sum()):,}",
        f"Rows and columns after cleaning: {df.shape[0]:,} x {df.shape[1]}",
        "Data types after cleaning:",
        df.dtypes.to_string(),
        f"Missing values after: {int(df.isna().sum().sum()):,}",
        f"Duplicate rows after: {int(df.duplicated().sum()):,}",
    ]
    return df, log


# ---------------------------------------------------------------- 2) ANALYSIS
def cancellation_table(df: pd.DataFrame, by: str) -> pd.DataFrame:
    """Bookings and cancellation rate (%) for each group."""
    table = df.groupby(by, observed=False)["is_canceled"].agg(
        bookings="count", cancellation_rate="mean"
    )
    table["cancellation_rate"] *= 100
    return table


def analyze_data(df: pd.DataFrame) -> list[str]:
    """Return the analysis report."""
    df = df.copy()  # keep the cleaned data unchanged

    nights = (
        df["stays_in_weekend_nights"] + df["stays_in_week_nights"]
    ).to_numpy()
    adr = df["adr"].to_numpy(dtype=float)
    not_canceled = df["is_canceled"].to_numpy() == 0
    booking_value = (adr * nights)[not_canceled].sum()

    by_hotel = cancellation_table(df, "hotel")

    df["lead_group"] = pd.cut(
        df["lead_time"],
        bins=[-1, 7, 30, 90, 180, np.inf],
        labels=["0-7", "8-30", "31-90", "91-180", "181+"],
    )
    by_lead = cancellation_table(df, "lead_group")

    monthly_adr = (
        df.loc[not_canceled]
        .groupby(["arrival_date_month", "hotel"])["adr"]
        .mean()
        .unstack()
        .reindex(MONTHS)
    )

    rates = by_hotel["cancellation_rate"]
    lead_rates = by_lead["cancellation_rate"]
    trend = (
        "rises with every longer lead-time group"
        if lead_rates.is_monotonic_increasing
        else "does not rise steadily with lead time"
    )

    return [
        "HOTEL BOOKINGS DATA ANALYSIS",
        "=============================",
        f"Cleaned records analyzed: {len(df):,}",
        f"ADR mean: {np.mean(adr):.2f}",
        f"ADR median: {np.median(adr):.2f}",
        f"ADR standard deviation: {np.std(adr):.2f}",
        f"Average stay length (nights): {np.mean(nights):.2f}",
        f"Estimated room value, non-canceled (ADR x nights): {booking_value:,.2f}",
        f"Overall cancellation rate: {df['is_canceled'].mean():.1%}",
        "\nQ1: CANCELLATION RATE BY HOTEL (%)",
        by_hotel.round(2).to_string(),
        "\nQ2: CANCELLATION RATE BY LEAD-TIME GROUP (%)",
        by_lead.round(2).to_string(),
        "\nQ3: AVERAGE ADR BY MONTH AND HOTEL (NON-CANCELED)",
        monthly_adr.round(2).to_string(),
        "\nINTERPRETATION",
        f"- {rates.idxmax()} has the higher cancellation rate "
        f"({rates.max():.1f}% vs {rates.min():.1f}%).",
        f"- Cancellation {trend} ({lead_rates.iloc[0]:.1f}% to "
        f"{lead_rates.iloc[-1]:.1f}%). This is an association, not causation.",
        *[
            f"- {hotel}: ADR peaks in {monthly_adr[hotel].idxmax()} "
            f"({monthly_adr[hotel].max():.2f}) and is lowest in "
            f"{monthly_adr[hotel].idxmin()} ({monthly_adr[hotel].min():.2f})."
            for hotel in monthly_adr.columns
        ],
        "- Booking value is an approximation, not audited revenue.",
    ]

# ---------------------------------------------------------------------- MAIN
def main() -> None:
    if not RAW_FILE.exists():
        raise FileNotFoundError(f"Raw dataset not found: {RAW_FILE}")

    df, log = clean_data(pd.read_csv(RAW_FILE))

    CLEAN_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_FILE, index=False)

    save_report(LOG_FILE, log)
    save_report(RESULT_FILE, analyze_data(df))


if __name__ == "__main__":
    main()
