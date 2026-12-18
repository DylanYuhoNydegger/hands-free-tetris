import os
import time

import numpy as np
import sounddevice as sd
import soundfile as sf

from audio import rms, center_clip

SAMPLE_RATE = 16000
RECORD_SECONDS = 1.5
DATA_DIR = "data"
LABELS = ["left", "right", "rotate", "down", "drop", "swap", "_noise", "_unknown"]


def record_one():
    anzahl_samples = int(RECORD_SECONDS * SAMPLE_RATE)
    audio = sd.rec(anzahl_samples, samplerate=SAMPLE_RATE, channels=1, dtype="float32")
    sd.wait()
    return audio[:, 0]


def save_clip(audio, label, speaker, index):
    clip = center_clip(audio)
    ordner = os.path.join(DATA_DIR, label)
    os.makedirs(ordner, exist_ok=True)
    pfad = os.path.join(ordner, f"{speaker}_{index:03d}.wav")
    sf.write(pfad, clip, SAMPLE_RATE)
    return pfad


def main(speaker, n=40, labels=LABELS):
    for label in labels:
        input(f"\nWort: {label}  -> Enter drücken zum Starten")
        i = 0
        while i < n:
            print(f"  [{i + 1}/{n}] 3..")
            time.sleep(0.4)
            print("  2..")
            time.sleep(0.4)
            print("  1.. JETZT")
            audio = record_one()

            if rms(audio) < 0.002 and label != "_noise":
                print("  zu leise, nochmal")
                continue
            save_clip(audio, label, speaker, i)
            i += 1


if __name__ == "__main__":
    speaker = input("Dein Name (ohne Unterstrich): ")
    main(speaker, n=40)