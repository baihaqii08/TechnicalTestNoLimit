"""
Parser: Mengekstrak data dari halaman HTML Bisnis.com.
- parse_index_page: Extract daftar artikel dari halaman indeks.
- parse_article_page: Extract detail artikel (judul, isi, tanggal, link).
- parse_date_to_iso: Konversi tanggal Bisnis.com ke ISO 8601.
"""

import re
from datetime import datetime, timedelta
from urllib.parse import urljoin

from bs4 import BeautifulSoup

# Mapping bulan Indonesia ke nomor bulan
BULAN_MAP = {
    "januari": 1, "februari": 2, "maret": 3, "april": 4,
    "mei": 5, "juni": 6, "juli": 7, "agustus": 8,
    "september": 9, "oktober": 10, "november": 11, "desember": 12,
}


def parse_date_to_iso(date_string: str) -> str | None:
    """
    Konversi string tanggal dari Bisnis.com ke format ISO 8601.

    Mendukung format:
    - "Rabu, 3 Juni 2026 | 17:56"  (halaman detail)
    - "2 menit yang lalu"           (halaman indeks, relatif)
    - "1 jam yang lalu"
    - "03 Juni 2026"

    Returns:
        String tanggal ISO 8601 (e.g. "2026-06-03T17:56:00+07:00") atau None jika gagal.
    """
    if not date_string:
        return None

    date_string = date_string.strip()

    # Format: "Rabu, 3 Juni 2026 | 17:56"
    match = re.match(
        r"(?:\w+,\s+)?(\d{1,2})\s+(\w+)\s+(\d{4})\s*\|\s*(\d{1,2}):(\d{2})",
        date_string,
    )
    if match:
        day, bulan_str, year, hour, minute = match.groups()
        bulan = BULAN_MAP.get(bulan_str.lower())
        if bulan:
            dt = datetime(int(year), bulan, int(day), int(hour), int(minute))
            return dt.strftime("%Y-%m-%dT%H:%M:%S+07:00")

    # Format: "03 Juni 2026" (tanpa waktu)
    match = re.match(r"(\d{1,2})\s+(\w+)\s+(\d{4})", date_string)
    if match:
        day, bulan_str, year = match.groups()
        bulan = BULAN_MAP.get(bulan_str.lower())
        if bulan:
            dt = datetime(int(year), bulan, int(day))
            return dt.strftime("%Y-%m-%dT%H:%M:%S+07:00")

    # Format relatif: "X detik/menit/jam/hari/minggu yang lalu"
    match = re.match(
        r"(\d+)\s+(detik|menit|jam|hari|minggu)\s+yang\s+lalu",
        date_string,
        re.IGNORECASE,
    )
    if match:
        amount, unit = match.groups()
        amount = int(amount)
        now = datetime.now()
        unit = unit.lower()
        if unit == "detik":
            dt = now - timedelta(seconds=amount)
        elif unit == "menit":
            dt = now - timedelta(minutes=amount)
        elif unit == "jam":
            dt = now - timedelta(hours=amount)
        elif unit == "hari":
            dt = now - timedelta(days=amount)
        elif unit == "minggu":
            dt = now - timedelta(weeks=amount)
        else:
            return None
        return dt.strftime("%Y-%m-%dT%H:%M:%S+07:00")

    if date_string.lower() in ("baru saja", "just now"):
        return datetime.now().strftime("%Y-%m-%dT%H:%M:%S+07:00")

    return None


def _extract_date_from_url(url: str) -> str | None:
    """
    Extract tanggal dari URL artikel Bisnis.com.
    URL format: .../read/YYYYMMDD/...
    """
    match = re.search(r"/read/(\d{4})(\d{2})(\d{2})/", url)
    if match:
        year, month, day = match.groups()
        return f"{year}-{month}-{day}"
    return None


