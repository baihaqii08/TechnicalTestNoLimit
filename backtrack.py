import argparse
import sys
from datetime import datetime

from config import OUTPUT_DIR
from crawler.scraper import crawl_articles_by_date_range
from crawler.utils import generate_output_path, save_to_json, setup_logger

logger = setup_logger("backtrack")

def validate_date(date_str: str) -> bool:
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False

def main():
    parser = argparse.ArgumentParser(description="Bisnis.com Crawler - Backtrack Mode")
    parser.add_argument("--start-date", required=True, help="Tanggal mulai (YYYY-MM-DD)")
    parser.add_argument("--end-date", required=True, help="Tanggal akhir (YYYY-MM-DD)")
    parser.add_argument("--max", type=int, default=0, help="Batas maksimal artikel (opsional)")
    
    args = parser.parse_args()

    if not validate_date(args.start_date) or not validate_date(args.end_date):
        logger.error("Format tanggal tidak valid. Gunakan format YYYY-MM-DD (contoh: 2026-01-01)")
        sys.exit(1)

    logger.info(f"Memulai mode Backtrack: {args.start_date} sampai {args.end_date}")
    
    articles = crawl_articles_by_date_range(
        args.start_date, 
        args.end_date,
        max_articles=args.max
    )

    if articles:
        suffix = f"{args.start_date}_to_{args.end_date}"
        output_file = generate_output_path(OUTPUT_DIR, "backtrack", suffix)
        saved_path = save_to_json(articles, output_file)
        logger.info(f"Berhasil menyimpan {len(articles)} artikel ke: {saved_path}")
    else:
        logger.info("Tidak ada artikel yang ditemukan atau terjadi kesalahan.")

if __name__ == "__main__":
    main()
