"""Titik masuk: python -m ojk_monitor"""
import logging
import sys

from ojk_monitor.application.pipeline import jalankan_semua


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    hasil = jalankan_semua()
    for nama, n in hasil.items():
        print(f"{nama}: {n} baris")
    return 0


if __name__ == "__main__":
    sys.exit(main())
