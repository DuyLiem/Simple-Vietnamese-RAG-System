import sys
from pathlib import Path

import requests

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import settings


PDF_LINKS = [
    {
        "file_name": "vong_lap_for_va_ung_dung.pdf",
        "url": (
            "https://docs.google.com/uc?export=download&id="
            "1_ZJnj5q0RwzMH6vgftGzkYu4fFew6Pq4"
        ),
    },
    {
        "file_name": "giam_sat_ai_grafana_prometheus.pdf",
        "url": (
            "https://docs.google.com/uc?export=download&id="
            "1gZWLJddiuLd-ZZ8j_Nmfu_r7fISGRW6J"
        ),
    },
    {
        "file_name": "cac_thuoc_do_danh_gia_mo_hinh_hoi_quy.pdf",
        "url": (
            "https://docs.google.com/uc?export=download&id="
            "1C-f9pNW0mkMxaakDcpliN3isTVqRQtR3"
        ),
    },
    {
        "file_name": "long_term_forecasts.pdf",
        "url": (
            "https://docs.google.com/uc?export=download&id="
            "16KFewi0ONqV3ZJYAgC_2Oy7bxUNGd9hU"
        ),
    },
]


def download_file(url: str, save_path: Path) -> None:
    response = requests.get(
        url,
        timeout=60,
    )
    response.raise_for_status()

    save_path.write_bytes(response.content)


def main() -> None:
    settings.data_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    for item in PDF_LINKS:
        save_path = settings.data_dir / item["file_name"]

        if save_path.exists():
            print(f"Đã tồn tại: {save_path.name}")
            continue

        try:
            download_file(item["url"], save_path)
            print(f"Đã tải: {save_path.name}")
        except Exception as error:
            print(
                f"Không thể tải {save_path.name}: {error}"
            )


if __name__ == "__main__":
    main()
