#in this part we wrote a function which transorms a 1s audio into a [frequncy * time] picture, this model recognizes the words left, right rotate etc with this picutres.

import numpy as np
import scipy.signal


SAMPLE_RATE = 16000 # basically the same thing as in excercise 7 extra task -> 16000 bc max frq voice ist 8khz niquist -> 2 time hightst freq

def log_spectogram(clip, sample_rate = SAMPLE_RATE):
    f, t, Zxx = scipy.signal.stft(clip, sample_rate, nperseg=256) 
    #256 bc we want 16ms -> speech sound 10-30ms covers it up, freq gap of 62.5hz is also descent, heisenberg long signal -> time uncertain, freq certain, vice versa
    magnitude = np.abs(Zxx)
    return np.log(magnitude + 1e-6)
#in log bc our feq is very extreme 1 or 1000 if we illustrate it normally the 1 would not be seen, with log the numbers are much closer to each other. + 1e-r if no voice log 0 -> minus infinity so with log e-6 we can say to the system that that represents a 0 or o voice


if __name__ == "__main__":
    print(log_spectogram(np.zeros(16000)).shape)
    ton = np.sin(2 * np.pi * 1000 * np.arange(16000) / 16000)
    print(np.argmax(log_spectogram(ton).mean(axis=1)))