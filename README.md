# Bisnis.com Crawler & Scraper

Crawler dan scraper khusus untuk mengambil artikel dari situs [Bisnis.com](https://www.bisnis.com). 
Proyek ini dikembangkan menggunakan Python dengan dukungan pustaka `requests` dan `BeautifulSoup4`.

## Fitur & Mode Eksekusi

Aplikasi ini memiliki 2 entrypoint dengan modul dasar (core module) yang sama:

### 1. Backtrack Mode (`backtrack.py`)
Menerima rentang waktu (start date dan end date) dan melakukan scraping semua artikel yang terbit pada rentang tanggal tersebut.

**Cara Penggunaan:**
```bash
python backtrack.py --start-date 2026-06-01 --end-date 2026-06-02
```
Parameter Opsional: `--max 50` (untuk membatasi hanya mengambil 50 artikel)

### 2. Standard Mode (`standard.py`)
Berjalan sebagai *long-running process* yang secara berkala mengecek dan mengambil artikel terbaru dari Bisnis.com. Mencegah duplikasi artikel menggunakan tracking URL.

**Cara Penggunaan:**
```bash
# Menggunakan interval default (300 detik / 5 menit)
python standard.py

# Custom interval 60 detik
python standard.py --interval 60
```
Untuk menghentikan proses, tekan `Ctrl+C`. Aplikasi akan menunggu *cycle* saat ini selesai sebelum benar-benar berhenti (graceful shutdown).

## Arsitektur & Modul Dasar

Aplikasi didesain dengan arsitektur modular agar fungsi scraping dan parsing dapat digunakan kembali (reusable) oleh kedua mode (entrypoint).

```text
bisnis-crawler/
├── config.py           # Konfigurasi dasar (URL, request headers, timeout)
├── backtrack.py        # Entrypoint 1 (Mode Backtrack)
├── standard.py         # Entrypoint 2 (Mode Standard)
└── crawler/
    ├── __init__.py
    ├── scraper.py      # Core crawler: fetch HTTP, navigasi index, retry logic
    ├── parser.py       # HTML Parser (ekstraksi data menggunakan BeautifulSoup)
    └── utils.py        # Utilities: logger, dan JSON File I/O
```

**Alur Kerja Modul Dasar:**
1. Halaman indeks artikel (`/index?d=YYYY-MM-DD`) diakses.
2. `parser.py` mengekstrak semua tautan (URL) artikel dari halaman tersebut.
3. `scraper.py` mengunjungi setiap tautan artikel satu-per-satu.
4. `parser.py` kembali mengekstrak elemen detail: **Judul, Tanggal Terbit, dan Isi Artikel**. Tanggal secara otomatis dikonversi ke format **ISO 8601**.
5. Data yang terkumpul dikembalikan ke entrypoint (`backtrack.py` atau `standard.py`) untuk disimpan ke dalam format file `.json` di dalam folder `output/`.

## Format Output (JSON)

Sesuai spesifikasi, setiap artikel dalam JSON akan memiliki format:
```json
[
  {
    "link": "https://ekonomi.bisnis.com/read/...",
    "judul": "Contoh Judul Artikel",
    "isi": "Paragraf 1 artikel...\n\nParagraf 2 artikel...",
    "tanggal_terbit": "2026-06-02T15:30:00+07:00"
  }
]
```

## Persyaratan (Requirements)
- Python 3.10+
- Install dependencies: `pip install -r requirements.txt`