def parse_index_page(html: str, base_url: str = "https://www.bisnis.com") -> list[dict]:
    """
    Parse halaman indeks Bisnis.com dan extract daftar artikel.

    Args:
        html: HTML string dari halaman indeks.
        base_url: Base URL untuk resolve relative links.

    Returns:
        List of dict: [{"url": str, "title": str, "date_text": str, "date_from_url": str}, ...]
    """
    soup = BeautifulSoup(html, "lxml")
    articles = []
    seen_urls = set()

    # Cari semua artItem (card artikel)
    for item in soup.select("div.artItem"):
        # Extract link artikel
        link_tag = item.select_one("a.artLink")
        if not link_tag or not link_tag.get("href"):
            continue

        url = urljoin(base_url, link_tag["href"])

        # Skip duplikat (kadang link muncul berkali-kali dalam 1 card)
        if url in seen_urls:
            continue
        seen_urls.add(url)

        # Extract judul
        title_tag = item.select_one("h4.artTitle")
        title = title_tag.get_text(strip=True) if title_tag else ""

        # Extract tanggal relatif dari halaman index
        date_tag = item.select_one("div.artDate")
        date_text = date_tag.get_text(strip=True) if date_tag else ""

        # Extract tanggal dari URL sebagai fallback
        date_from_url = _extract_date_from_url(url)

        articles.append({
            "url": url,
            "title": title,
            "date_text": date_text,
            "date_from_url": date_from_url,
        })

    return articles


def parse_article_page(html: str, url: str) -> dict | None:
    """
    Parse halaman detail artikel Bisnis.com.

    Args:
        html: HTML string dari halaman artikel.
        url: URL artikel.

    Returns:
        Dict: {"link": str, "judul": str, "isi": str, "tanggal_terbit": str} atau None jika gagal.
    """
    soup = BeautifulSoup(html, "lxml")

    # Extract judul
    title_tag = soup.select_one("h1.detailsTitleCaption")
    if not title_tag:
        title_tag = soup.select_one("div.detailsTitle h1")
    if not title_tag:
        title_tag = soup.find("h1")
    judul = title_tag.get_text(strip=True) if title_tag else ""

    # Extract tanggal terbit
    date_tag = soup.select_one("div.detailsAttributeDates")
    if not date_tag:
        date_tag = soup.select_one(".authorTime")
    if not date_tag:
        date_tag = soup.select_one(".detailsAttributeItem")
    
    date_text = date_tag.get_text(strip=True) if date_tag else ""
    tanggal_terbit = parse_date_to_iso(date_text)

    # Fallback: extract tanggal dari URL
    if not tanggal_terbit:
        date_from_url = _extract_date_from_url(url)
        if date_from_url:
            tanggal_terbit = f"{date_from_url}T00:00:00+07:00"

    # Extract isi artikel
    article_tag = soup.select_one("article.detailsContent")
    if not article_tag:
        article_tag = soup.find("article")
    if article_tag:
        # Hapus elemen "Baca Juga" box
        for baca_juga in article_tag.select("div.baca-juga-box"):
            baca_juga.decompose()

        # Hapus script dan style tags
        for tag in article_tag.select("script, style, iframe"):
            tag.decompose()

        # Extract text dari semua paragraf
        paragraphs = []
        for p in article_tag.find_all("p"):
            text = p.get_text(strip=True)
            if text:
                paragraphs.append(text)

        isi = "\n\n".join(paragraphs)
    else:
        isi = ""

    if not judul and not isi:
        return None

    return {
        "link": url,
        "judul": judul,
        "isi": isi,
        "tanggal_terbit": tanggal_terbit or "",
    }


def has_next_page(html: str) -> bool:
    """
    Cek apakah ada halaman berikutnya pada halaman indeks.

    Args:
        html: HTML string dari halaman indeks.

    Returns:
        True jika ada link ke halaman berikutnya.
    """
    soup = BeautifulSoup(html, "lxml")
    # Cek pagination link (next page)
    paging = soup.select("a.pagingLink")
    for link in paging:
        text = link.get_text(strip=True)
        if "›" in text or "Next" in text.lower() or "»" in text:
            return True

    # Cek juga apakah masih ada artikel di halaman ini
    articles = soup.select("div.artItem")
    return len(articles) > 0


def get_next_page_url(html: str, current_url: str) -> str | None:
    """
    Ambil URL halaman berikutnya dari pagination.

    Args:
        html: HTML string dari halaman indeks.
        current_url: URL halaman saat ini.

    Returns:
        URL halaman berikutnya atau None.
    """
    soup = BeautifulSoup(html, "lxml")
    paging = soup.select("a.pagingLink")
    for link in paging:
        text = link.get_text(strip=True)
        if "›" in text or "Next" in text.lower():
            href = link.get("href")
            if href:
                return urljoin(current_url, href)
    return None
