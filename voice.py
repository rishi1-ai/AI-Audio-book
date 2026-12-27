"""Generate short offline Kokoro voice auditions. Run with python voice.py."""
from pathlib import Path
import sys

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "model" / "kokoro-v1.0.onnx"
VOICES = ROOT / "model" / "voices-v1.0.bin"
OUTPUT = ROOT / "output" / "voice_samples"
SPEED = 1.0

ENGLISH = (
    "The last train had already left. As the station fell silent, "
    "Maya heard a familiar voice behind her. Could it really be him?"
)
HINDI = (
    "आखिरी ट्रेन जा चुकी थी। स्टेशन पर सन्नाटा छा गया। "
    "तभी माया को पीछे से एक जानी पहचानी आवाज़ सुनाई दी। क्या यह सचमुच वही था?"
)
TESTS = [
    ("af_heart", "en-us", ENGLISH),
    ("am_michael", "en-us", ENGLISH),
    ("bf_emma", "en-gb", ENGLISH),
    ("bm_george", "en-gb", ENGLISH),
    ("hf_alpha", "hi", HINDI),
    ("hm_omega", "en-us", ENGLISH),
]


def main():
    print("Python:", sys.executable)
    for path in (MODEL, VOICES):
        if not path.is_file() or not path.stat().st_size:
            raise SystemExit(f"Missing or empty file: {path}")

    print("Loading Kokoro from", MODEL.parent, flush=True)
    engine = Kokoro(str(MODEL), str(VOICES))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    passed = 0
    for voice, language, text in TESTS:
        destination = OUTPUT / f"{voice}.wav"
        temporary = destination.with_suffix(".tmp.wav")
        print(f"Generating {voice} ({language})...", flush=True)
        try:
            audio, rate = engine.create(text, voice=voice, speed=SPEED, lang=language)
            audio = np.asarray(audio).reshape(-1)
            if not audio.size or not np.isfinite(audio).all() or np.max(np.abs(audio)) < 0.0001:
                raise ValueError("Empty, invalid or silent output")
            sf.write(str(temporary), audio, rate, subtype="PCM_16")
            info = sf.info(str(temporary))
            if info.frames != audio.size or info.samplerate != rate:
                raise ValueError("Unexpected WAV length or sample rate")
            temporary.replace(destination)
            passed += 1
            print(f"  Saved {destination.name} ({audio.size / rate:.1f} seconds)")
        except Exception as exc:
            print(f"  FAILED {voice}: {type(exc).__name__}: {exc}")

    print(f"Generated {passed}/{len(TESTS)} samples in {OUTPUT}")
    return int(passed != len(TESTS))


if __name__ == "__main__":
    raise SystemExit(main())
