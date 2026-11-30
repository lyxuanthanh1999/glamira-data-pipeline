# DATA PROFILING REPORT — GLAMIRA BIGQUERY RAW LAYER

> **Thoi gian thuc hien**: 2026-11-30 15:57:48  
> **GCP Project**: `glamira-project-05` | **Dataset**: `raw_glamira` (`asia-southeast1`)

---

## 1. Tong quan Nguon du lieu & Doi soat so dong (Row Count Validation)

| Ten bang (Table) | Mo ta & Quan he | So cot | Dung luong (MB) | So dong nguon | So dong BigQuery | Sai lech |
|---|---|---:|---:|---:|---:|---:|
| `raw_products` | Danh muc san pham Glamira da lam sach gia (PK: `product_id`). | 12 | 3.31 | 18,868 | 18,868 | 0 (Khop 100%) |
| `raw_ip_locations` | Bang tra cuu dia ly IP2Location cho toan bo IP duy nhat (PK: `ip`). | 5 | 161.01 | 3,239,628 | 3,239,628 | 0 (Khop 100%) |
| `raw_summary` | Du lieu clickstream tho 41.4M su kien (FK: `ip` -> `raw_ip_locations.ip`, `product_id` -> `raw_products.product_id`). | 31 | 22671.79 | 41,432,473 | 41,432,473 | 0 (Khop 100%) |

---

## 2. Kiem tra Tinh nhat quan Kieu du lieu (Data Type Consistency)

- **`raw_products` (Gia san pham)**: `0` san pham gia am; `84` san pham khong co gia (khop voi `products_missing_price.csv`).
- **`raw_ip_locations` (Dinh dang IP)**: `3,238,153` IPv4 hop le, `1,475` IPv6/dinh dang khac.
- **`raw_summary` (Timestamp & Events)**: `0` dong timestamp loi; dai thoi gian tu `2020-04-01 00:00:01+00:00` den `2020-06-04 10:21:32+00:00`; co `26,079` su kien `checkout_success`.

---

## 3. Chi tiet Profiling tung cot (NULL & Distinct Count)

### Bang `raw_products` (18,868 dong — EXACT COUNT(DISTINCT))

| # | Ten cot (Column) | Kieu du lieu | Mode | So luong NULL | Ty le NULL (%) | Gia tri duy nhat (Distinct) |
|---:|---|---|---|---:|---:|---:|
| 1 | `product_id` | `STRING` | NULLABLE | 0 | 0.00% | 18,868 |
| 2 | `product_name` | `STRING` | NULLABLE | 38 | 0.20% | 18,770 |
| 3 | `category` | `STRING` | NULLABLE | 38 | 0.20% | 513 |
| 4 | `original_price` | `FLOAT` | NULLABLE | 84 | 0.45% | 5,353 |
| 5 | `discounted_price` | `FLOAT` | NULLABLE | 84 | 0.45% | 6,827 |
| 6 | `discount_percent` | `FLOAT` | NULLABLE | 0 | 0.00% | 3 |
| 7 | `currency` | `STRING` | NULLABLE | 84 | 0.45% | 10 |
| 8 | `url` | `STRING` | NULLABLE | 0 | 0.00% | 18,868 |
| 9 | `crawled_at` | `STRING` | NULLABLE | 0 | 0.00% | 11,613 |
| 10 | `status` | `STRING` | NULLABLE | 0 | 0.00% | 1 |
| 11 | `description` | `STRING` | NULLABLE | 16,726 | 88.65% | 2,142 |
| 12 | `sku` | `FLOAT` | NULLABLE | 18,868 | 100.00% | 0 |

### Bang `raw_ip_locations` (3,239,628 dong — EXACT COUNT(DISTINCT))

| # | Ten cot (Column) | Kieu du lieu | Mode | So luong NULL | Ty le NULL (%) | Gia tri duy nhat (Distinct) |
|---:|---|---|---|---:|---:|---:|
| 1 | `ip` | `STRING` | NULLABLE | 0 | 0.00% | 3,239,628 |
| 2 | `country_code` | `STRING` | NULLABLE | 0 | 0.00% | 222 |
| 3 | `country_name` | `STRING` | NULLABLE | 0 | 0.00% | 222 |
| 4 | `region_name` | `STRING` | NULLABLE | 0 | 0.00% | 2,248 |
| 5 | `city_name` | `STRING` | NULLABLE | 0 | 0.00% | 49,343 |

