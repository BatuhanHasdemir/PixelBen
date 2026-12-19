"""Kısa, kısık 8-bit ses efektleri.

Sesler koddan üretilir (dosya gerekmez), ilk açılışta arka planda geçici
klasöre .wav olarak yazılır ve Windows'un PlaySound'u ile çalınır.
"""
import math
import os
import random
import struct
import tempfile
import threading
import wave

try:
    import winsound
except ImportError:          # Windows dışı
    winsound = None

RATE = 22050
VERSION = 1
SOUND_DIR = os.path.join(tempfile.gettempdir(), f"PixelBen_ses_{VERSION}")


def _env(i, n, attack=0.01, release=0.08):
    t, dur = i / RATE, n / RATE
    a = min(1.0, t / attack) if attack else 1.0
    r = min(1.0, (dur - t) / release) if release else 1.0
    return max(0.0, min(a, r))


def _square(phase):
    return 1.0 if phase % 1.0 < 0.5 else -1.0


def _saw(phase):
    return 2 * (phase % 1.0) - 1


def _note(freq, dur, amp, wave_fn=_square, decay=6.0):
    n, out, ph = int(RATE * dur), [], 0.0
    for i in range(n):
        ph += freq / RATE
        out.append(amp * wave_fn(ph) * math.exp(-decay * i / RATE) * _env(i, n, 0.004, 0.02))
    return out


def _buzz(dur, gate=None):
    """Arı vızıltısı; gate=(açık, kapalı) saniye verilirse 'vız vız vız' diye keser."""
    n, out, ph = int(RATE * dur), [], 0.0
    for i in range(n):
        t = i / RATE
        f = 190 + 25 * math.sin(2 * math.pi * 5 * t) + 10 * math.sin(2 * math.pi * 23 * t)
        ph += f / RATE
        level = 0.6 + 0.4 * math.sin(2 * math.pi * 16 * t)
        if gate:
            on, off = gate
            k = t % (on + off)
            level *= 0.0 if k > on else min(1.0, k / 0.03, (on - k) / 0.05)
        out.append(0.15 * _saw(ph) * level * _env(i, n, 0.05, 0.2))
    return out


def _sweep(f0, f1, dur, amp, vibrato=0.0, curve=1.0):
    n, out, ph = int(RATE * dur), [], 0.0
    for i in range(n):
        t = i / RATE
        f = f0 + (f1 - f0) * (t / dur) ** curve + vibrato * math.sin(2 * math.pi * 28 * t)
        ph += f / RATE
        out.append(amp * math.sin(2 * math.pi * ph) * _env(i, n, 0.02, 0.12))
    return out


def _noise(dur, amp, decay):
    rnd = random.Random(3)
    n = int(RATE * dur)
    return [amp * (rnd.random() * 2 - 1) * math.exp(-decay * i / RATE) for i in range(n)]


def _mix(*tracks):
    out = [0.0] * max(len(t) for t in tracks)
    for tr in tracks:
        for i, s in enumerate(tr):
            out[i] += s
    return out


def _punch():
    n, out, ph = int(RATE * 0.22), [], 0.0
    for i in range(n):
        t = i / RATE
        ph += (120 - 70 * t / 0.22) / RATE
        out.append(0.5 * math.sin(2 * math.pi * ph) * math.exp(-18 * t))
    return _mix(out, _noise(0.05, 0.35, 70))


def _rip():
    rnd, out, lp = random.Random(5), [], 0.0
    n = int(RATE * 0.4)
    for i in range(n):
        lp += 0.35 * ((rnd.random() * 2 - 1) - lp)
        crackle = 1.0 if rnd.random() > 0.15 else 0.2
        out.append(0.3 * lp * crackle * (1 - i / n))
    return out


def _creak():
    rnd, out, ph = random.Random(9), [], 0.0
    n = int(RATE * 0.7)
    for i in range(n):
        t = i / RATE
        ph += (95 + 30 * math.sin(2 * math.pi * 3 * t) + rnd.uniform(-8, 8)) / RATE
        out.append(0.1 * _saw(ph) * (0.6 + 0.4 * _square(t * 40)) * _env(i, n, 0.05, 0.15))
    return out


def _melody(notes, step, amp, decay):
    out = []
    for f, beats in notes:
        out += _note(f, step * beats, amp, decay=decay) if f else [0.0] * int(RATE * step * beats)
    return out


C5, D5, E5, F5, G5, A5, B5, C6, E6, G6 = 523, 587, 659, 698, 784, 880, 988, 1047, 1319, 1568


