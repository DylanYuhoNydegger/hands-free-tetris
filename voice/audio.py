import numpy as np
CLIP_SAMPLES = 16000
def rms(x):
    return np.sqrt(np.mean(x**2)) #welle die uns zeigt wann das wort begin und endet 



def normalize_peak(wave,target=0.9): #alle stimmen auf gleiche skala bringen
    peak = np.max(np.abs(wave))
    if peak == 0:
        return wave
    return wave * (target/peak)


def center_clip(wave, clip_samples = CLIP_SAMPLES, c=None):
    if c is None:                               # nur rechnen, wenn kein Mittelpunkt vorgegeben ist
        energy = wave**2 #energie pro sample
        total = np.sum(energy) #schwerpunkt c gewichteter mittelwert 
        if total == 0:
            c = len(wave)//2
        else:
            positions = np.arange(len(wave))#c mittelerer ort von gemittelten energie
            c = int(np.sum(positions * energy)/total)

    half = clip_samples //2
    padded = np.pad(wave,(half,half)) #polster falls c am anfang oder ende ist kann man nicht halb c halb machen deswegen am anfang und ende 0 polster

    return padded[c: c+clip_samples]

if __name__ == "__main__":
    print(rms(np.array([3.0, -3.0])))



