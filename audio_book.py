"""Offline audiobook generation. Default: one short preview. Use --full for the selected range."""
import hashlib
import shutil
import re
import numpy as np
import soundfile as sf
from pdf_2_text import ROOT, extract, options

LANG = {"hm_omega": "hi", "hf_alpha": "hi", "af_heart": "en-us", "am_michael": "en-us"}


def chunks(text, limit=260):
    while len(text) > limit:
        cuts = list(re.finditer(r"[.!?।॥]+\s+", text[:limit+1]))
        cut = cuts[-1].end() if cuts else text.rfind(" ", 0, limit+1)
        if cut <= 0:
            raise SystemExit("Unusually long unbroken word. Check extracted text.")
        yield text[:cut].strip()
        text = text[cut:].lstrip()
    if text:
        yield text


AUTO = {"en-us": "am_michael", "hi": "hm_omega"}
LETTERS = re.compile(r"(?P<hi>[\u0904-\u0939\u0958-\u0961\u0971-\u097f])|[A-Za-z]")


def passages(text):
    """Switch on script changes. Ignore punctuation, marks and digits as signals."""
    start = 0
    current = None
    for match in LETTERS.finditer(text):
        language = "hi" if match.lastgroup else "en-us"
        if current and current != language:
            cut = match.start()
            # Keep leading quotes and opening brackets with the next passage.
            while cut > start and text[cut-1] in '“‘([{':
                cut -= 1
            yield AUTO[current], text[start:cut].strip()
            start = cut
        current = language
    if current:
        yield AUTO[current], text[start:].strip()


def plan(pages, selected):
    for n, page in pages:
        runs = list(passages(page))
        if not runs:
            raise SystemExit(f"Page {n}: no English or Devanagari letters. Check the review file.")
        if selected != "auto":
            if not any(LANG[v] == LANG[selected] for v, _ in runs):
                raise SystemExit(f"Page {n}: check the selected voice or use --voice auto.")
            runs = [(selected, page)]
        for voice, passage in runs:
            for segment in chunks(passage):
                yield n, voice, segment


def main():
    parser = options()
    parser.add_argument("--voice", choices=["auto", *LANG], default="auto",
                        help="Default: am_michael for Latin, hm_omega for Devanagari")
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--full", action="store_true", help="Generate MP3 for all selected pages")
    a = parser.parse_args()
    if not 0.5 <= a.speed <= 2:
        parser.error("Use a speed from 0.5 to 2.")
    if not a.full and a.end is None:
        a.end = a.start
    out, pages = extract(a)
    parts = list(plan(pages, a.voice))
    if not a.full:
        parts = parts[:1]
    models = [ROOT / "model" / name for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin")]
    for path in models:
        if not path.is_file():
            raise SystemExit(f"Missing model file: {path}")
    from kokoro_onnx import Kokoro
    stamps = [(m.stat().st_size, m.stat().st_mtime_ns) for m in models]
    identity = repr((a.voice, a.speed, stamps))
    cache = out / "chunks"
    cache.mkdir(exist_ok=True)
    # Keep previous cache keys so existing speech can be reused.
    run_id = hashlib.sha256((identity + repr(parts)).encode()).hexdigest()[:8]
    label = "book" if a.full else "preview"
    ordered = out / "ordered_chunks" / (
        f"{label}_{parts[0][0]}-{parts[-1][0]}_{a.voice}_{a.speed:g}_{run_id}"
    )
    ordered.mkdir(parents=True, exist_ok=True)
    print("Numbered WAV files:", ordered)
    index = []
    elapsed = 0
    engine = None
    files = []
    rate = None
    for i, (n, voice, t) in enumerate(parts, 1):
        language = LANG[voice]
        identity = repr((voice, a.speed, stamps))
        key = hashlib.sha256((identity + t).encode()).hexdigest()[:24]
        path = cache / (key + ".wav")
        print(f"Page {n}, chunk {i}/{len(parts)} | {voice} ({language})", flush=True)
        if not path.exists():
            if engine is None:
                engine = Kokoro(*map(str, models))
            audio, sr = engine.create(t, voice=voice, speed=a.speed, lang=language)
            audio = np.asarray(audio).reshape(-1)
            if not audio.size or not np.isfinite(audio).all() or np.max(np.abs(audio)) < 0.0001:
                raise SystemExit(f"Invalid or silent output at page {n}, chunk {i}")
            tmp = path.with_suffix(".part.wav")
            sf.write(str(tmp), audio, sr, subtype="PCM_16")
            tmp.replace(path)
        info = sf.info(str(path))
        if not info.frames or (rate and info.samplerate != rate):
            raise SystemExit(f"Invalid cached audio. Remove {path} and retry.")
        rate = info.samplerate
        # The same text can occur more than once in the reading order.
        numbered = ordered / f"{i:04d}_page_{n:04d}.wav"
        partial = numbered.with_suffix(".part")
        shutil.copyfile(path, partial)
        partial.replace(numbered)
        if files:
            elapsed += int(rate * 0.15)
        seconds = elapsed / rate
        index.append(f"{numbered.name} | Page {n} | {voice} ({language}) | Start {seconds:.3f} s\n{t}\n")
        elapsed += info.frames
        files.append(numbered)
    (ordered / "index.txt").write_text("\n".join(index), encoding="utf-8")
    suffix = "mp3" if a.full else "wav"
    name = "book" if a.full else "preview"
    target = out / f"{name}_{pages[0][0]}-{pages[-1][0]}_{a.voice}_{a.speed:g}.{suffix}"
    tmp = target.with_suffix(".part." + suffix)
    with sf.SoundFile(str(tmp), "w", samplerate=rate, channels=1) as stream:
        for i, path in enumerate(files):
            if i:
                stream.write(np.zeros(int(rate * 0.15), dtype="float32"))
            stream.write(sf.read(str(path), dtype="float32")[0])
    tmp.replace(target)
    print("Combined audio:", target)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit("Stopped. Run the same command to reuse completed chunks.")
