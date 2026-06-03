import argparse
import signal
import sys
import time

from config import DEFAULT_INTERVAL, OUTPUT_DIR
from crawler.scraper import crawl_latest_articles
from crawler.utils import generate_output_path, save_to_json, setup_logger

logger = setup_logger("standard")

# Global flag for graceful shutdown
is_running = True

def signal_handler(sig, frame):
    global is_running
    logger.info("\nMenerima sinyal berhenti. Menunggu cycle saat ini selesai...")
    is_running = False

def main():
    parser = argparse.ArgumentParser(description="Bisnis.com Crawler - Standard Mode")
    parser.add_argument(
        "--interval", 
        type=int, 
        default=DEFAULT_INTERVAL, 
        help=f"Interval penarikan dalam detik (default: {DEFAULT_INTERVAL})"
    )
    
    args = parser.parse_args()
    
    # Daftarkan signal handler untuk Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)
    
    logger.info(f"Memulai mode Standard. Interval: {args.interval} detik.")
    logger.info("Tekan Ctrl+C untuk berhenti.")

    seen_urls = set()
    cycle = 1

    while is_running:
        logger.info(f"\n--- Memulai Cycle {cycle} ---")
        
        articles = crawl_latest_articles(seen_urls=seen_urls)
        
        if articles:
            output_file = generate_output_path(OUTPUT_DIR, "standard", f"cycle_{cycle}")
            saved_path = save_to_json(articles, output_file)
            logger.info(f"Menyimpan {len(articles)} artikel baru ke: {saved_path}")
        else:
            logger.info("Tidak ada artikel baru pada cycle ini.")

        if not is_running:
            break

        logger.info(f"Menunggu {args.interval} detik sebelum cycle berikutnya...")
        
        # Sleep in small chunks so we can interrupt it quickly
        sleep_chunks = args.interval
        for _ in range(sleep_chunks):
            if not is_running:
                break
            time.sleep(1)
            
        cycle += 1

    logger.info("Standard mode dihentikan.")

if __name__ == "__main__":
    main()
