import sys
import time
import logging
from pathlib import Path
from google.cloud import bigquery

BASE_DIR = Path(__file__).resolve().parent.parent.parent
LOGS_DIR = BASE_DIR / "logs"

PROJECT_ID = "glamira-project-05"
DATASET_ID = "raw_glamira"
BUCKET_NAME = "glamira-raw-data-thanh-asia-se1"

def setup_logger():
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOGS_DIR / "load_to_bigquery.log"

    logger  = logging.getLogger("LoadToBigQuery")
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        formatter = logging.Formatter(
            fmt="%(asctime)s [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setFormatter(formatter)
        logger.addHandler(fh)
        ch = logging.StreamHandler(sys.stdout)
        ch.setFormatter(formatter)
        logger.addHandler(ch)
    return logger
        
logger = setup_logger()

def load_parquet_to_bigquery(
    gcs_url: str,
    table_name: str,
    write_truncate: bool = True
)->bool:
    """"""
    client = bigquery.Client(project=PROJECT_ID)
    table_id = f"{PROJECT_ID}.{DATASET_ID}.{table_name}"

    logger.info(f" Bắt đầu nạp: {gcs_url} -> {table_id} ... ")
    start_time = time.time()

    job_config = bigquery.LoadJobConfig(
        source_format = bigquery.SourceFormat.PARQUET,
        write_disposition = (
            bigquery.WriteDisposition.WRITE_TRUNCATE
            if write_truncate
            else bigquery.WriteDisposition.WRITE_APPEND
        ),
        autodetect=True
    )
    try:
        # Bắt đầu Load Job không đồng bộ (Asynchronous)
        load_job = client.load_table_from_uri(
            gcs_url, table_id, job_config= job_config
        )
        # Chờ Job hoàn tất
        load_job.result()

        # Lấy thông tin bảng sau khi nạp để kiểm tra số dòng
        destination_table = client.get_table(table_id)
        elapsed_time = time.time() - start_time

        logger.info(
            f"Nạp thành công bảng '{table_name}': "
            f"{destination_table.num_rows:,} dòng, {len(destination_table.schema)} cột "
            f"trong {elapsed_time:.2f}s"
        )
        return True
    except Exception as e:
        logger.error(f"Lỗi khi nạp bảng '{table_name}' từ {gcs_url}: {e}")
        return False

if __name__ == "__main__":
     #Danh sách 3 bảng cần nạp theo đề bài Project 06
    tasks = [
        {
            "name": "raw_products",
            "uri": f"gs://{BUCKET_NAME}/raw_layer/products/products.parquet"
        },
        {
            "name": "raw_ip_locations",
            "uri": f"gs://{BUCKET_NAME}/raw_layer/ip_locations/ip_locations.parquet"
        },
        {
            "name": "raw_summary",
            "uri": f"gs://{BUCKET_NAME}/raw_layer/summary/summary_sample_10000.parquet"
        }
    ]

    success_count = 0
    for task in tasks:
        ok = load_parquet_to_bigquery(gcs_url = task["uri"], table_name=task["name"])
        if ok : 
            success_count += 1
    logger.info(f"=== HOÀN TẤT NẠP {success_count}/{len(tasks)} BẢNG VÀO BIGQUERY ===")
    

