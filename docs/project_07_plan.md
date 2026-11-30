# 📋 KẾ HOẠCH DỰ ÁN PROJECT 07: DATA TRANSFORMATION & VISUALIZATION
> **Mục tiêu**: Xây dựng tầng Data Transformation chuẩn Star Schema bằng **dbt** trên **BigQuery**, bảo mật dữ liệu nhạy cảm (**PII Data Masking**), kiểm thử chất lượng (**dbt tests**), tối ưu truy vấn và trực quan hóa Dashboard trên **Looker / Looker Studio**.  
> **Nguồn đầu vào**: BigQuery Raw Layer (`raw_glamira.raw_summary`, `raw_products`, `raw_ip_locations`) từ Project 06.  
> **Tổng thời lượng ước tính**: ~44 giờ (6 Giai đoạn).

---

## 🏗️ 1. KIẾN TRÚC TỔNG THỂ PROJECT 07 (ELT ARCHITECTURE)

```text
[BigQuery Raw Layer: raw_glamira]
  ├─ raw_summary (41.4M rows -> lọc 26,079 checkout_success)
  ├─ raw_ip_locations (3.24M rows)
  └─ raw_products (18.8K rows)
        │
        ▼ [dbt Staging Layer: stg_glamira (Views)]
    - Làm sạch tên cột, ép kiểu chuẩn, giải nén JSON cart_products
    - Xử lý giá tiền Châu Âu, tỷ giá ngoại tệ (dbt seed: fx_rates)
    - Hash/Chuẩn hóa định danh
        │
        ▼ [dbt Mart Layer: mart_glamira (Tables — Star Schema)]
    - Fact: fact_sales_order_detail (Partitioned by order_date, Clustered)
    - Dims: dim_product, dim_location, dim_customer, dim_date
        │
        ├──► [dbt Tests & Docs]: unique, not_null, relationships, lineage graph
        ├──► [PII Data Masking]: SHA256 + BigQuery Policy Tags (email_address, ip)
        │
        ▼ [Visualization: Looker Studio]
    - Revenue Analysis | Geographic Distribution | Time Trends | Product Performance
```

---

## 📅 2. LỘ TRÌNH 6 GIAI ĐOẠN & MICRO-CHECKPOINTS

### 🎯 GIAI ĐOẠN 1: DBT SETUP & KẾT NỐI BIGQUERY (2 Giờ)
*Mục tiêu: Cài đặt `dbt-bigquery` trong môi trường `uv`, cấu hình `profiles.yml` và kết nối thành công tới GCP Project `glamira-project-05`.*

- [ ] **Checkpoint 1.1: Cài đặt `dbt-bigquery` bằng `uv`**
  - Chạy `uv add dbt-bigquery` và kiểm tra phiên bản `dbt --version`.
- [ ] **Checkpoint 1.2: Khởi tạo cấu trúc dbt project**
  - Chạy `dbt init glamira_dbt` (hoặc tạo thư mục `glamira_dbt/` với `models/staging/`, `models/mart/`, `seeds/`, `tests/`).
- [ ] **Checkpoint 1.3: Cấu hình kết nối BigQuery (`~/.dbt/profiles.yml`)**
  - Chọn `method: oauth` (tái sử dụng ADC đã đăng nhập), `project: glamira-project-05`, `location: asia-southeast1`, `dataset: stg_glamira`.
  - Chạy `dbt debug` hiển thị `All checks passed!`.

---

### 🎯 GIAI ĐOẠN 2: DATA MODELING — THIẾT KẾ STAR SCHEMA (10 Giờ)
*Mục tiêu: Thiết kế mô hình chiều (Dimensional Model) theo đúng chuẩn Naming & Data Type của đề bài và gửi cho mentor Duy duyệt.*

- [ ] **Checkpoint 2.1: Xác định Grain (Độ mịn) & Bảng Fact**
  - Nguồn: Các bản ghi `collection = 'checkout_success'` trong `raw_summary`, giải nén mảng `cart_products` (`UNNEST`).
  - Bảng Fact: **`fact_sales_order_detail`** (1 dòng = 1 sản phẩm trong 1 đơn hàng).
  - Measures: `order_qty` (`INT64`), `unit_price` (`DECIMAL(18,2)`), `sales_amount` (`DECIMAL(18,2)`), `sales_amount_usd` (`DECIMAL(18,2)`), `is_paypal` (`BOOL`).
