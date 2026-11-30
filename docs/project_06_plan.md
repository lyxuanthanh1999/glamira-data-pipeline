# 📋 KẾ HOẠCH DỰ ÁN PROJECT 06: DATA PIPELINE & STORAGE
> **Mục tiêu**: Xây dựng Data Pipeline tự động hóa (Automated ETL Pipeline) kết nối MongoDB/Storage -> Google Cloud Storage (GCS) -> Google Cloud Functions (Event Trigger) -> Google BigQuery (Raw Layer) -> Data Profiling Report.  
> **Thời lượng**: 2 tuần  
> **Kiến trúc cốt lõi**: Event-driven Architecture (Kiến trúc hướng sự kiện không máy chủ - Serverless)

---

## 🏗️ 1. KIẾN TRÚC TỔNG THỂ HỆ THỐNG (SYSTEM ARCHITECTURE)

```
[Dữ liệu nguồn]
 ├─ MongoDB (41.4M summary)
 ├─ ip_location_full.csv
 └─ products_cleaned.csv
       │
       ▼ [Bước 1: Export Script]
   Batch Extraction & Định dạng Parquet/JSONL
   (Ghi log chi tiết, xử lý lỗi OOM, nén Snappy)
       │
       ▼ [Bước 2: GCS Bucket]
   gs://glamira-raw-data-thanh-asia-se1/raw_layer/
       │
       ▼ (Sự kiện: google.storage.object.finalize)
[Bước 3: Cloud Function Trigger] (Serverless)
   - Bắt sự kiện file mới upload lên GCS
   - Tự động kích hoạt BigQuery Load Job
       │
       ▼ [Bước 4: BigQuery Raw Layer]
   Dataset: `raw_glamira`
    ├─ raw_summary (41.4M rows)
    ├─ raw_ip_locations (3.24M rows)
    └─ raw_products (18.8K rows)
       │
       ▼ [Bước 5: Data Profiling]
   Kiểm tra Schema, NULL %, Distinct Count, Type Consistency
   -> Xuất báo cáo docs/data_profiling_report.md
```

---

## 📅 2. LỘ TRÌNH 4 GIAI ĐOẠN & CÁC MICRO-CHECKPOINTS

### 🎯 GIAI ĐOẠN 1: THIẾT KẾ ĐỊNH DẠNG & THỬ NGHIỆM MẪU (4 Giờ) — ✅ HOÀN THÀNH
*Mục tiêu: Chọn định dạng file tối ưu (Parquet vs JSONL vs CSV), viết script trích xuất có Logging và Error Handling, test trên mẫu 10,000 dòng.*

- [x] **Checkpoint 1.1: Quyết định định dạng lưu trữ (Storage Format Decision)**
  - Đánh giá Parquet vs Avro/JSONL/CSV cho 3 bảng dữ liệu.
  - Chốt phương án: **Parquet (nén Snappy)** cho cả 3 nguồn dữ liệu (`products.parquet` giảm 70.3%, `ip_locations.parquet` giảm 81.7%).
- [x] **Checkpoint 1.2: Thiết kế Module Export có Logging & Batching**
  - Tạo file: `src/pipeline/export_to_gcs.py`
  - Tích hợp module `logging` chuẩn (ghi log cả Console và File `logs/export_to_gcs.log`).
  - Xây dựng cơ chế đọc theo từng mẻ (Streaming Chunks: 100,000 IP/batch; 1,000,000 summary docs/batch) để tránh tràn bộ nhớ RAM.
- [x] **Checkpoint 1.3: Thử nghiệm trích xuất mẫu (Sample Test)**
  - Đã xuất và upload thành công lên GCS: `products.parquet` (0.92 MB), `ip_locations.parquet` (27.20 MB - 3,239,628 IPs), và `summary_sample_10000.parquet` (0.89 MB).

---

### 🎯 GIAI ĐOẠN 2: THIẾT LẬP BIGQUERY RAW DATASET & SCHEMA (4 Giờ) — ✅ HOÀN THÀNH
*Mục tiêu: Định nghĩa cấu trúc bảng chuẩn cho tầng Raw trong BigQuery.*

- [x] **Checkpoint 2.1: Khởi tạo BigQuery Dataset**
  - Tạo dataset `raw_glamira` tại khu vực `asia-southeast1` (cùng region với GCS bucket để miễn phí truyền dữ liệu).
- [x] **Checkpoint 2.2: Định nghĩa Table Schemas**
  - `raw_products` (12 cột), `raw_ip_locations` (5 cột), `raw_summary` (31 cột — đã khóa cứng `SUMMARY_SCHEMA` trong `export_to_gcs.py` để đồng nhất giữa các file batch).
- [x] **Checkpoint 2.3: Viết script Load Job thủ công bằng Python**
  - Viết `src/pipeline/load_to_bigquery.py` sử dụng thư viện `google-cloud-bigquery`.
  - Đã test nạp thành công 3/3 bảng từ GCS vào BigQuery.

