from app.schemas.catalog import (
    ColumnDefinition,
    DataCatalog,
    MetricDefinition,
    TableDefinition,
)


CATALOG = DataCatalog(
    dataset_name="Synthetic South African monthly revenue demo dataset",
    currency="ZAR",
    coverage_start="2025-01-01",
    coverage_end="2025-06-30",
    reporting_calendar="Calendar months and calendar quarters",
    tables=[
        TableDefinition(
            name="monthly_sales",
            description=(
                "Synthetic monthly net revenue by South African province. Contains aggregate "
                "values only and no customer, product, or causal-driver detail."
            ),
            grain="One row per month_start and province",
            columns=[
                ColumnDefinition(
                    name="month_start",
                    data_type="TEXT (ISO date)",
                    description="First day of the reporting month.",
                ),
                ColumnDefinition(
                    name="province",
                    data_type="TEXT",
                    description=(
                        "One of South Africa's nine provinces: Eastern Cape, Free State, "
                        "Gauteng, KwaZulu-Natal, Limpopo, Mpumalanga, Northern Cape, "
                        "North West, or Western Cape."
                    ),
                ),
                ColumnDefinition(
                    name="net_revenue_zar",
                    data_type="INTEGER",
                    description=(
                        "Non-negative whole South African rand after discounts; excludes tax, "
                        "shipping, and refunds."
                    ),
                ),
            ],
        )
    ],
    metrics=[
        MetricDefinition(
            id="net_revenue_zar",
            name="Net revenue",
            expression="SUM(monthly_sales.net_revenue_zar)",
            unit="whole South African rand (ZAR)",
            description=(
                "Revenue after discounts, excluding tax, shipping, and refunds. "
                "The data supports descriptive comparisons only and cannot "
                "establish causal drivers."
            ),
            time_column="monthly_sales.month_start",
            supported_dimensions=["province"],
        )
    ],
)


def get_catalog() -> DataCatalog:
    return CATALOG
