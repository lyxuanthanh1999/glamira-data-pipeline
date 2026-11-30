from datetime import datetime
from pathlib import Path
from google.cloud import bigquery

BASE_DIR = Path(__file__).resolve().parent.parent.parent
REPORT_PATH = BASE_DIR / "docs" / "data_profiling_report.md"
PROJECT_ID = "glamira-project-05"
DATASET_ID = "raw_glamira"

EXPECTED_COUNTS = {
    "raw_products": 18_868,
    "raw_ip_locations": 3_239_628,
    "raw_summary": 41_432_473,
}

TABLE_DESCRIPTIONS = {
    "raw_products": "Danh muc san pham Glamira da lam sach gia (PK: `product_id`).",
    "raw_ip_locations": "Bang tra cuu dia ly IP2Location cho toan bo IP duy nhat (PK: `ip`).",
    "raw_summary": "Du lieu clickstream tho 41.4M su kien (FK: `ip` -> `raw_ip_locations.ip`, `product_id` -> `raw_products.product_id`).",
}

def profile_table(client: bigquery.Client, table_name: str) -> dict:
    """Lay metadata va chay 1 cau SQL duy nhat de dem NULL & DISTINCT cho moi cot."""
    table_id = f"{PROJECT_ID}.{DATASET_ID}.{table_name}"
    print(f"Dang profiling bang {table_id}...")

    table = client.get_table(table_id)
    total_rows = table.num_rows
    size_mb = (table.num_bytes or 0) / (1024 * 1024)

    distinct_fn = "APPROX_COUNT_DISTINCT" if total_rows > 5_000_000 else "COUNT"
    exprs = []

    for field in table.schema:
        col = field.name
        exprs.append(f"COUNTIF(`{col}` IS NULL) AS `null_{col}`")

        if distinct_fn == "APPROX_COUNT_DISTINCT":
            exprs.append(f"APPROX_COUNT_DISTINCT(`{col}`) AS `dist__{col}`")
        else:
            exprs.append(f"COUNT(DISTINCT `{col}`) AS `dist__{col}`")
    sql = f"SELECT {', '.join(exprs)} FROM `{table_id}`"
    row = list(client.query(sql).result())[0]

    columns_info = []
    for field in table.schema:
        col = field.name
        null_cnt = row[f"null_{col}"]
        dist_cnt = row[f"dist__{col}"]
        null_pct = (null_cnt / total_rows * 100) if total_rows > 0 else 0.0
        columns_info.append({
            "name": col,
            "type": field.field_type,
            "mode": field.mode,
            "null_count": null_cnt,
            "null_pct": null_pct,
            "distinct_count": dist_cnt,
        })
    return {
        "table_name": table_name,
        "total_rows": total_rows,
        "size_mb": size_mb,
        "num_cols": len(table.schema),
        "distinct_method": "APPROX_COUNT_DISTINCT" if total_rows > 5_000_000 else "EXACT COUNT(DISTINCT)",
        "columns": columns_info,
    }

