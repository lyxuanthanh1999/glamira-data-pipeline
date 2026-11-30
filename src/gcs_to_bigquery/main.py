
import logging
from google.cloud import bigquery

# Cấu hình log chuẩn để hiển thị trên Google Cloud Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("GCS_To_BigQuery_Trigger")
PROJECT_ID = "glamira-project-05"
DATASET_ID = "raw_glamira"

# Ánh xạ thư mục GCS -> (Tên bảng BigQuery đích, Chế độ ghi)
TABLE_ROUTING = {
    "raw_layer/products/": ("raw_products", bigquery.WriteDisposition.WRITE_TRUNCATE),
    "raw_layer/ip_locations/": ("raw_ip_locations", bigquery.WriteDisposition.WRITE_TRUNCATE),
    "raw_layer/summary/": ("raw_summary", bigquery.WriteDisposition.WRITE_APPEND),
}

def resolve_target_table(file_name: str):
    """Kiểm tra đường dẫn file trên GCS để trả về (table_name, write_disposition)."""
    for prefix, target in TABLE_ROUTING.items():
        if file_name.startswith(prefix):
            return target
    return None, None

def trigger_bigquery_load(event, context):
    # Detect new file in GCS
    bucket_name = event.get("bucket")
    file_name = event.get("name", "")
    logger.info(f"Phat hien su kien file moi: gs://{bucket_name}/{file_name}")

    if not file_name.endswith(".parquet"):
        logger.info(f"Bo qua file khong phai Parquet: {file_name}")
        return
    
    table_name, write_disposition = resolve_target_table(file_name)
    if not table_name:
        logger.info(f"Bo qua file khong thuoc thu muc raw_layer da cau hinh: {file_name}")
        return

    gcs_uri = f"gs://{bucket_name}/{file_name}"
    table_id = f"{PROJECT_ID}.{DATASET_ID}.{table_name}"

    logger.info(f"Bat dau nap {gcs_uri} -> {table_id} (che do: {write_disposition})")

    client = bigquery.Client(project=PROJECT_ID)
    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.PARQUET,
        write_disposition=write_disposition,
        autodetect=True,
    )

    try:
        load_job = client.load_table_from_uri(gcs_uri, table_id, job_config=job_config)
        load_job.result()  # Đợi job chạy xong trên BigQuery
        # 3. Log results
        destination_table = client.get_table(table_id)
        logger.info(
            f"THANH CONG - Job ID: {load_job.job_id} | "
            f"Da nap {load_job.output_rows:,} dong vao {table_id} | "
            f"Tong so dong hien tai: {destination_table.num_rows:,}"
        )
    except Exception as e:
        logger.error(f"THAT BAI khi nap {gcs_uri} vao {table_id}: {e}")
        raise

if __name__ == "__main__":
    # Giả lập event mà Google Cloud Storage sẽ gửi vào Cloud Function
    mock_event = {
        "bucket": "glamira-raw-data-thanh-asia-se1",
        "name": "raw_layer/products/products.parquet",
    }
    trigger_bigquery_load(mock_event, None)