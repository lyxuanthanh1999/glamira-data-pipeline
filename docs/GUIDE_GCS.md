# 📖 HƯỚNG DẪN CÁC LỆNH GOOGLE CLOUD PLATFORM (GCP & GCS)
> **Tài liệu tổng hợp các lệnh CLI chuẩn cho Data Engineer**  
> Dự án: **Glamira Project 06 — Data Pipeline & Storage**  
> GCP Project: `glamira-project-05` | Region: `asia-southeast1` (Singapore) / `asia-east1` (Taiwan)  
> GCS Bucket: `gs://glamira-raw-data-thanh-asia-se1`

---

## 📌 MỤC LỤC
1. [Quản lý Xác thực & Cấu hình (Authentication & Config)](#1-quản-lý-xác-thực--cấu-hình)
2. [Quản lý Máy ảo Compute Engine VM](#2-quản-lý-máy-ảo-compute-engine-vm)
3. [Quản lý Google Cloud Storage (GCS Bucket)](#3-quản-lý-google-cloud-storage-gcs-bucket)
4. [Tương tác GCS bằng Python SDK](#4-tương-tác-gcs-bằng-python-sdk)
5. [Lệnh BigQuery CLI (Chuẩn bị cho Phase 2)](#5-lệnh-bigquery-cli-cho-phase-2)

---

## 1. QUẢN LÝ XÁC THỰC & CẤU HÌNH

### 1.1. Đăng nhập CLI chính
Mở trình duyệt để đăng nhập tài khoản Google Cloud cho công cụ `gcloud`:
```bash
gcloud auth login
```

### 1.2. Cấp quyền Application Default Credentials (ADC) — *RẤT QUAN TRỌNG*
Lệnh này lưu file token trên máy để các thư viện Python (`google-cloud-storage`, `google-cloud-bigquery`) tự động có quyền đọc/ghi dữ liệu đám mây:
```bash
gcloud auth application-default login
```

### 1.3. Cài đặt và kiểm tra Project mặc định
```bash
# Đặt GCP project mặc định
gcloud config set project glamira-project-05

# Xem cấu hình hiện tại (Account, Project, Region)
gcloud config list
```

---

## 2. QUẢN LÝ MÁY ẢO COMPUTE ENGINE VM

Tên instance: `glamira-project-05` | Zone: `asia-east1-c`

### 2.1. Bật máy ảo VM (Khởi động)
```bash
gcloud compute instances start glamira-project-05 --zone=asia-east1-c
```

### 2.2. Tắt máy ảo VM (Tiết kiệm chi phí khi không dùng)
```bash
gcloud compute instances stop glamira-project-05 --zone=asia-east1-c
```

### 2.3. Xem danh sách và trạng thái máy ảo
```bash
gcloud compute instances list
```

### 2.4. Đăng nhập SSH vào máy ảo
```bash
gcloud compute ssh glamira-project-05 --zone=asia-east1-c
```

### 2.5. Tạo cầu nối Tunnel bảo mật cho MongoDB Compass (Port Forwarding)
Chuyển cổng `27017` từ VM về `localhost:27018` trên máy bạn:
```bash
gcloud compute start-iap-tunnel glamira-project-05 27017 --local-host-port=localhost:27018 --zone=asia-east1-c
```
*Kết nối Compass:* `mongodb://glamira_admin:Thanh9599%40%40%21@localhost:27018/?authSource=admin`

### 2.6. Copy file giữa máy tính và máy ảo (SCP)
```bash
# Copy file từ máy Mac lên VM
gcloud compute scp output/products_cleaned.csv glamira-project-05:~ --zone=asia-east1-c

# Copy file từ VM về máy Mac
gcloud compute scp glamira-project-05:~/dump/summary.parquet ./output/ --zone=asia-east1-c
```

---

## 3. QUẢN LÝ GOOGLE CLOUD STORAGE (GCS BUCKET)

Google cung cấp 2 công cụ: `gcloud storage` (thế hệ mới, tốc độ cao) và `gsutil` (cổ điển). Nên ưu tiên dùng `gcloud storage`.

### 3.1. Liệt kê danh sách Bucket
```bash
gcloud storage buckets list
# hoặc:
gsutil ls
```

### 3.2. Tạo Bucket mới (nếu chưa có)
```bash
# Cú pháp: gcloud storage buckets create gs://<TEN_BUCKET> --location=<REGION>
gcloud storage buckets create gs://glamira-raw-data-thanh-asia-se1 --location=asia-southeast1
```

### 3.3. Xem danh sách file trong Bucket
```bash
# Xem tất cả file trong bucket
gcloud storage ls --recursive gs://glamira-raw-data-thanh-asia-se1/

# Xem chi tiết kích thước và ngày sửa đổi
gcloud storage ls -l gs://glamira-raw-data-thanh-asia-se1/raw_layer/
```

### 3.4. Tải file từ máy lên GCS (Upload)
```bash
# Upload 1 file đơn lẻ
gcloud storage cp output/parquet/products.parquet gs://glamira-raw-data-thanh-asia-se1/raw_layer/products/products.parquet

# Upload cả thư mục (kèm cờ -r recursive)
gcloud storage cp -r output/parquet/ gs://glamira-raw-data-thanh-asia-se1/raw_layer/
```

### 3.5. Tải file từ GCS về máy (Download)
```bash
gcloud storage cp gs://glamira-raw-data-thanh-asia-se1/raw_layer/products/products.parquet ./output/
```

### 3.6. Xóa file hoặc thư mục trên GCS
```bash
# Xóa 1 file
gcloud storage rm gs://glamira-raw-data-thanh-asia-se1/raw_layer/products/products.parquet

# Xóa toàn bộ thư mục và nội dung bên trong (-r)
gcloud storage rm -r gs://glamira-raw-data-thanh-asia-se1/raw_layer/temp/
```

---

## 4. TƯƠNG TÁC GCS BẰNG PYTHON SDK

Thư viện: `google-cloud-storage`

```python
import time
from pathlib import Path
from google.cloud import storage

BUCKET_NAME = "glamira-raw-data-thanh-asia-se1"

def upload_file_to_gcs(local_path: Path, gcs_blob_name: str, bucket_name: str = BUCKET_NAME):
    """
    Tải file cục bộ lên GCS Bucket và đo tốc độ upload.
    """
    client = storage.Client()
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(gcs_blob_name)

    start_time = time.time()
    file_size_mb = local_path.stat().st_size / (1024 * 1024)

    # Thực hiện upload
    blob.upload_from_filename(str(local_path))

    duration = time.time() - start_time
    speed = file_size_mb / duration if duration > 0 else 0.0

    print(f"Uploaded {local_path.name} ({file_size_mb:.2f} MB) -> gs://{bucket_name}/{gcs_blob_name}")
    print(f"Thoi gian: {duration:.2f}s | Toc do: {speed:.2f} MB/s")
```

---

## 5. LỆNH BIGQUERY CLI (CHO PHASE 2)

### 5.1. Xem danh sách Dataset
```bash
bq ls
```

### 5.2. Tạo Dataset mới (khu vực Singapore: asia-southeast1)
```bash
bq mk --dataset --location=asia-southeast1 glamira-project-05:raw_glamira
```

### 5.3. Xem thông tin Dataset
```bash
bq show raw_glamira
```

### 5.4. Load trực tiếp file Parquet từ GCS vào BigQuery Table
```bash
bq load --source_format=PARQUET \
  raw_glamira.raw_products \
  gs://glamira-raw-data-thanh-asia-se1/raw_layer/products/products.parquet
```

