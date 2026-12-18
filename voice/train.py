# Wir sammeln alle Aufnahmen ein und legen sie in zwei Listen ab: in X die Töne, in y zu jedem Ton die Nummer des Wortes. Das ist die Vorbereitung, damit das Modell später daraus lernen kann.
import os
import numpy as np
import soundfile as sf
import tensorflow as tf

from audio import normalize_peak
from features import log_spectogram
from record import LABELS, DATA_DIR

MODEL_PATH = "models/voice_cnn.keras"


def load_dataset():
    X = []
    y = []
    for idx, label in enumerate(LABELS):
        ordner = os.path.join(DATA_DIR, label)
        for name in os.listdir(ordner):
            if name.endswith(".wav"):
                pfad = os.path.join(ordner, name)             #kompletter pfad
                audio, sr = sf.read(pfad, dtype="float32")    #Datei laden
                X.append(audio)                               # Aufnahme merken
                y.append(idx)                                 # passende Nummer merken
    return np.array(X), np.array(y)


def make_features(X):
    bilder = [log_spectogram(normalize_peak(audio)) for audio in X]   # jede Aufnahme _> gleich laut -> Bild
    bilder = np.array(bilder)                                           # Liste -> Array (N, 129, 126)
    return bilder[..., np.newaxis]                                      # Kanal Dimension anhängen -> (N, 129, 126, 1)


def split(F, y, val_anteil=0.2):
    rng = np.random.default_rng(42)          # Zufallsgenerator mit festem Startwert
    idx = rng.permutation(len(y))            # Nummern 0..N-1 in zufälliger Reihenfolge
    n_val = int(len(y) * val_anteil)         # wie viele zum Prüfen (20 %)
    val = idx[:n_val]                        # die ersten 20 % der gemischten Nummern
    tr = idx[n_val:]                         # der Rest
    return F[tr], y[tr], F[val], y[val]


def build_model(F_tr):
    norm = tf.keras.layers.Normalization()
    norm.adapt(F_tr)                                   # Mittelwert/Streuung aus den Lerndaten

    model = tf.keras.Sequential([
        tf.keras.Input(shape=F_tr.shape[1:]),          # (129, 126, 1)
        norm,
        tf.keras.layers.Conv2D(16, 3, padding="same", activation="relu"),   # 16 gelernte 3x3-Kernels
        tf.keras.layers.MaxPooling2D(),                                      # halbieren -> 64x63
        tf.keras.layers.Conv2D(32, 3, padding="same", activation="relu"),   # komplexere Muster
        tf.keras.layers.MaxPooling2D(),                                      # halbieren -> 32x31
        tf.keras.layers.Conv2D(64, 3, padding="same", activation="relu"),   # noch komplexer
        tf.keras.layers.GlobalAveragePooling2D(),                            # pro Muster 1 Zahl -> 64
        tf.keras.layers.Dropout(0.3),                                        # gegen Auswendiglernen
        tf.keras.layers.Dense(64, activation="relu"),                        # Muster kombinieren
        tf.keras.layers.Dense(len(LABELS), activation="softmax"),            # 8 Wahrscheinlichkeiten
    ])
    return model


def train_model(model, F_tr, y_tr, F_val, y_val, epochs=100):
    model.compile(
        optimizer="adam",                               # Lernverfahren (wie minimize in Ex 7)
        loss="sparse_categorical_crossentropy",         # Fehlermass: wie falsch lag das Netz?
        metrics=["accuracy"],                           # zusätzlich anzeigen: % richtig
    )
    model.fit(
        F_tr, y_tr,
        validation_data=(F_val, y_val),                 # nach jeder Runde mit Prüfdaten testen
        epochs=epochs,                                  # max. 100 Runden durch alle Lerndaten
        batch_size=16,                                  # 16 Bilder anschauen, dann Kernels anpassen
        callbacks=[tf.keras.callbacks.EarlyStopping(patience=8, restore_best_weights=True)],  # stoppen, wenn nicht mehr besser
    )


if __name__ == "__main__":
    X, y = load_dataset()
    print(X.shape, y.shape)
    print(np.bincount(y))
    F = make_features(X)
    print(F.shape)
    F_tr, y_tr, F_val, y_val = split(F, y)
    print(F_tr.shape, F_val.shape)
    model = build_model(F_tr)
    model.summary()

    train_model(model, F_tr, y_tr, F_val, y_val)

    pred = model.predict(F_val).argmax(axis=1)          # wahrscheinlichstes Wort pro Prüfbild
    print("wahr:     ", y_val)
    print("vermutet: ", pred)
    print("Treffer:  ", (pred == y_val).mean())

    os.makedirs("models", exist_ok=True)
    model.save(MODEL_PATH)                              # fertiges Modell für live.py speichern
    print("gespeichert:", MODEL_PATH)