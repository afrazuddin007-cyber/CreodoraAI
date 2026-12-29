import os
import time
from pathlib import Path

import psutil
from PIL import Image

from app.services.ocr_service import (
    get_ocr_reader,
    extract_page_text as easyocr_extract,
    resize_for_ocr,
)

from app.services.tesseract_service import (
    extract_page_text as tesseract_extract,
)


SAMPLE_DIR = Path(__file__).parent / "ocr_samples"
PROCESS = psutil.Process(os.getpid())


def benchmark_engine(name, extract_function, image):
    start_memory = PROCESS.memory_info().rss / (1024 * 1024)

    peak_memory = start_memory
    start_time = time.perf_counter()

    results = extract_function(image)

    elapsed = time.perf_counter() - start_time
    end_memory = PROCESS.memory_info().rss / (1024 * 1024)

    text = " ".join(item["text"] for item in results)

    return {
        "engine": name,
        "seconds": round(elapsed, 3),
        "start_memory_mb": round(start_memory, 2),
        "end_memory_mb": round(end_memory, 2),
        "memory_change_mb": round(end_memory - start_memory, 2),
        "words": len(text.split()),
        "text": text,
    }


def main():
    samples = sorted(
        path for path in SAMPLE_DIR.iterdir()
        if path.suffix.lower() in {".png", ".jpg", ".jpeg"}
    )

    if not samples:
        print("No benchmark images found.")
        return

    print("Initializing EasyOCR...")
    reader = get_ocr_reader()

    for sample in samples:
        print(f"\n{'=' * 60}")
        print(f"Sample: {sample.name}")

        with Image.open(sample) as source:
            image = resize_for_ocr(source.convert("RGB"))

        try:
            easy_result = benchmark_engine(
                "EasyOCR",
                lambda img: easyocr_extract(reader, img),
                image,
            )

            tesseract_result = benchmark_engine(
                "Tesseract",
                tesseract_extract,
                image,
            )

            for result in (easy_result, tesseract_result):
                print(f"\n{result['engine']}")
                print(f"Time: {result['seconds']} seconds")
                print(f"Start RSS: {result['start_memory_mb']} MB")
                print(f"End RSS: {result['end_memory_mb']} MB")
                print(f"RSS change: {result['memory_change_mb']} MB")
                print(f"Words: {result['words']}")
                print(f"Text: {result['text'][:300]}")

        finally:
            image.close()


if __name__ == "__main__":
    main()