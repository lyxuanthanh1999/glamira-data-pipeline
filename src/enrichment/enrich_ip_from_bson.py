import sys
import csv
import time
import bson
from pathlib import Path
from ip2location.database import IP2Location
import tarfile

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import BASE_DIR, IP2LOCATION_BIN_PATH,DUMP_DIR, TAR_GZ_PATH, iter_bson_from_targz

  

  

def enrich_ips_from_bson():
    output_dir = BASE_DIR / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_csv = output_dir / "ip_location_full.csv"
    tar_gz_path = DUMP_DIR / "glamira_ubl_oct2019_nov2019.tar.gz"
    
    # print(f"Bat dau quet Unique IPs tu: {BSON_PATH}")
    print(f"Bat dau stream Unique IPs tu: {tar_gz_path}")
    start_time = time.time()
    unique_ips = set()
    total_docs = 0
    
    for doc in iter_bson_from_targz():
      total_docs += 1
      ip = doc.get("ip")
      if ip and isinstance(ip, str):
          unique_ips.add(ip)
      if total_docs % 2_000_000 == 0:
          elapsed = time.time() - start_time
          print(
              f"  Da doc {total_docs:,} docs | "
              f"Unique IPs: {len(unique_ips):,} ({elapsed:.1f}s)"
          )

    # with tarfile.open(tar_gz_path, "r|gz") as tf:
    #     for member in tf:
    #         if member.name.endswith("summary.bson"):
    #             f = tf.extractfile(member)
    #             for doc in bson.decode_file_iter(f):
    #                 total_docs += 1
    #                 ip = doc.get("ip")
    #                 if ip and isinstance(ip, str):
    #                     unique_ips.add(ip)
    #                 if total_docs % 2_000_000 == 0:
    #                     elapsed = time.time() - start_time
    #                     print(
    #                         f"  Da doc {total_docs:,} docs | "
    #                         f"Unique IPs: {len(unique_ips):,} ({elapsed:.1f}s)"
    #                     )
    #             break

    # Buoc 2: Tra cuu IP2Location va ghi ra CSV
    print(f"Bat dau tra cuu IP2Location va ghi ra {output_csv}...")
    lookup_start = time.time()
    ip_db = IP2Location(str(IP2LOCATION_BIN_PATH), "FILE_IO")

    valid_count = 0
    fields = ["ip", "country_code", "country_name", "region_name", "city_name"]

    with open(output_csv, mode="w", newline="", encoding="utf-8") as f_csv:
        writer = csv.DictWriter(f_csv, fieldnames=fields)
        writer.writeheader()

        for idx, ip in enumerate(sorted(unique_ips), start=1):
            rec = ip_db.get_all(ip)
            c_code = rec.country_short if rec and rec.country_short else "-"
            c_name = rec.country_long if rec and rec.country_long else "-"
            r_name = rec.region if rec and rec.region else "-"
            city = rec.city if rec and rec.city else "-"

            if c_code != "-" and "MISSING" not in c_code:
                valid_count += 1

            writer.writerow({
                "ip": ip,
                "country_code": c_code,
                "country_name": c_name,
                "region_name": r_name,
                "city_name": city,
            })

            if idx % 500_000 == 0:
                print(f"  Da tra cuu {idx:,}/{len(unique_ips):,} IPs...")

    coverage = (valid_count / len(unique_ips) * 100) if unique_ips else 0.0
    print("=" * 60)
    print(f"Tong so docs da quet    : {total_docs:,}")
    print(f"Tong Unique IPs         : {len(unique_ips):,}")
    print(f"IP tra cuu thanh cong   : {valid_count:,} ({coverage:.2f}%)")
    print(f"Thoi gian tra cuu       : {time.time() - lookup_start:.1f}s")
    print(f"File ket qua            : {output_csv}")
    print("=" * 60)


if __name__ == "__main__":
    enrich_ips_from_bson()