### Bang `raw_summary` (41,432,473 dong — APPROX_COUNT_DISTINCT)

| # | Ten cot (Column) | Kieu du lieu | Mode | So luong NULL | Ty le NULL (%) | Gia tri duy nhat (Distinct) |
|---:|---|---|---|---:|---:|---:|
| 1 | `_id` | `STRING` | NULLABLE | 0 | 0.00% | 41,503,608 |
| 2 | `time_stamp` | `INTEGER` | NULLABLE | 0 | 0.00% | 5,469,873 |
| 3 | `ip` | `STRING` | NULLABLE | 0 | 0.00% | 3,231,048 |
| 4 | `user_agent` | `STRING` | NULLABLE | 0 | 0.00% | 207,533 |
| 5 | `resolution` | `STRING` | NULLABLE | 240 | 0.00% | 6,227 |
| 6 | `user_id_db` | `STRING` | NULLABLE | 0 | 0.00% | 30,956 |
| 7 | `device_id` | `STRING` | NULLABLE | 0 | 0.00% | 7,777,105 |
| 8 | `api_version` | `STRING` | NULLABLE | 0 | 0.00% | 1 |
| 9 | `store_id` | `STRING` | NULLABLE | 0 | 0.00% | 86 |
| 10 | `local_time` | `STRING` | NULLABLE | 240 | 0.00% | 3,124,559 |
| 11 | `show_recommendation` | `STRING` | NULLABLE | 7,766,848 | 18.75% | 142 |
| 12 | `current_url` | `STRING` | NULLABLE | 0 | 0.00% | 16,172,394 |
| 13 | `referrer_url` | `STRING` | NULLABLE | 0 | 0.00% | 3,576,569 |
| 14 | `email_address` | `STRING` | NULLABLE | 397 | 0.00% | 31,379 |
| 15 | `recommendation` | `STRING` | NULLABLE | 30,488,114 | 73.59% | 1 |
| 16 | `utm_source` | `STRING` | NULLABLE | 30,488,114 | 73.59% | 7 |
| 17 | `utm_medium` | `STRING` | NULLABLE | 30,488,114 | 73.59% | 82 |
| 18 | `collection` | `STRING` | NULLABLE | 0 | 0.00% | 27 |
| 19 | `product_id` | `STRING` | NULLABLE | 19,189,753 | 46.32% | 19,443 |
| 20 | `option` | `STRING` | NULLABLE | 7,131,924 | 17.21% | 824,542 |
| 21 | `order_id` | `STRING` | NULLABLE | 41,317,854 | 99.72% | 26,069 |
| 22 | `cart_products` | `STRING` | NULLABLE | 40,974,777 | 98.90% | 115,551 |
| 23 | `cat_id` | `STRING` | NULLABLE | 41,432,215 | 100.00% | 37 |
| 24 | `collect_id` | `STRING` | NULLABLE | 29,389,367 | 70.93% | 62 |
| 25 | `viewing_product_id` | `STRING` | NULLABLE | 39,443,421 | 95.20% | 16,995 |
| 26 | `recommendation_product_id` | `STRING` | NULLABLE | 41,214,773 | 99.47% | 9,703 |
| 27 | `recommendation_clicked_position` | `STRING` | NULLABLE | 41,253,247 | 99.57% | 1 |
| 28 | `price` | `STRING` | NULLABLE | 41,245,883 | 99.55% | 28,757 |
| 29 | `currency` | `STRING` | NULLABLE | 41,245,883 | 99.55% | 85 |
| 30 | `is_paypal` | `STRING` | NULLABLE | 41,431,164 | 100.00% | 1 |
| 31 | `key_search` | `STRING` | NULLABLE | 41,357,273 | 99.82% | 31,870 |
