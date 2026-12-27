"""Inspect PDF text before offline narration. Page numbers start at 1."""
import argparse
from pathlib import Path
import re
import pdfplumber

ROOT = Path(__file__).resolve().parent
DEFAULT = Path(r"D:\pdf\Chanakya Neeti - PDF.pdf")


def options():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf", nargs="?", type=Path, default=DEFAULT)
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--end", type=int, help="Last PDF page, inclusive")
    p.add_argument("--top", type=float, default=0, help="Crop points from top")
    p.add_argument("--bottom", type=float, default=0, help="Crop points from bottom")
    p.add_argument("--skip-unreadable", action="store_true",
                   help="Omit damaged text and empty pages, logging omissions in the review.")
    return p


DAMAGED = re.compile(r"\x00|\(cid:\d+\)|\ufffd|[\ue000-\uf8ff]")
READABLE = re.compile(r"[A-Za-z\u0904-\u0939\u0958-\u0961\u0971-\u097f]")


def readable_text(raw):
    kept, notes = [], []
    for number, line in enumerate(raw.splitlines(), 1):
        if DAMAGED.search(line):
            cleaned = " ".join(DAMAGED.sub(" ", line).split())
            if not READABLE.search(cleaned):
                cleaned = ""
            original = line.replace("\x00", "[NUL]")
            notes.append(f"Line {number}: {original}\nKept: {cleaned or '[line omitted]'}")
            line = cleaned
        kept.append(line)
    return " ".join(" ".join(kept).split()), notes


def inspect_text(text):
    issues = []
    if not text.strip():
        issues.append("no extracted text (blank or scanned page)")
    for label, pattern in [("NUL", r"\x00"), ("unmapped glyph", r"\(cid:\d+\)|\ufffd|[\ue000-\uf8ff]")]:
        count = len(re.findall(pattern, text))
        if count:
            issues.append(f"{label} x {count}")
    return issues


def extract(args):
    if not args.pdf.is_file():
        raise SystemExit(f"PDF not found: {args.pdf}. Supply a PDF path in quotes.")
    output = ROOT / "output" / args.pdf.stem
    output.mkdir(exist_ok=True, parents=True)
    pages, bad, failures = [], [], []
    with pdfplumber.open(args.pdf) as doc:
        end = len(doc.pages) if args.end is None else args.end
        if not 1 <= args.start <= end <= len(doc.pages):
            raise SystemExit(f"Choose a page range within 1 to {len(doc.pages)}.")
        if min(args.top, args.bottom) < 0:
            raise SystemExit("Margins must be nonnegative.")
        report = output / f"review_{args.start}-{end}.txt"
        print("Review file:", report)
        with report.open("w", encoding="utf-8") as f:
            for n in range(args.start, end + 1):
                page = doc.pages[n-1]
                try:
                    area = page
                    if args.top or args.bottom:
                        area = page.crop((0, args.top, page.width, page.height-args.bottom), relative=True)
                    raw = area.extract_text() or ""
                    issues = inspect_text(raw)
                except Exception as exc:
                    failures.append(n)
                    raw, issues = "", [f"Extraction error: {exc}"]
                finally:
                    page.close()
                if issues:
                    bad.append(n)
                devanagari = len(re.findall(r"[\u0900-\u097f]", raw))
                latin = len(re.findall("[A-Za-z]", raw))
                status = ", ".join(issues) or "no obvious extraction errors"
                line = f"Page {n} | Devanagari: {devanagari} | Latin: {latin} | {status}"
                print(line)
                f.write(line + "\n" + raw.replace("\x00", "[NUL]") + "\n\n")
                text = " ".join(raw.split())
                if args.skip_unreadable and n not in failures:
                    text, notes = readable_text(raw)
                    if notes:
                        f.write("Changes on page " + str(n) + "\n" + "\n".join(notes) + "\n\n")
                        print(f"  Cleaned {len(notes)} damaged lines. See review for details.")
                    if not READABLE.search(text):
                        message = f"Skipped page {n}: no readable English or Devanagari letters."
                        f.write(message + "\n\n")
                        print(message)
                        continue
                    f.write(f"Narration text for page {n}\n{text}\n\n")
                pages.append((n, text))
    if failures:
        raise SystemExit(f"PDF extraction failed on pages {failures}. See the review file.")
    if not pages:
        raise SystemExit("No readable pages in the selected range.")
    if bad and not args.skip_unreadable:
        raise SystemExit(f"Review flagged pages {bad}. Select a readable range or repair the PDF before narration.")
    return output, pages


if __name__ == "__main__":
    extract(options().parse_args())
