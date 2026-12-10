"""Data-driven 120 BPM Swiss Motion Graphics score, print-shop foley, and voice mix.
Reads out/mix_meta.json (exported from timeline.js) and events.json automatically.
"""
import json
import os
import sys
import numpy as np
import soundfile as sf

LIB = os.environ.get("LIB", os.environ.get("LEMO_OPUSCAR_HOME", os.path.expanduser("~/lemo-opuscar")))
sys.path.insert(0, os.path.join(LIB, "core", "audio"))
import sfx  # noqa: E402

SR = sfx.SR
HERE = os.path.dirname(os.path.abspath(__file__))

NOTE_MIDI = {
    "C2": 36, "D2": 38, "E2": 40, "F2": 41, "G2": 43, "A2": 45,
    "C3": 48, "D3": 50, "E3": 52, "F3": 53, "G3": 55, "A3": 57, "B3": 59,
    "C4": 60, "D4": 62, "E4": 64, "F4": 65, "G4": 67, "A4": 69, "B4": 71,
    "C5": 72, "D5": 74, "E5": 76, "F5": 77, "G5": 79, "A5": 81,
}


def mtof(midi):
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def marimba(midi, dur=0.38, vel=0.8):
    f = mtof(midi)
    tt = sfx.t_(dur)
    body = (
        1.0 * np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.14)
        + 0.32 * np.sin(2 * np.pi * (f * 3.98) * tt) * np.exp(-tt / 0.035)
        + 0.10 * np.sin(2 * np.pi * (f * 2.0) * tt) * np.exp(-tt / 0.09)
    )
    atk = sfx.bp(sfx.noise(dur), 900, 3600) * np.exp(-tt / 0.004) * 0.25
    env = np.minimum(1.0, tt / 0.003) * np.minimum(1.0, (dur - tt) / 0.02)
    return sfx.norm((body + atk) * env) * vel


def vibraphone(midi, dur=0.9, vel=0.6):
    f = mtof(midi)
    tt = sfx.t_(dur)
    trem = 1.0 + 0.14 * np.sin(2 * np.pi * 5.2 * tt)
    sig = (
        np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.42)
        + 0.28 * np.sin(2 * np.pi * f * 4.0 * tt) * np.exp(-tt / 0.11)
    ) * trem
    env = np.minimum(1.0, tt / 0.004) * np.minimum(1.0, (dur - tt) / 0.03)
    return sfx.norm(sig * env) * vel


def bass_pulse(midi, dur=0.22, vel=0.65):
    f = mtof(midi)
    tt = sfx.t_(dur)
    sig = (
        0.55 * np.sin(2 * np.pi * f * tt)
        + 0.35 * np.sin(2 * np.pi * f * 2.0 * tt)
        + 0.18 * np.sin(2 * np.pi * f * 3.0 * tt)
    ) * np.exp(-tt / 0.11)
    env = np.minimum(1.0, tt / 0.005) * np.minimum(1.0, (dur - tt) / 0.015)
    return sfx.norm(sig * env) * vel


def rim_tick(vel=0.5):
    d = 0.045
    tt = sfx.t_(d)
    x = sfx.hp(sfx.noise(d), 2600) * np.exp(-tt / 0.002) * 0.6 + np.sin(2 * np.pi * 1650 * tt) * np.exp(-tt / 0.007)
    return sfx.norm(x) * vel


def hat_closed(vel=0.3):
    d = 0.055
    tt = sfx.t_(d)
    return sfx.norm(sfx.hp(sfx.noise(d), 6500) * np.exp(-tt / 0.014)) * vel


def dry_kick(vel=0.65):
    d = 0.16
    tt = sfx.t_(d)
    f = 52 + 95 * np.exp(-tt / 0.018)
    ph = 2 * np.pi * np.cumsum(f) / SR
    sig = np.sin(ph) * np.exp(-tt / 0.055) + sfx.lp(sfx.noise(d), 500) * np.exp(-tt / 0.008) * 0.25
    return sfx.norm(sig) * vel


