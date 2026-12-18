# Aufnahmen über den WordSegmenter, damit Training und Live gleich sind
import os
import queue

import numpy as np
import sounddevice as sd
import soundfile as sf

from audio import rms
from live import WordSegmenter, BLOCK
from record import DATA_DIR, SAMPLE_RATE

q = queue.Queue()


def on_audio(indata, frames, time_info, status):
    q.put(indata[:, 0].copy())


def main(speaker, labels, n=20):
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, blocksize=BLOCK,
                        dtype="float32", callback=on_audio):
        print("Kalibriere - 1 s still sein ...")
        levels = [rms(q.get()) for _ in range(33)]
        threshold = max(float(np.median(levels)) * 4, 0.008)
        for label in labels:
            input(f"\nWort: {label}  -> Enter, dann {n}x sagen (je ~1 s Pause)")
            while not q.empty():  # alte Blöcke verwerfen
                q.get()
            seg = WordSegmenter(threshold)
            ordner = os.path.join(DATA_DIR, label)
            os.makedirs(ordner, exist_ok=True)
            i = 0
            while i < n:
                clip = seg.push(q.get())
                if clip is None:
                    continue
                sf.write(os.path.join(ordner, f"{speaker}_{i:03d}.wav"), clip, SAMPLE_RATE)
                i += 1
                print(f"  {i}/{n} gespeichert")


if __name__ == "__main__":
    speaker = input("Name (ohne Unterstrich, z. B. dylanlive): ")
    main(speaker, labels=["drop", "rotate", "swap", "right", "left", "down"], n=20)