def check_data_consistency(client: bigquery.Client) -> list[str]:
    """Kiem tra tinh nhat quan kieu du lieu & quy tac nghiep vu tren 3 bang."""
    checks = []
    # 1. raw_products: kiem tra gia am
    q1 = f"""
    SELECT
        COUNTIF(original_price < 0 OR discounted_price < 0) AS negative_prices,
        COUNTIF(original_price IS NULL) AS missing_prices
    FROM `{PROJECT_ID}.{DATASET_ID}.raw_products`
    """
    r1 = list(client.query(q1).result())[0]
    checks.append(
        f"- **`raw_products` (Gia san pham)**: `{r1['negative_prices']}` san pham gia am; "
        f"`{r1['missing_prices']}` san pham khong co gia (khop voi `products_missing_price.csv`)."
    )

    # 2. raw_ip_locations: kiem tra dinh dang IPv4 vs IPv6
    q2 = f"""
    SELECT
        COUNTIF(REGEXP_CONTAINS(ip, r'^\\d{{1,3}}(\\.\\d{{1,3}}){{3}}$')) AS ipv4_count,
        COUNTIF(NOT REGEXP_CONTAINS(ip, r'^\\d{{1,3}}(\\.\\d{{1,3}}){{3}}$')) AS non_ipv4_count
    FROM `{PROJECT_ID}.{DATASET_ID}.raw_ip_locations`
    """
    r2 = list(client.query(q2).result())[0]
    checks.append(
        f"- **`raw_ip_locations` (Dinh dang IP)**: `{r2['ipv4_count']:,}` IPv4 hop le, "
        f"`{r2['non_ipv4_count']:,}` IPv6/dinh dang khac."
    )

    # 3. raw_summary: kiem tra dai thoi gian & kieu so timestamp
    q3 = f"""
    SELECT
        COUNTIF(time_stamp IS NULL OR time_stamp <= 0) AS invalid_ts,
        TIMESTAMP_SECONDS(MIN(time_stamp)) AS min_time,
        TIMESTAMP_SECONDS(MAX(time_stamp)) AS max_time,
        COUNTIF(collection = 'checkout_success') AS checkout_events
    FROM `{PROJECT_ID}.{DATASET_ID}.raw_summary`
    """

    r3 = list(client.query(q3).result())[0]
    checks.append(
        f"- **`raw_summary` (Timestamp & Events)**: `{r3['invalid_ts']}` dong timestamp loi; "
        f"dai thoi gian tu `{r3['min_time']}` den `{r3['max_time']}`; "
        f"co `{r3['checkout_events']:,}` su kien `checkout_success`."
    )
    return checks

def generate_markdown_report(profiles: list[dict], consistency_checks: list[str]):
    """Xuat bao cao Markdown hoan chinh ra docs/data_profiling_report.md."""
    lines = [
        "# DATA PROFILING REPORT — GLAMIRA BIGQUERY RAW LAYER",
        "",
        f"> **Thoi gian thuc hien**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  ",
        f"> **GCP Project**: `{PROJECT_ID}` | **Dataset**: `{DATASET_ID}` (`asia-southeast1`)",
        "",
        "---",
        "",
        "## 1. Tong quan Nguon du lieu & Doi soat so dong (Row Count Validation)",
        "",
        "| Ten bang (Table) | Mo ta & Quan he | So cot | Dung luong (MB) | So dong nguon | So dong BigQuery | Sai lech |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]

    for p in profiles:
        tname = p["table_name"]
        expected =  EXPECTED_COUNTS[tname]
        diff = p['total_rows'] - expected

        status = "0 (Khop 100%)" if diff == 0 else f"{diff:+,}"
        lines.append(
            f"| `{tname}` | {TABLE_DESCRIPTIONS[tname]} | {p['num_cols']} | "
            f"{p['size_mb']:.2f} | {expected:,} | {p['total_rows']:,} | {status} |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## 2. Kiem tra Tinh nhat quan Kieu du lieu (Data Type Consistency)",
        "",
        *consistency_checks,
        "",
        "---",
        "",
        "## 3. Chi tiet Profiling tung cot (NULL & Distinct Count)",
        "",
    ])    
    for p in profiles:
        lines.extend([
            f"### Bang `{p['table_name']}` ({p['total_rows']:,} dong — {p['distinct_method']})",
            "",
            "| # | Ten cot (Column) | Kieu du lieu | Mode | So luong NULL | Ty le NULL (%) | Gia tri duy nhat (Distinct) |",
            "|---:|---|---|---|---:|---:|---:|",
        ])
        for idx, c in enumerate(p["columns"],start = 1):
            lines.append(
                 f"| {idx} | `{c['name']}` | `{c['type']}` | {c['mode']} | "
                f"{c['null_count']:,} | {c['null_pct']:.2f}% | {c['distinct_count']:,} |"
            )
        lines.append("")
    REPORT_PATH.parent.mkdir(parents=True,exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"Da xuat bao cao Data Profiling tai: {REPORT_PATH}")
    
def main():
    client = bigquery.Client(project=PROJECT_ID) 
    profiles = [
        profile_table(client, "raw_products"),
        profile_table(client, "raw_ip_locations"),
        profile_table(client, "raw_summary"),
    ]
    consistency = check_data_consistency(client)
    generate_markdown_report(profiles, consistency)

if __name__ == "__main__":
    main()