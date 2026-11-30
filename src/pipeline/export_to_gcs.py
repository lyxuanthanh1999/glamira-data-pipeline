from google.cloud.bigquery import schema
import bson
import tarfile
import json
import sys
import time
import logging
import pandas as pd
from pathlib import Path
import pyarrow as pa
import pyarrow.parquet as pq
from google.cloud import storage

BASE_DIR = Path(__file__).resolve().parent.parent.parent
OUTPUT_DIR = BASE_DIR / "output"
PARQUET_DIR = BASE_DIR / "output" / "parquet"
LOGS_DIR = BASE_DIR / "logs"

def setup_logger():
    """
    Yêu cầu:
    - Tạo thư mục logs/ nếu chưa có
    - Tạo logger tên là 'ExportToGCS' ở level INFO
    - Thêm 2 handler: 
        + FileHandler ghi vào logs/export_to_gcs.log
        + StreamHandler in ra màn hình console
    - Format log: '%(asctime)s [%(levelname)s] %(message)s'
    - Trả về đối tượng logger
    """
    LOGS_DIR.mkdir(parents=True,exist_ok=True)
    log_file = LOGS_DIR/"export_to_gcs.log"

    logger = logging.getLogger("ExportToGCS")
    logger.setLevel(logging.INFO)


    if not logger.handlers:
        formatter = logging.Formatter(
            fmt="%(asctime)s [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )

        fh = logging.FileHandler(log_file,encoding="utf-8")
        fh.setFormatter(formatter)
        logger.addHandler(fh)


        ch = logging.StreamHandler(sys.stdout)  
        ch.setFormatter(formatter)
        logger.addHandler(ch)

    return logger

logger = setup_logger()

def export_products():
    """ Chuyển đổi products_cleaned.csv sang products.parquet"""
    input_csv = OUTPUT_DIR /"products_cleaned.csv"
    if not input_csv.exists():
        logger.error(f"Không tìm thấy file nguồn : {input_csv}")
        return None

    PARQUET_DIR.mkdir(parents=True,exist_ok=True)
    output_parquet = PARQUET_DIR/"products.parquet"

    start_time = time.time()
    # Đọc CSV bằng pandas
    df = pd.read_csv(input_csv)

    # Chuẩn hoá kiểu dữ liệu
    df["product_id"] = df["product_id"].astype(str)
    if "original_price" in df.columns:
        df["original_price"] = pd.to_numeric(df["original_price"], errors="coerce")
    if "discounted_price" in df.columns:
        df["discounted_price"] = pd.to_numeric(df["discounted_price"], errors="coerce")
    
    # Chuyển đổi sang PyArrow Table và lưu thành Parquet nén Snappy
    table = pa.Table.from_pandas(df)
    pq.write_table(table,output_parquet,compression="snappy")

    csv_size_mb =  input_csv.stat().st_size / (1024*1024)
    parquet_size_mb = output_parquet.stat().st_size / (1024*1024)

    ratio = (1-(parquet_size_mb/csv_size_mb))*100 if csv_size_mb > 0 else 0.0

    logger.info(
        f"Xuat thanh cong {len(df):,} san pham -> {output_parquet.name} "
        f"({parquet_size_mb:.2f} MB, giam {ratio:.1f}% so voi CSV {csv_size_mb:.2f} MB) "
        f"trong {time.time() - start_time:.2f}s"
    )
    return output_parquet


def export_ip_locations(batch_size:int=100000):
    """
    Chuyển đổi ip_location_full.csv (2M+ dòng) sang ip_locations.parquet
    sử dụng cơ chế Streaming Chunks để tối ưu RAM.
    """
    input_csv = OUTPUT_DIR / "ip_location_full.csv"
    if not input_csv.exists():
        logger.error(f"Không tìm thấy file nguồn: {input_csv}")
        return None

    PARQUET_DIR.mkdir(parents=True, exist_ok=True)
    output_parquet = PARQUET_DIR / "ip_locations.parquet"

    start_time = time.time()

    schema = pa.schema([
        ("ip",pa.string()),
        ("country_code",pa.string()),
        ("country_name",pa.string()),
        ("region_name", pa.string()),
        ("city_name", pa.string())
    ])
    writer = None
    total_rows = 0

    try:
        writer = pq.ParquetWriter(output_parquet, schema, compression="snappy")

        for chunk_df in pd.read_csv(input_csv,chunksize=batch_size, dtype='str'):
            chunk_df = chunk_df.fillna("")

            table = pa.Table.from_pandas(chunk_df, schema=schema, preserve_index = False)
            writer.write_table(table)

            total_rows += len(chunk_df)

        csv_size_mb = input_csv.stat().st_size / (1024 * 1024)
        parquet_size_mb = output_parquet.stat().st_size / (1024 * 1024)
        ratio = (1 - (parquet_size_mb / csv_size_mb)) * 100 if csv_size_mb > 0 else 0.0
        logger.info(
            f"Xuat thanh cong {total_rows:,} IP -> {output_parquet.name} "
            f"({parquet_size_mb:.2f} MB, giam {ratio:.1f}% so voi CSV {csv_size_mb:.2f} MB) "
            f"trong {time.time() - start_time:.2f}s"
        )
        return output_parquet


    except Exception as e:
        logger.error(f"Lỗi khi xuất IP locations: {e}")
        return None
    finally:
        if writer:
            writer.close()

GCS_BUCKET_NAME = "glamira-raw-data-thanh-asia-se1"
def upload_to_gcs(local_file_path:Path,destination_blob_name:str,bucket_name:str=GCS_BUCKET_NAME)->bool:
    if not local_file_path.exists():
            logger.error(f"Không tìm thấy file để upload: {local_file_path}")
            return False
    start_time = time.time()
    file_size_mb = local_file_path.stat().st_size / (1024 * 1024)
    logger.info(f" Bắt đầu upload '{local_file_path.name}' ({file_size_mb:.2f} MB) -> gs://{bucket_name}/{destination_blob_name}")
    try:
        
        client = storage.Client()
        bucket = client.bucket(bucket_name)
        blob = bucket.blob(destination_blob_name)

        blob.upload_from_filename(str(local_file_path))
        elapsed_time = time.time() - start_time
        speed_mb_s = file_size_mb / elapsed_time if elapsed_time > 0 else 0.0
        
        logger.info(
            f"Upload thanh cong '{local_file_path.name}' "
            f"trong {elapsed_time:.2f}s (Toc do: {speed_mb_s:.2f} MB/s)"
        )
        return True
    except Exception as e:
        logger.error(f"Loi khi upload '{local_file_path.name}' len GCS: {e}")
        return False



SUMMARY_SCHEMA = pa.schema([
    ("_id", pa.string()),
    ("time_stamp", pa.int64()),
    ("ip", pa.string()),
    ("user_agent", pa.string()),
    ("resolution", pa.string()),
    ("user_id_db", pa.string()),
    ("device_id", pa.string()),
    ("api_version", pa.string()),
    ("store_id", pa.string()),
    ("local_time", pa.string()),
    ("show_recommendation", pa.string()),
    ("current_url", pa.string()),
    ("referrer_url", pa.string()),
    ("email_address", pa.string()),
    ("recommendation", pa.string()),
    ("utm_source", pa.string()),
    ("utm_medium", pa.string()),
    ("collection", pa.string()),
    ("product_id", pa.string()),
    ("option", pa.string()),
    ("order_id", pa.string()),
    ("cart_products", pa.string()),
    ("cat_id", pa.string()),
    ("collect_id", pa.string()),
    ("viewing_product_id", pa.string()),
    ("recommendation_product_id", pa.string()),
    ("recommendation_clicked_position", pa.string()),
    ("price", pa.string()),
    ("currency", pa.string()),
    ("is_paypal", pa.string()),
    ("key_search", pa.string()),
])
SUMMARY_COLS = [field.name for field in SUMMARY_SCHEMA]
DUMP_DIR = BASE_DIR / "dump"
PARQUET_DIR = BASE_DIR / "output" / "parquet" / "summary_parts"

TAR_GZ_PATH = DUMP_DIR / "glamira_ubl_oct2019_nov2019.tar.gz"

GCS_BUCKET_NAME = "glamira-raw-data-thanh-asia-se1"

def clean_val(val):
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    if isinstance(val, (dict, list)):
        return json.dumps(val, ensure_ascii=False)
    return str(val)

def process_and_upload_batch(batch_docs: list, part_num: int, bucket):
    """Chuyển 1 batch thành Parquet đúng schema chuẩn và đẩy lên GCS."""
    t0 = time.time()
    for d in batch_docs:
        if "_id" in d:
            d["_id"] = str(d["_id"])

    df = pd.DataFrame(batch_docs).reindex(columns=SUMMARY_COLS)

    for col in SUMMARY_COLS:
        if col =="time_stamp":
            df[col] =  pd.to_numeric(df[col], errors='coerce').astype("Int64")
        else:
            df[col] = df[col].map(clean_val)

    part_name = f"summary_part_{part_num:03d}.parquet"
    local_path = PARQUET_DIR/ part_name

    table = pa.Table.from_pandas(df, schema= SUMMARY_SCHEMA, preserve_index=False)
    pq.write_table(table, local_path, compression="snappy")
    
    blob = bucket.blob(f"raw_layer/summary/{part_name}")
    blob.upload_from_filename(str(local_path))

    size_mb = local_path.stat().st_size / (1024 * 1024)
    logger.info(
        f"Part {part_num:03d}: {len(df):,} rows ({size_mb:.2f} MB) -> "
        f"GCS OK trong {time.time() - t0:.1f}s"
    )
    local_path.unlink(missing_ok=True)

def export_full_summary(batch_size: int = 1_000_000):
    
    PARQUET_DIR.mkdir(parents=True, exist_ok=True)
    client = storage.Client()
    bucket = client.bucket(GCS_BUCKET_NAME)

    start_all = time.time()
    batch_docs = []
    part_num = 0
    total_rows = 0
    with tarfile.open(TAR_GZ_PATH, "r|gz") as tf:
        for member in tf:
            if member.name.endswith("summary.bson"):
                f = tf.extractfile(member)
                for doc in bson.decode_file_iter(f):
                    batch_docs.append(doc)
                    total_rows += 1
                    if len(batch_docs) >= batch_size:
                        part_num += 1
                        process_and_upload_batch(batch_docs, part_num, bucket)
                        batch_docs.clear()
                break
    if batch_docs:
        part_num += 1
        process_and_upload_batch(batch_docs, part_num, bucket)

    logger.info(
        f"HOAN TAT FULL SUMMARY: {total_rows:,} rows ({part_num} parts) "
        f"trong {(time.time() - start_all) / 60:.1f} phut!"
    )

if __name__ == "__main__":
    logger.info("=== BẮT ĐẦU PIPELINE EXPORT VÀ UPLOAD GCS ===")
    # # Products
    # prod_parquet = PARQUET_DIR / "products.parquet"
    # if not prod_parquet.exists():
    #     prod_parquet = export_products()
    # if prod_parquet and prod_parquet.exists():
    #     upload_to_gcs(
    #         local_file_path=prod_parquet,
    #         destination_blob_name="raw_layer/products/products.parquet")

    # # IP Locations
    # ip_parquet = PARQUET_DIR / "ip_locations.parquet"
    # if not ip_parquet.exists():
    #     ip_parquet = export_ip_locations()
    # if ip_parquet and ip_parquet.exists():
    #     upload_to_gcs(
    #         local_file_path=ip_parquet,
    #         destination_blob_name="raw_layer/ip_locations/ip_locations.parquet")

    summary_parquet = export_full_summary()
   
    logger.info("=== HOÀN THÀNH PIELINE ===")
    
    
