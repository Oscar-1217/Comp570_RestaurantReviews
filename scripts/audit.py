import pandas as pd

# Load dataset
df = pd.read_csv("../data/merged_reviews.csv")

# Treat empty/whitespace-only strings as missing
df = df.replace(r'^\s*$', pd.NA, regex=True)

print(f"Total rows: {len(df)}")
print(f"Total columns: {len(df.columns)}")

print("\n" + "=" * 80)
print("MISSING VALUES BY COLUMN, PLATFORM, AND ROW")
print("=" * 80)

for column in df.columns:

    missing_mask = df[column].isna()
    missing = missing_mask.sum()

    print(f"\n{'=' * 80}")
    print(f"COLUMN: {column}")
    print(f"{'=' * 80}")

    if missing == 0:
        print("No missing values.")
        continue

    print(
        f"Total missing: {missing} "
        f"({missing / len(df) * 100:.2f}%)"
    )

    # --------------------------------------------------------
    # Missing values by platform
    # --------------------------------------------------------

    print("\nMissing by platform:")

    missing_by_platform = (
        df.loc[missing_mask, "platform"]
        .value_counts(dropna=False)
    )

    for platform, count in missing_by_platform.items():

        platform_total = (
            df["platform"] == platform
        ).sum()

        print(
            f"  {platform}: {count} "
            f"({count / missing * 100:.2f}% of missing; "
            f"{count / platform_total * 100:.2f}% of platform)"
        )