def _dance():
    """'pırtık pırtık pırtık caaan' ritminde 8-bit melodi (~6.5 sn)."""
    endings = [C6, A5, F5, G5, C6, A5, C6]
    notes = []
    for end in endings:
        notes += [(G5, 1), (E5, 1), (G5, 1), (E5, 1), (G5, 1), (E5, 1), (end, 3)]
    return _melody(notes, 0.1, 0.07, 4.0)


def _kick():
    n, out, ph = int(RATE * 0.16), [], 0.0
    for i in range(n):
        t = i / RATE
        ph += (140 - 90 * t / 0.16) / RATE
        out.append(0.4 * math.sin(2 * math.pi * ph) * math.exp(-22 * t))
    return out


def _twerk_beat():
    """Twerk için bas davullu ritim (~4 sn): güm . tıs . güm güm tıs ."""
    step, kick, hat = 0.12, _kick(), _noise(0.03, 0.07, 150)
    bass = [131, 131, 156, 117]                          # her ölçüde değişen bas notası
    tracks = []
    for i in range(32):
        at = [0.0] * int(RATE * step * i)
        k = i % 8
        if k in (0, 4, 5):
            tracks.append(at + kick)
        if k in (0, 4):
            tracks.append(at + _note(bass[i // 8 % 4], 0.2, 0.05, decay=8))
        if k in (2, 6):
            tracks.append(at + hat)
    return _mix(*tracks)


def _crack():
    """Yumurta çatlaması: üç kısa çıtırtı."""
    out = [0.0] * int(RATE * 0.2)
    for start, amp in ((0.0, 0.4), (0.06, 0.3), (0.13, 0.45)):
        for i, s in enumerate(_noise(0.025, amp, 140)):
            out[int(RATE * start) + i] += s
    return out


def _fart():
    """Tır: titreyen, alçalan pırrrt sesi (~0.9 sn)."""
    rnd, out, ph = random.Random(7), [], 0.0
    n = int(RATE * 0.9)
    for i in range(n):
        t = i / RATE
        f = 95 - 40 * t + 12 * math.sin(2 * math.pi * 7 * t) + rnd.uniform(-6, 6)
        ph += f / RATE
        flutter = 0.55 + 0.45 * _square(t * (34 - 14 * t))   # "pır pır pır"
        out.append(0.2 * _saw(ph) * flutter * _env(i, n, 0.02, 0.25))
    return out


def _sine_note(freq, dur, amp):
    n = int(RATE * dur)
    return [amp * math.sin(2 * math.pi * freq * i / RATE) * math.exp(-5 * i / RATE)
            * _env(i, n, 0.004, 0.05) for i in range(n)]


def _chime():
    """Kalp/kelebek için do-mi-sol çan sesi."""
    return _mix(*[[0.0] * int(RATE * 0.11 * k) + _sine_note(f, 0.5, 0.12)
                  for k, f in enumerate((C6, E6, G6))])


def _talk(seed):
    rnd = random.Random(seed)
    out = []
    for _ in range(3):
        out += _note(rnd.uniform(500, 900), 0.045, 0.06, decay=20)
    return out


def _bell(freq, dur, amp):
    """Çan: temel ses + iki üst ton, yavaş sönümlenir."""
    n = int(RATE * dur)
    w = 2 * math.pi * freq / RATE
    return [amp * (math.sin(w * i) + 0.4 * math.sin(2 * w * i) + 0.15 * math.sin(3.01 * w * i))
            * math.exp(-6 * i / RATE) * _env(i, n, 0.003, 0.08) for i in range(n)]


def _jingle():
    """Noel: 'Jingle Bells' nakaratı çan sesiyle, her vuruşta zil şıkırtısı (~4.8 sn)."""
    step = 0.15
    notes = [(E5, 1), (E5, 1), (E5, 2), (E5, 1), (E5, 1), (E5, 2), (E5, 1), (G5, 1), (C5, 1.5),
             (D5, 0.5), (E5, 4), (F5, 1), (F5, 1), (F5, 1.5), (F5, 0.5), (F5, 1), (E5, 1),
             (E5, 1), (E5, 0.5), (E5, 0.5), (G5, 1), (G5, 1), (F5, 1), (D5, 1), (C5, 4)]
    tracks, at = [], 0.0
    for f, beats in notes:
        tracks.append([0.0] * int(RATE * at) + _bell(f, min(0.9, step * beats + 0.3), 0.06))
        at += step * beats
    for k in range(int(at / step)):                       # zil şıkırtısı
        tracks.append([0.0] * int(RATE * step * k) + _noise(0.05, 0.05, 90))
    return _mix(*tracks)


def _creepy_laugh():
    """Coşkun'un kısık, hırıltılı "heh heh heh heh" gülüşü (~0.7 sn)."""
    out = []
    for k in range(4):
        rnd, ph, n = random.Random(11 + k), 0.0, int(RATE * 0.1)
        for i in range(n):
            t = i / RATE
            ph += (240 - 14 * k + 25 * math.sin(2 * math.pi * 9 * t)) / RATE
            out.append((0.13 * _saw(ph) + 0.05 * (rnd.random() * 2 - 1)) * _env(i, n, 0.01, 0.04))
        out += [0.0] * int(RATE * 0.07)
    return out


def _beep():
    """Televizyondaki sansür sesi: düz 1 kHz "biiiip" (~1.1 sn)."""
    n = int(RATE * 1.1)
    return [0.09 * math.sin(2 * math.pi * 1000 * i / RATE) * _env(i, n, 0.005, 0.02)
            for i in range(n)]


GENERATORS = {
    "ciglik": lambda: _sweep(700, 1600, 0.6, 0.13, vibrato=110, curve=0.4),   # İMDAAAT!
    "hehe": _creepy_laugh,
    "bip": _beep,
    "viz": lambda: _buzz(1.2),
    "vizdans": lambda: _buzz(6.5, gate=(0.3, 0.15)),
    "viik": lambda: _sweep(900, 2200, 0.6, 0.2, vibrato=60, curve=0.7),
    "yumruk": _punch,
    "opucuk": lambda: _mix(_noise(0.015, 0.25, 200), _sweep(620, 380, 0.28, 0.22)),
    "pop": lambda: _sweep(350, 900, 0.12, 0.2),
    "kapi": _creak,
    "kapat": lambda: _mix(_sweep(80, 55, 0.25, 0.45), _noise(0.06, 0.2, 60)),
    "yirtil": _rip,
    "tada": lambda: _melody([(C5, 1), (E5, 1), (G5, 1), (C6, 4)], 0.09, 0.1, 3.0),
    "dans": _dance,
    "twerk": _twerk_beat,
    "osur": _fart,
    "cin": _chime,
    "cak": lambda: _mix(_noise(0.07, 0.45, 55), _sweep(1400, 700, 0.09, 0.12)),
    "dusus": lambda: _sweep(1500, 260, 0.9, 0.16, curve=0.8),
    "catla": _crack,
    "agac": lambda: _sweep(180, 820, 0.7, 0.13, curve=0.6),       # ağaç yerden çıkar
    "agac_in": lambda: _sweep(820, 180, 0.7, 0.11, curve=1.6),    # ağaç yere batar
    "noel": _jingle,
    "isir": lambda: _mix(_noise(0.07, 0.35, 45), _sweep(260, 160, 0.07, 0.14)),
    "konus0": lambda: _talk(1),
    "konus1": lambda: _talk(2),
    "konus2": lambda: _talk(3),
}


def _write(path, samples):
    data = struct.pack(f"<{len(samples)}h",
                       *(int(max(-1.0, min(1.0, s)) * 32767) for s in samples))
    tmp = path + ".tmp"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data)
    os.replace(tmp, path)


class Sounds:
    def __init__(self, enabled=True):
        self.enabled = enabled
        self.muted = False          # aynı bilgisayardaki öbür program çalarken geçici susturma
        if winsound:
            threading.Thread(target=self._prepare, daemon=True).start()

    def _prepare(self):
        try:
            os.makedirs(SOUND_DIR, exist_ok=True)
            for name, gen in GENERATORS.items():
                path = os.path.join(SOUND_DIR, name + ".wav")
                if not os.path.exists(path):
                    _write(path, gen())
        except OSError:
            pass

    def play(self, name, loop=False):
        """loop=True: stop() çağrılana kadar tekrar eder (uzun danslar için)."""
        if not (self.enabled and winsound) or self.muted:
            return
        if name == "konus":
            name = f"konus{random.randrange(3)}"
        path = os.path.join(SOUND_DIR, name + ".wav")
        if os.path.exists(path):
            try:
                winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC
                                   | winsound.SND_NODEFAULT | (winsound.SND_LOOP if loop else 0))
            except RuntimeError:
                pass

    def stop(self):
        if winsound:
            try:
                winsound.PlaySound(None, 0)
            except RuntimeError:
                pass
