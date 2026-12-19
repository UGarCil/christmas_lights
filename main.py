"""
music_to_lights.py — capture whatever is playing on this Windows PC and stream
bass / treble brightness to the D1 mini fairy-light controller over WiFi (UDP).

Setup:
    pip install soundcard numpy

Run:
    python music_to_lights.py                    # uses fairylights.local
    python music_to_lights.py 192.168.1.42       # or the IP from the Serial Monitor

String A (D5) follows the bass, string B (D6) follows the treble.
Stop with Ctrl+C.
"""

import argparse
import socket
import warnings

import numpy as np
import soundcard as sc

warnings.filterwarnings("ignore", message=".*discontinuity.*")

RATE = 48000
BLOCK = 800          # 800 samples @ 48 kHz ≈ 60 updates per second
PORT = 4210

BASS_BAND = (30, 150)        # Hz — kick drum, bass line
TREBLE_BAND = (2000, 8000)   # Hz — hi-hats, vocals' sparkle


class Envelope:
    """Turns raw band energy into a smooth 0–1 level with automatic gain."""

    def __init__(self, attack=0.7, release=0.15, peak_decay=0.997, floor=1e-5):
        self.attack = attack          # how fast it rises (0–1)
        self.release = release        # how fast it falls (0–1)
        self.peak_decay = peak_decay  # how fast auto-gain adapts to quieter music
        self.floor = floor            # below this, treat as silence
        self.peak = floor
        self.level = 0.0

    def update(self, x):
        self.peak = max(x, self.peak * self.peak_decay, self.floor)
        target = x / self.peak
        rate = self.attack if target > self.level else self.release
        self.level += rate * (target - self.level)
        return self.level


def band_energy(spectrum, freqs, lo, hi):
    mask = (freqs >= lo) & (freqs < hi)
    return float(np.sqrt(np.mean(spectrum[mask] ** 2))) if mask.any() else 0.0


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("host", nargs="?", default="fairylights.local",
                        help="D1 mini hostname or IP (default: fairylights.local)")
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()

    ip = socket.gethostbyname(args.host)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    speaker = sc.default_speaker()
    loopback = sc.get_microphone(id=str(speaker.name), include_loopback=True)
    print(f"Listening to: {speaker.name}")
    print(f"Sending to:   {ip}:{args.port}   (Ctrl+C to stop)\n")

    window = np.hanning(BLOCK)
    freqs = np.fft.rfftfreq(BLOCK, 1.0 / RATE)
    bass_env, treble_env = Envelope(), Envelope()

    try:
        with loopback.recorder(samplerate=RATE, channels=2, blocksize=BLOCK) as rec:
            while True:
                data = rec.record(numframes=BLOCK)
                mono = data.mean(axis=1)
                spectrum = np.abs(np.fft.rfft(mono * window)) / BLOCK

                bass = bass_env.update(band_energy(spectrum, freqs, *BASS_BAND))
                treble = treble_env.update(band_energy(spectrum, freqs, *TREBLE_BAND))

                a = int(np.clip(bass, 0, 1) * 255)
                b = int(np.clip(treble, 0, 1) * 255)
                sock.sendto(bytes([a, b]), (ip, args.port))

                bar = lambda v: "#" * (v // 16)
                print(f"\rbass   [{bar(a):<16}]  treble [{bar(b):<16}]", end="", flush=True)
    except KeyboardInterrupt:
        print("\nStopped — lights will return to idle breathing.")


if __name__ == "__main__":
    main()