def foley_ruling(dur=0.6):
    tt = sfx.t_(dur)
    env = np.minimum(1.0, tt / 0.02) * np.minimum(1.0, (dur - tt) / 0.04)
    return sfx.norm(sfx.bp(sfx.noise(dur), 2200, 6200) * env) * 0.22


def foley_knife():
    d = 0.14
    tt = sfx.t_(d)
    sw = sfx.bp(sfx.noise(d), 2800, 7500) * np.exp(-tt / 0.022)
    ping = np.sin(2 * np.pi * 3400 * tt) * np.exp(-tt / 0.018) * 0.4
    return sfx.norm(sw + ping) * 0.55


def foley_paper():
    d = 0.22
    tt = sfx.t_(d)
    env = np.sin(np.pi * tt / d) ** 1.4
    return sfx.norm(sfx.bp(sfx.noise(d), 800, 3200) * env) * 0.28


def foley_stamp():
    c = sfx.clack(1.1, 0.7)
    th = sfx.thump(0.7, 92)[: len(c)]
    return sfx.norm(th + c) * 0.55


def foley_glide(dur=3.0, f0=220.0, f1=523.25):
    tt = sfx.t_(dur)
    u = np.clip(tt / max(dur, 1e-6), 0.0, 1.0)
    freqs = f0 + (f1 - f0) * u
    ph = 2 * np.pi * np.cumsum(freqs) / SR
    env = np.minimum(1.0, tt / 0.04) * np.minimum(1.0, (dur - tt) / 0.08)
    return sfx.norm((np.sin(ph) + 0.18 * np.sin(2 * ph)) * env) * 0.26


def in_windows(t, windows):
    return any(w["t0"] <= t < w["t1"] for w in windows)


