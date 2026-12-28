                                    #HOTEL BOOKING DEMAND#

from pathlib import Path
import numpy as np
import pandas as pd


# File paths
BASE_DIR = Path(__file__).resolve().parent

RAW_FILE = BASE_DIR / "data" / "raw" / "hotel_bookings.csv"
CLEAN_FILE = BASE_DIR / "data" / "cleaned" / "hotel_bookings_clean.csv"
LOG_FILE = BASE_DIR / "outputs" / "cleaning_log.txt"
RESULT_FILE = BASE_DIR / "outputs" / "analysis_results.txt"

months = [
    "January", "February", "March", "April",
    "May", "June", "July", "August",
    "September", "October", "November", "December"
]


# 1. Data Inspection
def inspect_data(df):

    report = []

    report.append("DATA INSPECTION")
    report.append("----------------")

    report.append(f"Dataset shape: {df.shape}")
    report.append("\nData types:")
    report.append(df.dtypes.to_string())

    report.append("\nMissing values:")
    report.append(df.isnull().sum().to_string())

    report.append(
        f"\nTotal duplicate rows: {df.duplicated().sum()}"
    )

    report.append("\nInconsistent values:")

    for column in [
        "meal", "market_segment", "distribution_channel"
    ]:
        count = df[column].eq("Undefined").sum()
        report.append(f"{column}: {count}")

    return report


# 2. Data Cleaning
def clean_data(df):

    log = inspect_data(df)

    log.append("\nDATA CLEANING")
    log.append("-------------")

    original_rows = len(df)

    # Remove duplicates
    duplicates = df.duplicated().sum()
    df = df.drop_duplicates().copy()

    log.append(f"Duplicates removed: {duplicates}")

    # Handle missing values
    df["country"] = df["country"].fillna("Unknown")

    for column in ["children", "agent", "company"]:
        df[column] = df[column].fillna(0).astype(int)

    # Replace inconsistent values
    for column in [
        "meal", "market_segment", "distribution_channel"
    ]:
        count = df[column].eq("Undefined").sum()

        df[column] = df[column].replace(
            "Undefined", "Unknown"
        )

        log.append(
            f"{column} values replaced: {count}"
        )

    # Convert date column
    df["reservation_status_date"] = pd.to_datetime(
        df["reservation_status_date"],
        errors="coerce"
    )

    # Remove invalid records
    zero_guests = (
        df["adults"] + df["children"] + df["babies"] == 0
    )

    negative_adr = df["adr"] < 0

    invalid_rows = zero_guests | negative_adr

    log.append(
        f"Invalid rows removed: {invalid_rows.sum()}"
    )

    df = df.loc[~invalid_rows].copy()

    # Before and after comparison
    log.append(f"\nOriginal rows: {original_rows}")
    log.append(f"Cleaned rows: {len(df)}")
    log.append(
        f"Rows removed: {original_rows - len(df)}"
    )

    log.append(
        f"Missing values after cleaning: "
        f"{df.isnull().sum().sum()}"
    )

    log.append(
        f"Duplicates after cleaning: "
        f"{df.duplicated().sum()}"
    )

    return df, log


# 3. Data Analysis
def analyze_data(df):

    results = []

    results.append("HOTEL BOOKINGS ANALYSIS")
    results.append("=======================")

    # NumPy arrays
    adr = df["adr"].to_numpy(dtype=float)

    nights = (
        df["stays_in_weekend_nights"] +
        df["stays_in_week_nights"]
    ).to_numpy()

    canceled = df["is_canceled"].to_numpy()

    # NumPy statistics
    results.append("\nBASIC STATISTICS")

    results.append(
        f"Average ADR: {np.mean(adr):.2f}"
    )

    results.append(
        f"Median ADR: {np.median(adr):.2f}"
    )

    results.append(
        f"ADR standard deviation: {np.std(adr):.2f}"
    )

    results.append(
        f"Average stay: {np.mean(nights):.2f} nights"
    )

    # Vectorized calculation
    booking_values = adr * nights

    completed_bookings = canceled == 0

    total_value = np.sum(
        booking_values[completed_bookings]
    )

    results.append(
        f"Estimated booking value: {total_value:.2f}"
    )

    # Overall cancellation rate
    results.append(
        f"Overall cancellation rate: "
        f"{np.mean(canceled) * 100:.2f}%"
    )

    # Q1: Cancellation rate by hotel
    by_hotel = (
        df.groupby("hotel")["is_canceled"].mean() * 100
    )

    results.append("\nQ1: CANCELLATION RATE BY HOTEL")
    results.append(by_hotel.round(2).to_string())

    # Q2: Cancellation rate by lead time
    df["lead_group"] = pd.cut(
        df["lead_time"],
        bins=[-1, 7, 30, 90, 180, np.inf],
        labels=["0-7", "8-30", "31-90", "91-180", "181+"]
    )

    by_lead = (
        df.groupby("lead_group", observed=False)[
            "is_canceled"
        ].mean() * 100
    )

    results.append("\nQ2: CANCELLATION RATE BY LEAD TIME")
    results.append(by_lead.round(2).to_string())

    # Q3: Average ADR by month and hotel
    completed = df[df["is_canceled"] == 0]

    monthly_adr = (
        completed.groupby(
            ["arrival_date_month", "hotel"]
        )["adr"]
        .mean()
        .unstack()
        .reindex(months)
    )

    results.append("\nQ3: AVERAGE ADR BY MONTH AND HOTEL")
    results.append(monthly_adr.round(2).to_string())

    # Interpretation
    results.append("\nINTERPRETATION")

    highest_hotel = by_hotel.idxmax()
    lowest_hotel = by_hotel.idxmin()

    results.append(
        f"- {highest_hotel} has the highest cancellation rate."
    )

    results.append(
        f"- {lowest_hotel} has the lowest cancellation rate."
    )

    lead_rates = by_lead.dropna()

    if len(lead_rates) > 1:

        if lead_rates.is_monotonic_increasing:
            results.append(
                "- Cancellation rate increases with lead time."
            )
        else:
            results.append(
                "- Cancellation rate does not increase steadily "
                "with lead time."
            )

    for hotel in monthly_adr.columns:

        hotel_adr = monthly_adr[hotel].dropna()

        if not hotel_adr.empty:

            results.append(
                f"- {hotel}: Highest average ADR is in "
                f"{hotel_adr.idxmax()}."
            )

    results.append(
        "- Booking value is an estimate, not actual revenue."
    )

    results.append(
        "- These results show associations, not causation."
    )

    return results

# 4. Main Program
def main():

    if not RAW_FILE.exists():
        print("Dataset not found!")
        return

    # Load dataset
    df = pd.read_csv(RAW_FILE)

    # Clean dataset
    clean_df, cleaning_log = clean_data(df)

    # Save cleaned dataset
    CLEAN_FILE.parent.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(CLEAN_FILE, index=False)

    # Analyze dataset
    analysis_results = analyze_data(clean_df)

    # Save cleaning report
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(LOG_FILE, "w", encoding="utf-8") as file:
        file.write("\n".join(cleaning_log))

    # Save analysis results
    with open(RESULT_FILE, "w", encoding="utf-8") as file:
        file.write("\n".join(analysis_results))

    print("Data cleaning completed!")
    print("\nCLEANING REPORT:")
    print("\n".join(cleaning_log))
    print("Data analysis completed!")
    print("\nANALYSIS RESULTS:")
    print("\n".join(analysis_results))
    print("All results have been saved.")


if __name__ == "__main__":
    main()