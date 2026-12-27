"""Run NumPy and Pandas analysis on the cleaned hotel-booking dataset."""
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
CLEAN_FILE = BASE_DIR / "data" / "cleaned" / "hotel_bookings_clean.csv"
RESULT_FILE = BASE_DIR / "outputs" / "analysis_results.txt"


def main() -> None:
    if not CLEAN_FILE.exists():
        raise FileNotFoundError(
            "Cleaned dataset not found. Run 'python clean.py' before 'python analysis.py'."
        )

    df = pd.read_csv(CLEAN_FILE)

    # NumPy arrays and vectorized calculations.
    nights = (
        df["stays_in_weekend_nights"].to_numpy()
        + df["stays_in_week_nights"].to_numpy()
    )
    adr = df["adr"].to_numpy(dtype=float)
    df["total_nights"] = nights
    df["estimated_booking_value"] = adr * nights
    completed = df["is_canceled"].to_numpy() == 0

    results = [
        "HOTEL BOOKINGS DATA ANALYSIS",
        "=============================",
        f"Cleaned records analyzed: {len(df):,}",
        "NUMPY STATISTICS",
        f"ADR mean: {np.mean(adr):.2f}",
        f"ADR median: {np.median(adr):.2f}",
        f"ADR standard deviation: {np.std(adr):.2f}",
        f"Average stay length (nights): {np.mean(nights):.2f}",
        "Estimated room value for non-canceled bookings "
        f"(ADR x nights; approximate): {df['estimated_booking_value'].to_numpy()[completed].sum():,.2f}",
        f"Overall cancellation rate: {df['is_canceled'].mean():.1%}",
    ]

    # Question 1: Does cancellation rate differ by hotel type?
    by_hotel = df.groupby("hotel")["is_canceled"].agg(
        bookings="count", cancellation_rate="mean"
    )
    by_hotel["cancellation_rate"] *= 100

    # Question 2: How is lead time associated with cancellation?
    lead_labels = ["0-7", "8-30", "31-90", "91-180", "181+"]
    df["lead_group"] = pd.cut(
        df["lead_time"],
        bins=[-1, 7, 30, 90, 180, np.inf],
        labels=lead_labels,
    )
    by_lead_time = df.groupby("lead_group", observed=False)["is_canceled"].agg(
        bookings="count", cancellation_rate="mean"
    )
    by_lead_time["cancellation_rate"] *= 100

    # Question 3: Compare average ADR by month and hotel for non-canceled stays.
    months = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    ]
    completed_by_month = (
        df.loc[df["is_canceled"] == 0]
        .groupby(["arrival_date_month", "hotel"])["adr"]
        .mean()
        .unstack()
        .reindex(months)
    )

    results.extend([
        "\nPANDAS QUESTION 1: CANCELLATION RATE BY HOTEL (%)",
        by_hotel.round(2).to_string(),
        "\nPANDAS QUESTION 2: CANCELLATION RATE BY LEAD-TIME GROUP (%)",
        by_lead_time.round(2).to_string(),
        "\nPANDAS QUESTION 3: AVERAGE ADR BY MONTH AND HOTEL (COMPLETED STAYS)",
        completed_by_month.round(2).to_string(),
        "\nINTERPRETATION",
        "- Compare the cancellation percentages to identify which hotel type has the higher rate.",
        "- Check whether cancellation rates rise across longer lead-time groups; this is an association, not proof of causation.",
        "- Monthly ADR values show seasonal price differences and are calculated only for non-canceled bookings.",
        "- Estimated booking value is an approximation (ADR multiplied by nights), not audited revenue.",
    ])

    RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)
    output = "\n".join(results)
    RESULT_FILE.write_text(output + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
