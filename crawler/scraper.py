"""
Scraper: Modul dasar untuk mengambil data dari Bisnis.com.

Modul ini berisi fungsi-fungsi utama yang digunakan oleh kedua entrypoint
(backtrack.py dan standard.py):
- fetch_page: HTTP GET dengan retry logic.
- scrape_article: Scrape detail lengkap satu artikel.
- crawl_index_by_date: Crawl halaman indeks berdasarkan tanggal tertentu.
- crawl_articles_by_date_range: Crawl semua artikel dalam rentang tanggal.
- crawl_latest_articles: Crawl artikel terbaru.
"""

import time
from datetime import datetime, timedelta

import requests

from config import (
    DELAY_BETWEEN_REQUESTS,
    HEADERS,
    INDEX_URL,
    MAX_RETRIES,
    REQUEST_TIMEOUT,
    RETRY_DELAY,
)
from crawler.parser import (
    parse_article_page,
    parse_index_page,
)
from crawler.utils import setup_logger

logger = setup_logger("scraper")


def fetch_page(url: str, session: requests.Session | None = None) -> str | None:
    """
    Fetch halaman web dengan retry logic.

    Args:
        url: URL yang akan di-fetch.
        session: Optional requests.Session untuk connection pooling.

    Returns:
        HTML string atau None jika gagal.
    """
    s = session or requests.Session()
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = s.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            logger.warning(f"Attempt {attempt}/{MAX_RETRIES} gagal untuk {url}: {e}")
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY * attempt)
    logger.error(f"Gagal fetch {url} setelah {MAX_RETRIES} percobaan.")
    return None


def scrape_article(url: str, session: requests.Session | None = None) -> dict | None:
    """
    Scrape detail lengkap satu artikel.

    Args:
        url: URL artikel.
        session: Optional requests.Session.

    Returns:
        Dict artikel {link, judul, isi, tanggal_terbit} atau None jika gagal.
    """
    html = fetch_page(url, session)
    if not html:
        return None

    article = parse_article_page(html, url)
    if not article:
        logger.warning(f"Gagal parse artikel: {url}")
        return None

    return article


def crawl_index_by_date(
    date_str: str | None = None,
    session: requests.Session | None = None,
    max_pages: int = 50,
    max_articles: int = 0,
) -> list[dict]:
    """
    Crawl halaman indeks untuk tanggal tertentu (atau main feed jika date_str adalah None).

    Args:
        date_str: Tanggal format "YYYY-MM-DD" (optional).
        session: Optional requests.Session untuk connection pooling.
        max_pages: Maksimum halaman yang di-crawl per tanggal.
        max_articles: Maksimum artikel yang dibutuhkan (0 = tanpa batas).
    """
    s = session or requests.Session()
    all_articles = []
    page = 1

    while page <= max_pages:
        if date_str:
            url = f"{INDEX_URL}?date={date_str}&page={page}"
        else:
            url = f"{INDEX_URL}?page={page}"
        logger.info(f"Crawling index: {url}")

        html = fetch_page(url, s)
        if not html:
            break

        articles = parse_index_page(html)
        if not articles:
            logger.info(f"Tidak ada artikel di halaman {page} untuk tanggal {date_str}")
            break

        all_articles.extend(articles)
        logger.info(f"  Ditemukan {len(articles)} artikel di halaman {page}")

        if max_articles > 0 and len(all_articles) >= max_articles:
            logger.info(f"  Telah mengumpulkan {len(all_articles)} URL (mencapai batas --max). Berhenti mencari indeks.")
            break

        page += 1
        time.sleep(DELAY_BETWEEN_REQUESTS)

    return all_articles


def crawl_articles_by_date_range(
    start_date: str,
    end_date: str,
    session: requests.Session | None = None,
    max_articles: int = 0,
) -> list[dict]:
    """
    Crawl semua artikel dalam rentang tanggal (inklusif).

    Ini adalah fungsi utama yang digunakan oleh mode Backtrack.

    Args:
        start_date: Tanggal awal format "YYYY-MM-DD".
        end_date: Tanggal akhir format "YYYY-MM-DD".
        session: Optional requests.Session.
        max_articles: Batas maksimum artikel (0 = tanpa batas).

    Returns:
        List of dict artikel lengkap {link, judul, isi, tanggal_terbit}.
    """
    s = session or requests.Session()

    start = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")

    if start > end:
        logger.error("start_date harus lebih awal atau sama dengan end_date")
        return []

    all_articles = []
    current_date = start

    while current_date <= end:
        date_str = current_date.strftime("%Y-%m-%d")
        logger.info(f"\n{'='*60}")
        logger.info(f"Memproses tanggal: {date_str}")
        logger.info(f"{'='*60}")

        # Crawl index untuk tanggal ini
        index_articles = crawl_index_by_date(date_str, s, max_articles=max_articles)

        # Scrape detail setiap artikel
        for i, art in enumerate(index_articles, 1):
            if max_articles > 0 and len(all_articles) >= max_articles:
                logger.info(f"Mencapai batas maksimum artikel: {max_articles}")
                return all_articles

            logger.info(f"  [{i}/{len(index_articles)}] Scraping: {art['title'][:60]}...")
            article = scrape_article(art["url"], s)
            if article:
                all_articles.append(article)
                logger.info(f"    ✓ Berhasil ({len(all_articles)} total)")
            else:
                logger.warning(f"    ✗ Gagal scrape: {art['url']}")

            time.sleep(DELAY_BETWEEN_REQUESTS)

        current_date += timedelta(days=1)

    logger.info(f"\nTotal artikel berhasil di-scrape: {len(all_articles)}")
    return all_articles


def crawl_latest_articles(
    seen_urls: set | None = None,
    session: requests.Session | None = None,
    max_articles: int = 20,
) -> list[dict]:
    """
    Crawl artikel terbaru dari halaman indeks.

    Ini adalah fungsi utama yang digunakan oleh mode Standard.

    Args:
        seen_urls: Set URL yang sudah pernah di-crawl (untuk menghindari duplikat).
        session: Optional requests.Session.
        max_articles: Maksimum artikel yang diambil per cycle.

    Returns:
        List of dict artikel baru {link, judul, isi, tanggal_terbit}.
    """
    s = session or requests.Session()
    if seen_urls is None:
        seen_urls = set()

    logger.info("Crawling artikel terbaru dari feed utama...")

    # Crawl halaman indeks terbaru (max 2 halaman)
    index_articles = crawl_index_by_date(None, s, max_pages=2)

    new_articles = []
    for art in index_articles:
        if art["url"] in seen_urls:
            continue

        if len(new_articles) >= max_articles:
            break

        logger.info(f"  Scraping artikel baru: {art['title'][:60]}...")
        article = scrape_article(art["url"], s)
        if article:
            new_articles.append(article)
            seen_urls.add(art["url"])
            logger.info(f"    ✓ Berhasil")
        else:
            logger.warning(f"    ✗ Gagal: {art['url']}")

        time.sleep(DELAY_BETWEEN_REQUESTS)

    logger.info(f"Artikel baru ditemukan: {len(new_articles)}")
    return new_articles
