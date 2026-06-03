"""
Konfigurasi dasar untuk Bisnis.com Crawler & Scraper
"""

# Base URLs
BASE_URL = "https://www.bisnis.com"
INDEX_URL = f"{BASE_URL}/index"

# HTTP Request Configuration
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
}
REQUEST_TIMEOUT = 30  # seconds
MAX_RETRIES = 3
RETRY_DELAY = 2  # seconds

# Crawling Configuration
DELAY_BETWEEN_REQUESTS = 1.5  # seconds - polite crawling delay
DEFAULT_INTERVAL = 300  # seconds (5 minutes) - for standard mode

# Output Configuration
OUTPUT_DIR = "output"
