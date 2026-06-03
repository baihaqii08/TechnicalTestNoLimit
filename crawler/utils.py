"""
Utility functions: logging setup, JSON I/O, dan helpers.
"""

import json
import logging
import os
from datetime import datetime


def setup_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """Setup dan return logger dengan format yang konsisten."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(level)
        handler = logging.StreamHandler()
        handler.setLevel(level)
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger


def save_to_json(data: list[dict], filepath: str) -> str:
    """
    Simpan list of dict ke JSON file.

    Args:
        data: List artikel (dict) yang akan disimpan.
        filepath: Path lengkap file output.

    Returns:
        Absolute path file yang disimpan.
    """
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return os.path.abspath(filepath)


def generate_output_path(output_dir: str, prefix: str, suffix: str = "") -> str:
    """
    Generate path file output dengan timestamp.

    Args:
        output_dir: Direktori output.
        prefix: Prefix nama file (e.g. 'backtrack', 'standard').
        suffix: Suffix tambahan (e.g. rentang tanggal).

    Returns:
        Path lengkap file output.
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    if suffix:
        filename = f"{prefix}_{suffix}_{timestamp}.json"
    else:
        filename = f"{prefix}_{timestamp}.json"
    return os.path.join(output_dir, filename)
