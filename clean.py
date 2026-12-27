"""Inspect and clean the hotel-booking dataset without changing the raw CSV."""
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
RAW_FILE = BASE_DIR / "data" / "raw" / "hotel_bookings.csv"
CLEAN_FILE = BASE_DIR / "data" / "cleaned" / "hotel_bookings_clean.csv"
LOG_FILE = BASE_DIR / "outputs" / "cleaning_log.txt"


def main() -> None:
    if not RAW_FILE.exists():
        raise FileNotFoundError(
            f"Raw dataset not found: {RAW_FILE}\n"
            "Place hotel_bookings.csv in data/raw/ and run this script again."
        )

    df = pd.read_csv(RAW_FILE)
    original_shape = df.shape
    original_missing = int(df.isna().sum().sum())
    duplicate_count = int(df.duplicated().sum())
    missing_by_column = df.isna().sum()
    missing_by_column = missing_by_column[missing_by_column > 0]

    undefined_meals = int(df["meal"].eq("Undefined").sum())
    undefined_market = int(df["market_segment"].eq("Undefined").sum())
    undefined_distribution = int(df["distribution_channel"].eq("Undefined").sum())

    # Exact duplicate records are removed because every field is identical.
    # The source has no unique booking identifier to distinguish them.
    df = df.drop_duplicates().copy()
    after_deduplication = len(df)

    # Missing-value treatment: zero means no recorded children/agent/company;
    # Unknown preserves missing categorical information without guessing it.
    df["children"] = df["children"].fillna(0).astype("int64")
    df["country"] = df["country"].fillna("Unknown")
    for column in ["agent", "company"]:
        df[column] = df[column].fillna(0).astype("int64")

    # In this dataset, Undefined meal denotes the no-meal (SC) option.
    df["meal"] = df["meal"].replace("Undefined", "SC")
    for column in ["market_segment", "distribution_channel"]:
        df[column] = df[column].replace("Undefined", "Unknown")

    df["reservation_status_date"] = pd.to_datetime(
        df["reservation_status_date"], errors="coerce"
    )

    zero_guest = (df["adults"] + df["children"] + df["babies"]) == 0
    invalid_adr = (df["adr"] < 0) | (df["adr"] > 1000)
    zero_guest_count = int(zero_guest.sum())
    invalid_adr_count = int(invalid_adr.sum())
    df = df.loc[~(zero_guest | invalid_adr)].copy()

    CLEAN_FILE.parent.mkdir(parents=True, exist_ok=True)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_FILE, index=False)

    log_lines = [
        "HOTEL BOOKINGS DATA CLEANING LOG",
        "=================================",
        f"Raw file: {RAW_FILE.relative_to(BASE_DIR)}",
        f"Cleaned file: {CLEAN_FILE.relative_to(BASE_DIR)}",
        f"Rows and columns before: {original_shape[0]:,} x {original_shape[1]}",
        f"Missing values before: {original_missing:,}",
        "Missing values by column before:",
        missing_by_column.to_string() if not missing_by_column.empty else "None",
        f"Exact duplicate rows detected and removed: {duplicate_count:,}",
        f"Rows after duplicate removal: {after_deduplication:,}",
        f"Missing children values filled with 0: {int(missing_by_column.get('children', 0)):,}",
        f"Missing country values filled with Unknown: {int(missing_by_column.get('country', 0)):,}",
        f"Missing agent values filled with 0: {int(missing_by_column.get('agent', 0)):,}",
        f"Missing company values filled with 0: {int(missing_by_column.get('company', 0)):,}",
        f"Undefined meal values changed to SC: {undefined_meals:,}",
        f"Undefined market_segment values changed to Unknown: {undefined_market:,}",
        f"Undefined distribution_channel values changed to Unknown: {undefined_distribution:,}",
        f"Rows with zero guests removed: {zero_guest_count:,}",
        f"Rows with ADR below 0 or above 1,000 removed: {invalid_adr_count:,}",
        "ADR threshold note: values outside this broad sanity range were excluded; "
        "the raw file is retained unchanged for verification.",
        f"Rows and columns after cleaning: {df.shape[0]:,} x {df.shape[1]}",
        f"Missing values after: {int(df.isna().sum().sum()):,}",
        f"Duplicate rows after: {int(df.duplicated().sum()):,}",
    ]
    report = "\n".join(log_lines)
    LOG_FILE.write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