- [ ] **Checkpoint 2.2: Thiết kế các bảng Dimension (5W1H)**
  - **`dim_customer`** *(Who)*: `customer_key` (`INT64`), `customer_id`, `email_address` *(PII)*, `device_id`.
  - **`dim_product`** *(What)*: `product_key` (`INT64`), `product_id`, `product_name`, `category_name`, `original_price`, `discounted_price`, `discount_pct`, `currency_code`, `product_description`.
  - **`dim_location`** *(Where)*: `location_key` (`INT64`), `ip_address` *(PII)*, `country_code`, `country_name`, `region_name`, `city_name`.
  - **`dim_date`** *(When)*: `date_key` (`INT64`, dạng `YYYYMMDD`), `full_date` (`DATE`), `day_of_week`, `month_number`, `month_name`, `quarter_number`, `year_number`, `is_weekend`.
  - **`dim_store`** *(How / Context — tuỳ chọn)*: `store_key` (`INT64`), `store_id`, `utm_source`, `utm_medium`.
- [ ] **Checkpoint 2.3: Vẽ sơ đồ ERD & Kiểm tra Naming Conventions**
  - Tuân thủ quy tắc: `<entity>_key` kiểu `INT64` (dùng `ABS(FARM_FINGERPRINT(...))`), `_name` cho text, `is_`/`has_` cho boolean, comma-before-column trong SQL.
  - **Gửi bản thiết kế Data Model (ERD + Schema) cho mentor Duy duyệt!**

---

### 🎯 GIAI ĐOẠN 3: IMPLEMENT DATA TRANSFORMATION & TESTS (20 Giờ)
*Mục tiêu: Viết SQL transformations qua 2 tầng Staging -> Mart trong dbt và kiểm thử chất lượng dữ liệu tự động.*

- [ ] **Checkpoint 3.1: Khai báo Sources & Seeds**
  - Tạo `models/staging/_sources.yml` trỏ tới `raw_glamira` (`raw_summary`, `raw_products`, `raw_ip_locations`).
  - Tạo `seeds/fx_rates.csv` chứa bảng tỷ giá quy đổi các đồng tiền (`EUR`, `CHF`, `GBP`, `SEK`, `AUD`, `USD`...) về USD và chạy `dbt seed`.
- [ ] **Checkpoint 3.2: Xây dựng tầng Staging (`models/staging/`)**
  - `stg_products.sql`: Làm sạch tên cột, chuẩn hóa kiểu `NUMERIC(18,2)`.
  - `stg_ip_locations.sql`: Chuẩn hóa tên cột (`country_name`, `region_name`, `city_name`).
  - `stg_checkout_orders.sql`: Lọc `collection = 'checkout_success'`, `UNNEST(JSON_EXTRACT_ARRAY(cart_products))`, tách `product_id`, `amount`, `price` (dọn định dạng châu Âu), chuyển `time_stamp` sang `TIMESTAMP` / `DATE`.
- [ ] **Checkpoint 3.3: Xây dựng tầng Mart (`models/mart/`)**
  - Tạo các bảng Dimension: `dim_product.sql`, `dim_location.sql`, `dim_customer.sql`, `dim_date.sql`.
  - Tạo bảng Fact: `fact_sales_order_detail.sql` (cấu hình BigQuery `partition_by={"field": "order_date", "data_type": "date"}` và `cluster_by=["product_key", "location_key"]`).
  - Chạy `dbt run` tạo toàn bộ bảng thành công trên BigQuery.
- [ ] **Checkpoint 3.4: Viết dbt Data Tests**
  - Generic tests trong `schema.yml`: `unique`, `not_null` cho toàn bộ Primary Key (`*_key`), `relationships` kiểm tra khóa ngoại từ `fact_sales_order_detail` về các bảng `dim_*`.
  - Singular tests trong `tests/`: Kiểm tra `sales_amount < 0` hoặc `order_qty <= 0`.
  - Chạy `dbt test` đạt **100% PASS**.

