"""Create and seed the synthetic South African monthly revenue dataset."""

import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

from app.config import get_settings


MONTHS = (
    "2025-01-01",
    "2025-02-01",
    "2025-03-01",
    "2025-04-01",
    "2025-05-01",
    "2025-06-01",
)

# Synthetic monthly net revenue in whole South African rand. These figures do
# not represent actual businesses or provincial economic activity.
REVENUE_BY_PROVINCE_MILLIONS = {
    "Eastern Cape": (3, 3, 3, 3, 4, 4),
    "Free State": (2, 2, 2, 2, 2, 2),
    "Gauteng": (28, 29, 30, 30, 31, 32),
    "KwaZulu-Natal": (8, 9, 9, 9, 10, 10),
    "Limpopo": (3, 3, 3, 3, 3, 3),
    "Mpumalanga": (3, 3, 3, 3, 3, 4),
    "Northern Cape": (1, 1, 1, 1, 1, 1),
    "North West": (2, 3, 3, 3, 3, 3),
    "Western Cape": (12, 13, 13, 13, 14, 14),
}

SEED_ROWS = tuple(
    (month, province, monthly_revenue_millions * 1_000_000)
    for province, monthly_values in REVENUE_BY_PROVINCE_MILLIONS.items()
    for month, monthly_revenue_millions in zip(MONTHS, monthly_values, strict=True)
)


def seed_analytics_database(database_path: Path | None = None) -> Path:
    path = database_path or get_settings().analytics_db_path
    path = Path(path).expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(path)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        with connection:
            # Rebuild this synthetic-only table so older USD schemas are migrated.
            connection.execute("DROP TABLE IF EXISTS monthly_sales")
            connection.execute(
                """
                CREATE TABLE monthly_sales (
                    month_start TEXT NOT NULL
                        CHECK (
                            length(month_start) = 10
                            AND substr(month_start, 9, 2) = '01'
                        ),
                    province TEXT NOT NULL CHECK (province IN (
                        'Eastern Cape', 'Free State', 'Gauteng', 'KwaZulu-Natal',
                        'Limpopo', 'Mpumalanga', 'Northern Cape', 'North West',
                        'Western Cape'
                    )),
                    net_revenue_zar INTEGER NOT NULL CHECK (net_revenue_zar >= 0),
                    PRIMARY KEY (month_start, province)
                )
                """
            )
            connection.executemany(
                """
                INSERT INTO monthly_sales (month_start, province, net_revenue_zar)
                VALUES (?, ?, ?)
                """,
                SEED_ROWS,
            )

    return path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create or reset the synthetic South African revenue database."
    )
    parser.add_argument(
        "--database",
        type=Path,
        help="Optional SQLite file path; defaults to ANALYTICS_DB_PATH.",
    )
    args = parser.parse_args()
    path = seed_analytics_database(args.database)
    print(f"Seeded {len(SEED_ROWS)} synthetic province-month rows in {path}")


if __name__ == "__main__":
    main()
