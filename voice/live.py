# Live-Erkennung: Mikrofon läuft dauernd, erkannte Befehle gehen in eine Queue fürs Spiel
import queue
import threading
import time

import numpy as np
import sounddevice as sd
import tensorflow as tf

from audio import rms, center_clip, normalize_peak
from features import log_spectogram
from record import LABELS, SAMPLE_RATE
from train import MODEL_PATH

COMMANDS = ["left", "right", "rotate", "down", "drop", "swap"]   # nur diese steuern das Spiel
BLOCK = 480                 # 30 ms pro Block
HISTORY_BLOCKS = 50         # 1.5 s Verlauf
END_SILENCE_BLOCKS = 4      # 120 ms leise = Wort fertig
MAX_WORD_BLOCKS = 33        # Wort maximal ~1 s


class WordSegmenter:
    # erkennt mit rms, wann ein Wort beginnt und endet

    def __init__(self, threshold):
        self.threshold = threshold
        self.history = []       # die letzten 50 Blöcke
        self.speaking = False   # läuft gerade ein Wort?
        self.silent = 0         # leise Blöcke hintereinander
        self.word_len = 0       # Länge des Worts in Blöcken

    def push(self, block):
        self.history = (self.history + [block])[-HISTORY_BLOCKS:]
        loud = rms(block) > self.threshold

        if not self.speaking:
            if loud:                            # Wort beginnt
                self.speaking = True
                self.silent = 0
                self.word_len = 1
            return None

        self.word_len += 1
        if loud:
            self.silent = 0
        else:
            self.silent += 1

        if self.silent >= END_SILENCE_BLOCKS or self.word_len >= MAX_WORD_BLOCKS:
            self.speaking = False
            audio = np.concatenate(self.history)                     # ganzer Verlauf (1.5 s)
            n = min((self.word_len + 3) * BLOCK, len(audio))         # Wort + 90 ms davor
            wort = audio[-n:]
            energy = wort**2
            c = len(audio) - n + int(np.sum(np.arange(n) * energy) / np.sum(energy))   # Schwerpunkt vom Wort
            return center_clip(audio, c=c)                           # 1 s mit Wort in der Mitte
        return None


class VoiceController:
    # Mikrofon + WordSegmenter + Modell, das Spiel ruft nur get_commands() auf

    def __init__(self, prob_threshold=0.5):
        self.model = tf.keras.models.load_model(MODEL_PATH)
        self.prob_threshold = prob_threshold                   # min. Wahrscheinlichkeit
        self.audio_queue = queue.Queue()                       # Mikrofon -> Worker
        self.commands = queue.Queue()                          # Worker -> Spiel
        self.running = False

    def start(self):
        self.stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=1, blocksize=BLOCK,
                                     dtype="float32", callback=self._on_audio)
        self.stream.start()
        self.segmenter = WordSegmenter(self._calibrate())      # Schwelle aus Hintergrundgeräusch
        self.running = True
        threading.Thread(target=self._worker, daemon=True).start()   # läuft parallel zum Spiel

    def stop(self):
        self.running = False
        self.stream.stop()
        self.stream.close()

    def get_commands(self):
        # wartet nicht, leere Liste wenn nichts da
        out = []
        while not self.commands.empty():
            out.append(self.commands.get())
        return out

    def _on_audio(self, indata, frames, time_info, status):
        self.audio_queue.put(indata[:, 0].copy())

    def _calibrate(self, seconds=1.0):
        print("Kalibriere - 1 s still sein ...")
        levels = [rms(self.audio_queue.get()) for _ in range(int(seconds * SAMPLE_RATE / BLOCK))]
        threshold = max(float(np.median(levels)) * 4, 0.008)   # 4x Hintergrund, min. 0.008
        print(f"Schwelle: {threshold:.4f}  - los geht's!")
        return threshold

    def classify(self, clip):
        bild = log_spectogram(normalize_peak(clip))            # gleich wie in train.py
        bild = bild[np.newaxis, ..., np.newaxis]               # (129,126) -> (1,129,126,1)
        probs = self.model(bild, training=False).numpy()[0]
        i = int(np.argmax(probs))
        return LABELS[i], float(probs[i])

    def _worker(self):
        while self.running:
            clip = self.segmenter.push(self.audio_queue.get())
            if clip is None:
                continue
            label, p = self.classify(clip)
            ok = label in COMMANDS and p >= self.prob_threshold
            if ok:
                self.commands.put(label)
            print(f"{'✔' if ok else '·'} {label:9s} {p:.2f}")


if __name__ == "__main__":
    vc = VoiceController()
    vc.start()
    print("Sprich Befehle (Ctrl+C beendet)")
    try:
        while True:
            for cmd in vc.get_commands():
                print(">>> BEFEHL:", cmd)
            time.sleep(0.05)
    except KeyboardInterrupt:
        vc.stop()