def main():
    ev_data = json.load(open(os.path.join(HERE, "events.json"), encoding="utf-8"))
    meta = json.load(open(os.path.join(HERE, "out", "mix_meta.json"), encoding="utf-8"))
    dur = float(ev_data["dur"])
    silences = meta.get("silences", [])
    cues = meta.get("cues", [])
    n_samp = int(round(dur * SR))

    music = np.zeros((n_samp, 2), dtype=np.float64)
    foley = np.zeros((n_samp, 2), dtype=np.float64)
    amb = np.zeros((n_samp, 2), dtype=np.float64)
    voice = np.zeros((n_samp, 2), dtype=np.float64)

    room = sfx.bp(sfx.brown(dur), 120, 600) * 0.008
    amb[:, 0] = room
    amb[:, 1] = room

    # Detect glide windows so drums automatically drop during linear exceptions
    glide_wins = [{"t0": float(e["t"]), "t1": float(e["t"]) + float(e.get("dur", 3.0))} for e in ev_data["ev"] if e["type"] == "glide"]

    scale = [62, 64, 65, 67, 69, 71, 72, 74]
    bass_seq = [50, 50, 55, 53, 50, 50, 57, 55]
    beat = 0.5
    n_beats = int(dur / beat)

    for b in range(n_beats):
        t = b * beat
        if in_windows(t, silences) or t >= dur - 2.5:
            continue
        in_exc = in_windows(t, glide_wins)

        if not in_exc and t >= 2.0:
            if b % 2 == 0:
                sfx.add(music, dry_kick(0.32), t, gain=1.0, pan=0.0)
            else:
                sfx.add(music, rim_tick(0.24), t, gain=1.0, pan=0.12)
            sfx.add(music, hat_closed(0.14), t, gain=1.0, pan=-0.18)
            if t >= 12.0:
                sfx.add(music, hat_closed(0.10), t + 0.25, gain=1.0, pan=0.18)

        if not in_exc and t >= 7.0 and (b % 2 == 0 or t >= 14.0):
            sfx.add(music, bass_pulse(bass_seq[b % len(bass_seq)], 0.22, 0.26), t, gain=1.0, pan=-0.05)

        if not in_exc:
            m1 = scale[(b * 3 + (b // 8)) % len(scale)]
            sfx.add(music, marimba(m1, 0.34, 0.26), t, gain=1.0, pan=(0.25 if b % 2 == 0 else -0.25))
            if b % 4 == 0 and t >= 7.0:
                sfx.add(music, vibraphone(min(84, scale[(b // 4) % len(scale)] + 12), 0.85, 0.20), t, gain=1.0, pan=-0.15)

    # Procedural foley driven by events.json
    for ev in ev_data["ev"]:
        t = float(ev["t"])
        tp = ev["type"]
        if tp == "ruling":
            sfx.add(foley, foley_ruling(ev.get("dur", 0.6)), t, gain=0.9, pan=-0.1)
        elif tp == "snap":
            midi = NOTE_MIDI.get(ev.get("pitch", "C4"), 60)
            sfx.add(foley, sfx.click(1.05, 0.5), t, gain=0.9, pan=0.1)
            sfx.add(foley, marimba(midi, 0.35, 0.45), t, gain=0.8, pan=0.0)
        elif tp == "clack":
            sfx.add(foley, sfx.clack(1.0, 0.45), t, gain=0.85, pan=0.15)
        elif tp == "thump":
            sfx.add(foley, sfx.thump(0.55, 78), t, gain=0.9, pan=0.0)
        elif tp == "knife":
            sfx.add(foley, foley_knife(), t, gain=0.95, pan=0.0)
        elif tp == "paper":
            sfx.add(foley, foley_paper(), t, gain=0.85, pan=-0.15)
        elif tp == "stamp":
            sfx.add(foley, foley_stamp(), t, gain=0.9, pan=0.1)
        elif tp == "glide":
            sfx.add(foley, foley_glide(ev.get("dur", 3.0), ev.get("f0", 220), ev.get("f1", 523.25)), t, gain=0.9, pan=0.0)

    voice_env = np.zeros(n_samp, dtype=np.float64)
    voices_dir = os.path.join(HERE, "out", "voices")

    for c in cues:
        cid, t0 = c["id"], float(c["t0"])
        wav_path = os.path.join(voices_dir, f"{cid}.wav")
        if not os.path.exists(wav_path):
            continue
        wav, vsr = sf.read(wav_path, dtype="float32")
        if wav.ndim > 1:
            wav = wav.mean(axis=1)
        if vsr != SR:
            import soxr
            wav = soxr.resample(wav, vsr, SR)
        wav = sfx.compress(wav, thr=0.18, ratio=4.0, att=0.003, rel=0.07)
        wav = sfx.norm(wav, 0.72)
        sfx.add(voice, wav, t0, gain=1.0, pan=0.0)
        s = int(t0 * SR)
        e = min(n_samp, s + len(wav))
        if e > s:
            voice_env[s:e] = np.maximum(voice_env[s:e], np.abs(wav[: e - s]))

    from scipy.ndimage import uniform_filter1d
    active = uniform_filter1d((voice_env > 0.012).astype(np.float64), size=int(0.32 * SR))
    duck = 1.0 - 0.76 * np.clip(active * 2.5, 0.0, 1.0)
    music *= duck[:, None]
    amb *= duck[:, None]

    for w in silences:
        i0, i1 = int(float(w["t0"]) * SR), int(float(w["t1"]) * SR)
        music[i0:i1] = 0.0
        foley[i0:i1] = 0.0
        amb[i0:i1] = 0.0

    mix = voice * 0.95 + music * 0.34 + foley * 0.55 + amb * 0.45
    mix[:, 0] = sfx.limit(mix[:, 0], ceil=0.88)
    mix[:, 1] = sfx.limit(mix[:, 1], ceil=0.88)

    out_wav = os.path.join(HERE, "out", "mix.wav")
    sf.write(out_wav, mix.astype(np.float32), SR)
    print("Wrote", out_wav)


if __name__ == "__main__":
    main()
