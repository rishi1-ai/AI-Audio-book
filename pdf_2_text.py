# -*- coding: utf-8 -*-
"""
Created on Wed Jan 28 22:21:07 2026

@author: Rishi
"""

import pdfplumber
import os

# -------- CONFIG --------
PDF_PATH = r"E:\pdf\Chanakya Neeti - PDF.pdf"
OUTPUT_TEXT_FILE = "output_book_text.txt"

TOP_MARGIN = 60
BOTTOM_MARGIN = 60
# ------------------------


def extract_clean_text(pdf_path):
    full_text = []

    with pdfplumber.open(pdf_path) as pdf:
        total_pages = len(pdf.pages)
        print(f"Total pages found: {total_pages}")

        for page_number, page in enumerate(pdf.pages, start=1):
            width, height = page.width, page.height
            crop_box = (0, TOP_MARGIN, width, height - BOTTOM_MARGIN)

            try:
                cropped_page = page.crop(crop_box)
                text = cropped_page.extract_text()

                if text:
                    text = text.replace("-\n", "")   # fix hyphen breaks
                    full_text.append(text.strip())

            except Exception:
                continue

            if page_number % 10 == 0:
                print(f"Processed page {page_number}")

    return "\n\n".join(full_text)


def save_text(text, output_file):
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(text)


if __name__ == "__main__":
    print("Starting Step 1: PDF → Clean Text")

    clean_text = extract_clean_text(PDF_PATH)
    save_text(clean_text, OUTPUT_TEXT_FILE)

    print("Step 1 complete.")
    print(f"Text saved to: {OUTPUT_TEXT_FILE}")