---

### 🎯 GIAI ĐOẠN 3: TỰ ĐỘNG HÓA VỚI CLOUD FUNCTIONS (AUTOMATED TRIGGER) (8 Giờ) — ✅ HOÀN THÀNH
*Mục tiêu: Xây dựng Event-driven Trigger — Cứ có file đẩy lên GCS là BigQuery tự động nạp.*

- [x] **Checkpoint 3.1: Viết mã nguồn Cloud Function**
  - Tạo thư mục: `src/gcs_to_bigquery/` gồm `main.py` và `requirements.txt`.
  - Logic hàm `trigger_bigquery_load(event, context)`:
    - Bắt tên file và đường dẫn GCS từ `event`.
    - Phân loại file (`products` & `ip_locations` dùng `WRITE_TRUNCATE`, `summary` dùng `WRITE_APPEND`).
    - Khởi tạo BigQuery `LoadJob` tự động và ghi log lên Cloud Logging.
- [x] **Checkpoint 3.2: Cấp quyền IAM (Service Account Permissions)**
  - Đã cấp quyền `roles/artifactregistry.reader` cho `service-<PROJECT_NUMBER>@gcf-admin-robot.iam.gserviceaccount.com`.
- [x] **Checkpoint 3.3: Deploy Cloud Function lên GCP**
  - Đã triển khai `trigger-bigquery-load` (Gen 1, Python 3.12, `asia-southeast1`, `ACTIVE`) với trigger `google.storage.object.finalize`.
- [x] **Checkpoint 3.4: Kiểm thử Trigger tự động**
  - Đã kiểm chứng thực tế trên GCS -> Cloud Function tự chạy (`status: 'ok'`): `raw_products` (18,868 dòng), `raw_ip_locations` (3,239,628 dòng), `raw_summary` (20,000 dòng mẫu).

---

### 🎯 GIAI ĐOẠN 4: THỰC THI END-TO-END & BÁO CÁO DATA PROFILING (4 Giờ) — 🔄 SẮP HOÀN TẤT (CÒN PUSH GITHUB)
*Mục tiêu: Đẩy toàn bộ dữ liệu 41.4M dòng vào pipeline, kiểm tra tính toàn vẹn và lập báo cáo Data Profiling.*

- [x] **Checkpoint 4.1: Chạy Full Pipeline nạp toàn bộ 3 nguồn dữ liệu**
  - [x] `raw_products`: **18,868 rows** (Sai lệch = 0)
  - [x] `raw_ip_locations`: **3,239,628 rows** (Sai lệch = 0)
  - [x] `raw_summary`: **41,432,473 rows** (Sai lệch = 0 — nạp tự động 42 parts qua Cloud Function)
  - [x] Đối chiếu số lượng dòng (Row Count Validation): Nguồn vs BigQuery chênh lệch = 0.
- [x] **Checkpoint 4.2: Thực hiện Data Profiling toàn diện trên BigQuery**
  - Đã viết `src/reports/data_profiling.py` đo lường:
    - Cấu trúc bảng (Table name, Column names, Data types, Modes).
    - Thống kê tỷ lệ giá trị `NULL` từng cột.
    - Thống kê số lượng giá trị duy nhất (`DISTINCT count` / `APPROX_COUNT_DISTINCT`).
    - Kiểm tra tính nhất quán của kiểu dữ liệu (Data type consistency: 0 giá âm, 0 timestamp lỗi, 3,238,153 IPv4).
- [x] **Checkpoint 4.3: Xuất tài liệu bàn giao `docs/data_profiling_report.md`**
  - Đã xuất hoàn chỉnh [docs/data_profiling_report.md](file:///Users/lyxuanthanh/Documents/DataEngineer/Project5/docs/data_profiling_report.md).
- [ ] **Checkpoint 4.4: Git Commit, Push & Hoàn tất sản phẩm nộp**
  - Đẩy toàn bộ mã nguồn pipeline, Cloud Functions và tài liệu lên GitHub.

---

## 📦 3. DANH MỤC SẢN PHẨM NỘP (DELIVERABLES)
1. **Mã nguồn Pipeline**:
   - [x] `src/pipeline/export_to_gcs.py`: Trích xuất dữ liệu theo batch lên GCS kèm Logging.
   - [x] `src/pipeline/load_to_bigquery.py`: Script nạp BigQuery độc lập.
2. **Cloud Function Trigger**:
   - [x] `src/gcs_to_bigquery/main.py`: Tự động nạp dữ liệu khi GCS có file mới.
   - [x] `src/gcs_to_bigquery/requirements.txt`.
3. **BigQuery Tables (Tầng Raw)**:
   - [x] `raw_glamira.raw_products` (18,868 rows)
   - [x] `raw_glamira.raw_ip_locations` (3,239,628 rows)
   - [x] `raw_glamira.raw_summary` (41,432,473 rows)
4. **Báo cáo Data Profiling**:
   - [x] `docs/data_profiling_report.md`