---

### 🎯 GIAI ĐOẠN 4: PII DATA MASKING (4 Giờ)
*Mục tiêu: Bảo vệ thông tin định danh cá nhân (PII) trước khi cho người dùng/Dashboard truy cập.*

- [ ] **Checkpoint 4.1: Kiểm kê cột chứa PII**
  - Xác định các cột nhạy cảm: `email_address`, `ip` (`ip_address`), `user_id_db`.
- [ ] **Checkpoint 4.2: Áp dụng Data Masking trên BigQuery & dbt**
  - Cách 1 (Trong dbt): Dùng hàm băm `TO_HEX(SHA256(...))` cho `email_address` / `ip` khi tạo bản public/analytics view.
  - Cách 2 (Trên BigQuery Governance): Tạo **Taxonomy & Policy Tag** trong BigQuery Data Catalog, cấu hình **Dynamic Data Masking Rule** (ví dụ `SHA256` hoặc `Email mask` hoặc `Default masking value`) và gắn Policy Tag lên cột `email_address` của `dim_customer`.

---

### 🎯 GIAI ĐOẠN 5: DASHBOARD CREATION TRÊN LOOKER STUDIO (4 Giờ)
*Mục tiêu: Kết nối Looker Studio vào dataset `mart_glamira` trên BigQuery và xây dựng Dashboard kinh doanh hoàn chỉnh.*

- [ ] **Checkpoint 5.1: Kết nối BigQuery $\rightarrow$ Looker Studio**
  - Tạo Data Source nối bảng `fact_sales_order_detail` join với `dim_product`, `dim_location`, `dim_date`, `dim_customer`.
- [ ] **Checkpoint 5.2: Xây dựng 4 nhóm biểu đồ cốt lõi**
  - **Revenue Analysis**: Tổng doanh thu (USD), Tổng số đơn hàng, Giá trị đơn trung bình (AOV), tỷ trọng phương thức thanh toán (`is_paypal`).
  - **Geographic Distribution**: Bản đồ Geo Map + Top 10 Quốc gia / Thành phố mang lại doanh thu cao nhất.
  - **Time-based Trends**: Biểu đồ đường (Time Series) doanh thu & số đơn theo ngày / tháng / cuối tuần vs ngày thường (`is_weekend`).
  - **Product Performance**: Top 10 sản phẩm & danh mục bán chạy nhất theo doanh thu và số lượng.

---

### 🎯 GIAI ĐOẠN 6: DOCUMENTATION, OPTIMIZATION & DELIVERABLES (4 Giờ)
*Mục tiêu: Hoàn thiện tài liệu mô tả mô hình, tối ưu truy vấn và nộp bài lên GitHub.*

- [ ] **Checkpoint 6.1: Tài liệu hóa với dbt Docs**
  - Bổ sung `description` đầy đủ cho mọi model và column trong `schema.yml`.
  - Chạy `dbt docs generate` để tạo Data Dictionary & Lineage Graph.
- [ ] **Checkpoint 6.2: Kiểm tra tối ưu hóa (Optimization)**
  - Xác minh `fact_sales_order_detail` đã bật **Partitioning** theo `order_date` và **Clustering**; tầng Staging dùng `view` và tầng Mart dùng `table`.
- [ ] **Checkpoint 6.3: Viết User Guide & Push GitHub**
  - Cập nhật `README.md` (hướng dẫn chạy `dbt seed`, `dbt run`, `dbt test`, link Looker Dashboard, ảnh chụp ERD & Dashboard) và `git push`.

---

## 📦 3. DANH MỤC SẢN PHẨM NỘP (DELIVERABLES)
- [ ] **dbt Models**: `models/staging/*.sql`, `models/mart/*.sql`
- [ ] **dbt Tests**: `schema.yml` generic tests + `tests/*.sql` singular tests (`dbt test` 100% pass)
- [ ] **PII Data Masking**: Cấu hình BigQuery Policy Tags / Hashing
- [ ] **Looker Dashboard**: Link/ảnh chụp 4 trang phân tích hoàn chỉnh
- [ ] **Documentation & GitHub**: ERD (duyệt với Duy), dbt docs, User Guide trên GitHub

