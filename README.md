

https://github.com/user-attachments/assets/5172e5c3-15d5-44c4-9d51-ce9e1bd40319

# Hands-Free Tetris

Play Tetris with your voice. Say **left**, **right**, **rotate**, **down**, **drop** or **swap** and the game reacts. The speech recognition is a small neural network we trained ourselves on our own recordings, no external speech API.

**2nd place** in the Python for Engineers course hackathon at ETH Zürich (HS26).

<!-- Trailer: drag the trailer video into this spot when editing the README on github.com -->

*Trailer by Nick Suman*

![Gameplay](assets/gameplay.png)

## Game modes

- **Classic**: normal Tetris
- **Snake Attack** and **Snake Rush**: two snake variants
- **Special Mode**: power-up blocks and tricky pieces
- **Build Mode**
- **GeoDrop**

Everything can be played with the keyboard or with your voice.

## Voice commands

| Say | Key | Action |
|---|---|---|
| left | Left arrow | move left |
| right | Right arrow | move right |
| rotate | Up arrow | rotate |
| down | Down arrow | soft drop |
| drop | Space | hard drop |
| swap | C | hold piece |

## How it works

**Training**

1. **record**: one-second voice clips at 16 kHz, one folder per word
2. **audio**: normalize the volume, center the word in the clip, cut to exactly 1 s
3. **features**: short-time Fourier transform -> log spectrogram (129 frequencies x 126 time steps)
4. **train**: a CNN (3 conv layers with 16, 32, 64 filters) learns 8 classes: the 6 commands, background noise and unknown words

![Spectrogram (illustration)](assets/spectrogram.png)

**Live**

The microphone runs in a separate thread and reads 30 ms blocks. When the loudness (RMS) rises above a calibrated threshold, a word starts; after a short silence it ends. The word goes through exactly the same preprocessing as in training, the model classifies it, and if it is a command with enough confidence it is sent to the game as a key press. The game itself doesn't know whether the key came from the keyboard or from your voice.

## Installation

Needs **Python 3.12** (TensorFlow does not support newer versions yet) and a microphone. Tested on macOS.

On Linux you may also need PortAudio for the microphone: `sudo apt install libportaudio2`.

```bash
git clone https://github.com/DylanYuhoNydegger/hands-free-tetris.git
cd hands-free-tetris
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Play

```bash
python main.py
```

On macOS, allow microphone access for your terminal the first time. Stay quiet for the first second: the program measures your background noise. Then speak one command at a time with a short pause in between.

## Train it on your own voice

The included model was trained mostly on one voice, so it may work less well for you. You can record your own data and retrain:

```bash
python voice/record.py          # records all 8 classes, including background noise
python voice/record_live.py     # optional: more samples through the live word detection
python voice/train.py           # trains and saves models/voice_cnn.keras
```

The recordings go into `data/<word>/`. For `_noise`, just stay quiet; for `_unknown`, say random other words. In `record_live.py` you can choose which words to record at the bottom of the file.

## Project structure

```
main.py              game, menus and all modes
voice/
  audio.py           rms, normalize_peak, center_clip
  features.py        log spectrogram
  record.py          simple recording script (fixed 1.5 s clips)
  record_live.py     recording through the live word detection
  train.py           dataset, CNN, training
  live.py            live word detection and VoiceController
models/
  voice_cnn.keras    trained model
```

## Team

- Dylan Nydegger: speech recognition
- Nick Suman: game and trailer
- Yves Fingerhut: video
- Noah Spoden: Special Mode (bombs) and Build Mode (puzzle)
- Stephania Fueglistaler: GeoDrop mode
