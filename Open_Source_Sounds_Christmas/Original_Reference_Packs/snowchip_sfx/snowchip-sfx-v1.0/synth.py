#!/usr/bin/env python3
"""Snowchip SFX generator.

Deterministic 8-bit / chiptune sound-effect synthesizer. Every sound in the
pack is rendered by this file from a fixed seed, so the whole pack can be
regenerated, tweaked and re-exported. Requires only numpy (+ ffmpeg for OGG).

Usage:  python3 synth.py OUT_DIR
License: CC0 1.0 (public domain dedication), same as the sounds.
"""
from __future__ import annotations

import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

SR = 44100
A4 = 440.0
NOTE_INDEX = {"C": -9, "C#": -8, "D": -7, "D#": -6, "E": -5, "F": -4, "F#": -3,
              "G": -2, "G#": -1, "A": 0, "A#": 1, "B": 2}


def note_hz(name: str) -> float:
    """'C5', 'F#4' -> frequency."""
    pitch, octave = name[:-1], int(name[-1])
    semis = NOTE_INDEX[pitch] + (octave - 4) * 12
    return A4 * 2 ** (semis / 12)


def n(dur: float) -> int:
    return max(1, int(dur * SR))


# ---------------------------------------------------------------- oscillators
def phase_from_freq(freq: np.ndarray) -> np.ndarray:
    return np.cumsum(freq / SR) % 1.0


def osc(wave_type: str, freq, dur: float, duty: float = 0.5, rng=None) -> np.ndarray:
    length = n(dur)
    f = np.broadcast_to(np.asarray(freq, dtype=float), (length,)).copy()
    ph = phase_from_freq(f)
    if wave_type == "square":
        return np.where(ph < duty, 1.0, -1.0)
    if wave_type == "triangle":
        # 4-bit stepped triangle like classic consoles
        tri = 1.0 - 4.0 * np.abs(ph - 0.5)
        return np.round(tri * 7.5) / 7.5
    if wave_type == "saw":
        return 2.0 * ph - 1.0
    if wave_type == "sine":
        return np.sin(2 * np.pi * ph)
    if wave_type == "noise":
        return lfsr_noise(f, rng)
    raise ValueError(wave_type)


def lfsr_noise(freq: np.ndarray, rng) -> np.ndarray:
    """Sample-and-hold noise clocked at `freq` (pitched noise channel)."""
    rng = rng or np.random.default_rng(0)
    clock = np.floor(np.cumsum(freq / SR)).astype(np.int64)
    steps = int(clock[-1]) + 2
    values = rng.choice([-1.0, 1.0], size=steps)
    return values[clock]


def white(dur: float, rng) -> np.ndarray:
    return rng.uniform(-1, 1, n(dur))


# ------------------------------------------------------------------ shaping
def env_adsr(length: int, a=0.005, d=0.05, s=0.6, r=0.1) -> np.ndarray:
    a_n, d_n, r_n = n(a), n(d), n(r)
    s_n = max(0, length - a_n - d_n - r_n)
    e = np.concatenate([
        np.linspace(0, 1, a_n, endpoint=False),
        np.linspace(1, s, d_n, endpoint=False),
        np.full(s_n, s),
        np.linspace(s, 0, r_n),
    ])
    if len(e) < length:
        e = np.pad(e, (0, length - len(e)))
    return e[:length]


def env_exp(length: int, decay: float, attack: float = 0.002) -> np.ndarray:
    t = np.arange(length) / SR
    e = np.exp(-t / max(decay, 1e-4))
    a_n = min(length, n(attack))
    e[:a_n] *= np.linspace(0, 1, a_n)
    return e


def slide(f0: float, f1: float, dur: float, curve: float = 1.0) -> np.ndarray:
    t = np.linspace(0, 1, n(dur)) ** curve
    return f0 * (f1 / f0) ** t


def vibrato(freq: np.ndarray, rate: float, depth: float) -> np.ndarray:
    t = np.arange(len(freq)) / SR
    return freq * (1 + depth * np.sin(2 * np.pi * rate * t))


def one_pole_lp(x: np.ndarray, cutoff) -> np.ndarray:
    cut = np.broadcast_to(np.asarray(cutoff, dtype=float), x.shape)
    alpha = 1 - np.exp(-2 * np.pi * cut / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += alpha[i] * (x[i] - acc)
        y[i] = acc
    return y


def hp(x: np.ndarray, cutoff: float) -> np.ndarray:
    return x - one_pole_lp(x, cutoff)


def bandpass(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return hp(one_pole_lp(one_pole_lp(x, hi), hi), lo)


def bitcrush(x: np.ndarray, bits: int = 6, hold: int = 1) -> np.ndarray:
    if hold > 1:
        x = np.repeat(x[::hold], hold)[: len(x)]
    q = 2 ** (bits - 1)
    return np.round(x * q) / q


def mix(*parts, offsets=None) -> np.ndarray:
    offsets = offsets or [0.0] * len(parts)
    end = max(n(o) + len(p) for p, o in zip(parts, offsets))
    out = np.zeros(end)
    for p, o in zip(parts, offsets):
        s = n(o) if o else 0
        out[s:s + len(p)] += p
    return out


def seq(parts, gap: float = 0.0) -> np.ndarray:
    chunks = []
    for p in parts:
        chunks.append(p)
        if gap:
            chunks.append(np.zeros(n(gap)))
    return np.concatenate(chunks)


def tone(wave_type, freq, dur, decay=None, duty=0.5, adsr=None, rng=None):
    x = osc(wave_type, freq, dur, duty=duty, rng=rng)
    if adsr:
        return x * env_adsr(len(x), *adsr)
    return x * env_exp(len(x), decay if decay is not None else dur / 3)


def finalize(x: np.ndarray, peak_db: float = -1.0) -> np.ndarray:
    x = x - np.mean(x)
    fade = min(len(x), n(0.006))
    x[-fade:] *= np.linspace(1, 0, fade)
    x[:min(len(x), 32)] *= np.linspace(0, 1, min(len(x), 32))
    peak = np.max(np.abs(x)) or 1.0
    return x / peak * 10 ** (peak_db / 20)


# ------------------------------------------------------------------- sounds
def ui_click(r, v):
    f = r.uniform(900, 2200)
    return tone("square", f, 0.035, decay=0.008, duty=r.choice([0.125, 0.25, 0.5]))


def ui_hover(r, v):
    f = r.uniform(1200, 2600)
    return tone("triangle", slide(f, f * 1.15, 0.05), 0.05, decay=0.02) * 0.7


def ui_confirm(r, v):
    root = r.choice([note_hz(x) for x in ["C5", "D5", "E5", "G5", "A5"]])
    steps = [1, 2 ** (4 / 12), 2 ** (7 / 12)] if v % 2 == 0 else [1, 2 ** (7 / 12), 2]
    d = r.uniform(0.045, 0.07)
    return seq([tone("square", root * s, d, decay=d * 0.8, duty=0.25) for s in steps])


def ui_cancel(r, v):
    root = r.choice([note_hz(x) for x in ["E5", "G5", "A5"]])
    d = r.uniform(0.06, 0.09)
    return seq([tone("square", root, d, decay=d, duty=0.5),
                tone("square", root * 2 ** (-5 / 12), d * 1.4, decay=d, duty=0.5)])


def ui_error(r, v):
    f = r.uniform(110, 180)
    d = 0.09
    buzz = lambda: tone("square", f, d, adsr=(0.002, 0.01, 0.9, 0.02), duty=0.25)
    return seq([buzz(), buzz()], gap=0.035) if v % 2 == 0 else tone(
        "saw", slide(f * 1.4, f, 0.25), 0.25, decay=0.12)


def ui_menu_open(r, v):
    f0 = r.uniform(300, 500)
    up = v % 2 == 0
    fr = slide(f0, f0 * 3, 0.12) if up else slide(f0 * 3, f0, 0.12)
    return tone("square", fr, 0.12, decay=0.06, duty=0.125)


def ui_toggle(r, v):
    f = r.uniform(600, 1100)
    return seq([tone("square", f, 0.025, decay=0.01),
                tone("square", f * (1.5 if v % 2 == 0 else 0.66), 0.03, decay=0.012)], gap=0.02)


def coin(r, v):
    a = note_hz(r.choice(["B5", "A5", "C6", "D6"]))
    d1, d2 = 0.06, r.uniform(0.25, 0.4)
    return seq([tone("square", a, d1, decay=1, duty=0.5) * 0.9,
                tone("square", a * 2 ** (5 / 12), d2, decay=d2 / 3, duty=0.5)])


def gem(r, v):
    base = note_hz(r.choice(["E6", "G6", "A6"]))
    notes = [base * 2 ** (s / 12) for s in (0, 4, 7, 12, 7, 12, 16)]
    return seq([tone("triangle", f, 0.035, decay=0.05) for f in notes]) * 0.9 + 0


def gift_pickup(r, v):
    base = note_hz(r.choice(["C5", "D5", "F5"]))
    arp = [0, 4, 7, 12, 16, 19, 24] if v % 2 == 0 else [0, 5, 9, 12, 17, 21, 24]
    body = seq([tone("square", base * 2 ** (s / 12), 0.04, decay=0.06, duty=0.25) for s in arp])
    return mix(body, sleigh_shake(r, 0) * 0.35, offsets=[0, 0.12])


def health(r, v):
    base = note_hz(r.choice(["C5", "E5", "G4"]))
    seqs = [0, 7, 12, 7, 12, 19]
    return seq([tone("triangle", vibrato(np.full(n(0.07), base * 2 ** (s / 12)), 12, 0.01),
                     0.07, decay=0.08) for s in seqs])


def powerup(r, v):
    f0 = r.uniform(180, 300)
    dur = r.uniform(0.5, 0.8)
    f = slide(f0, f0 * 6, dur)
    # stepped arpeggio feel
    steps = np.floor(np.arange(len(f)) / n(0.03)) % 3
    f = f * (1 + 0.25 * steps)
    return tone("square", f, dur, adsr=(0.005, 0.1, 0.7, 0.15), duty=0.25)


def jump(r, v):
    f0 = r.uniform(180, 320)
    dur = r.uniform(0.15, 0.25)
    kind = "square" if v % 2 == 0 else "triangle"
    return tone(kind, slide(f0, f0 * r.uniform(2.2, 3.2), dur, 0.6), dur, decay=dur / 2, duty=0.25)


def land(r, v):
    x = osc("noise", slide(2000, 300, 0.09), 0.09, rng=r)
    thump = tone("triangle", slide(140, 60, 0.09), 0.09, decay=0.04)
    return (x * env_exp(len(x), 0.025) * 0.5 + thump)


def dash(r, v):
    dur = r.uniform(0.18, 0.28)
    x = osc("noise", slide(8000, 1500, dur), dur, rng=r) * env_adsr(n(dur), 0.02, 0.05, 0.6, 0.1)
    return one_pole_lp(x, slide(9000, 1500, dur))


def ice_slide(r, v):
    dur = r.uniform(0.6, 0.9)
    x = white(dur, r)
    x = bandpass(x, 3000, 9000) * env_adsr(n(dur), 0.05, 0.1, 0.8, 0.3)
    shimmer = tone("sine", vibrato(np.full(n(dur), r.uniform(2400, 3200)), 9, 0.03), dur,
                   adsr=(0.05, 0.1, 0.4, 0.3)) * 0.25
    return x + shimmer


def snow_step(r, v):
    dur = r.uniform(0.11, 0.17)
    m = n(dur)
    x = white(dur, r)
    grains = (r.random(m) < 0.06).astype(float)
    grains = np.convolve(grains, np.hanning(60), mode="same")
    crunch = bandpass(x * grains, 600, 5000)
    return crunch * env_adsr(m, 0.01, 0.04, 0.7, 0.05)


def hit(r, v):
    dur = r.uniform(0.12, 0.2)
    noise = osc("noise", slide(r.uniform(3000, 6000), 400, dur), dur, rng=r)
    body = tone("square", slide(r.uniform(250, 400), 80, dur), dur, decay=dur / 3, duty=0.5)
    return noise * env_exp(n(dur), dur / 4) * 0.7 + body * 0.6


def snowball_throw(r, v):
    dur = r.uniform(0.2, 0.3)
    x = bandpass(white(dur, r), 800, 4000)
    e = np.sin(np.linspace(0, np.pi, n(dur))) ** 2
    return x * e


def snowball_splat(r, v):
    dur = r.uniform(0.18, 0.28)
    x = white(dur, r)
    x = one_pole_lp(x, slide(5000, 500, dur)) * env_exp(n(dur), dur / 3, attack=0.001)
    thud = tone("sine", slide(180, 70, dur), dur, decay=0.05)
    sparkle = snow_step(r, v)
    return mix(x * 1.6 + thud * 0.6, sparkle * 0.5, offsets=[0, 0.03])


def explosion(r, v):
    dur = r.uniform(0.6, 1.1)
    x = osc("noise", slide(r.uniform(1500, 2500), 60, dur, 0.5), dur, rng=r)
    x = x * env_exp(n(dur), dur / 3.5, attack=0.003)
    rumble = tone("triangle", slide(90, 35, dur), dur, decay=dur / 3)
    return bitcrush(x * 0.9 + rumble * 0.6, bits=6, hold=2)


def laser(r, v):
    dur = r.uniform(0.15, 0.3)
    f0 = r.uniform(1200, 2400)
    return tone("square", slide(f0, f0 * r.uniform(0.1, 0.25), dur, 0.7), dur,
                decay=dur / 2, duty=r.choice([0.125, 0.25]))


def sparkle(r, v):
    out = []
    count = r.integers(6, 11)
    span = r.uniform(0.35, 0.6)
    for _ in range(count):
        f = r.uniform(2500, 6500)
        out.append((tone("sine", f, 0.18, decay=0.05) * r.uniform(0.3, 1.0), r.uniform(0, span)))
    return mix(*[p for p, _ in out], offsets=[o for _, o in out])


def jingle_bell(r, f0, dur=0.5):
    """Small metallic bell: inharmonic partials with fast decay."""
    m = n(dur)
    t = np.arange(m) / SR
    partials = [(1.0, 1.0, 0.16), (2.76, 0.6, 0.09), (5.4, 0.35, 0.05), (8.93, 0.2, 0.03)]
    x = np.zeros(m)
    for ratio, amp, dec in partials:
        x += amp * np.sin(2 * np.pi * f0 * ratio * (1 + r.uniform(-0.004, 0.004)) * t) * np.exp(-t / dec)
    return x


def sleigh_shake(r, v):
    hits = r.integers(5, 9)
    span = r.uniform(0.35, 0.6)
    parts, offs = [], []
    for i in range(hits):
        base_t = i * span / hits + r.uniform(-0.01, 0.01)
        for _ in range(r.integers(2, 4)):
            parts.append(jingle_bell(r, r.uniform(2200, 3600), 0.4) * r.uniform(0.2, 0.6))
            offs.append(max(0.0, base_t + r.uniform(0, 0.02)))
        rattle = bandpass(white(0.04, r), 4000, 12000) * env_exp(n(0.04), 0.01) * 0.4
        parts.append(rattle)
        offs.append(max(0.0, base_t))
    return mix(*parts, offsets=offs)


def bell_ding(r, v):
    """Tubular-ish FM bell."""
    f = note_hz(r.choice(["G5", "A5", "C6", "E6"]))
    dur = r.uniform(1.0, 1.6)
    m = n(dur)
    t = np.arange(m) / SR
    index = 4.0 * np.exp(-t / 0.25)
    modr = r.choice([1.4, 3.5, 2.0])
    x = np.sin(2 * np.pi * f * t + index * np.sin(2 * np.pi * f * modr * t))
    return x * np.exp(-t / (dur / 4))


def magic_chime(r, v):
    base = note_hz(r.choice(["C6", "D6", "E6"]))
    scale = [0, 2, 4, 7, 9, 12, 14, 16, 19]
    if v % 2:
        scale = scale[::-1]
    parts = [jingle_bell(r, base * 2 ** (s / 12) / 2, 0.6) * 0.6 for s in scale]
    return mix(*parts, offsets=[i * 0.05 for i in range(len(parts))])


def present_open(r, v):
    dur = 0.25
    rustle = bandpass(white(dur, r), 1500, 7000) * env_adsr(n(dur), 0.01, 0.05, 0.5, 0.1) * 0.6
    reveal = magic_chime(r, v) * 0.7
    return mix(rustle, reveal, offsets=[0, 0.18])


def fire_crackle(r, v):
    dur = r.uniform(1.2, 1.8)
    m = n(dur)
    x = np.zeros(m)
    for _ in range(r.integers(18, 30)):
        pos = r.integers(0, m - n(0.02))
        pop = white(0.012, r) * env_exp(n(0.012), 0.003) * r.uniform(0.3, 1.0)
        x[pos:pos + len(pop)] += pop
    hiss = one_pole_lp(white(dur, r), 1200) * 0.15
    return hp(x, 800) + hiss * env_adsr(m, 0.2, 0.1, 0.8, 0.3)


def wind_gust(r, v):
    dur = r.uniform(1.4, 2.2)
    m = n(dur)
    cutoff = 400 + 1400 * np.sin(np.linspace(0, np.pi, m)) ** 2 * r.uniform(0.6, 1.0)
    x = one_pole_lp(one_pole_lp(white(dur, r), cutoff), cutoff * 1.5)
    return x * np.sin(np.linspace(0, np.pi, m))


# ----------------------------------------------------------------- jingles
def melody(notes, bpm, wave_type="square", duty=0.5, bass=None, bass_wave="triangle",
           lead_gain=0.55, bass_gain=0.6, legato=0.9, drums=None, r=None):
    beat = 60.0 / bpm
    def voice(ns, wt, gain, dty):
        parts = []
        for name, beats in ns:
            d = beats * beat
            if name == "-":
                parts.append(np.zeros(n(d)))
                continue
            f = note_hz(name)
            on = d * legato
            x = osc(wt, vibrato(np.full(n(on), f), 5.5, 0.004), on, duty=dty)
            x *= env_adsr(len(x), 0.004, 0.06, 0.7, min(0.05, on / 3))
            parts.append(np.concatenate([x, np.zeros(n(d) - len(x))]) if n(d) > len(x) else x)
        return np.concatenate(parts) * gain
    lead = voice(notes, wave_type, lead_gain, duty)
    layers = [lead]
    if bass:
        layers.append(voice(bass, bass_wave, bass_gain, 0.5))
    if drums:
        layers.append(drum_track(drums, beat, r) * 0.5)
    return mix(*layers)


def drum_track(pattern: str, beat: float, r) -> np.ndarray:
    step = beat / 2
    parts = []
    for ch in pattern:
        if ch == "k":
            x = tone("triangle", slide(160, 45, step), step, decay=0.05)
        elif ch == "s":
            x = osc("noise", np.full(n(step), 6000), step, rng=r) * env_exp(n(step), 0.04)
        elif ch == "h":
            x = bandpass(white(step, r), 6000, 14000) * env_exp(n(step), 0.015) * 0.6
        else:
            x = np.zeros(n(step))
        parts.append(x)
    return np.concatenate(parts)


JINGLES = {
    "jingle_level_start_01": dict(
        notes=[("C5", .5), ("E5", .5), ("G5", .5), ("C6", 1.5)],
        bass=[("C3", 1), ("G3", 1), ("C3", 1)], bpm=150, duty=0.25),
    "jingle_level_start_02": dict(
        notes=[("G4", .25), ("A4", .25), ("B4", .25), ("D5", .25), ("G5", .5), ("D5", .25), ("G5", 1.25)],
        bass=[("G2", 1), ("D3", 1), ("G2", 1)], bpm=140, duty=0.5),
    "jingle_level_complete_01": dict(
        notes=[("E5", .5), ("G5", .5), ("C6", .5), ("B5", .25), ("C6", .25), ("D6", .5), ("E6", 1.5)],
        bass=[("C3", 1), ("A2", 1), ("G2", 1), ("C3", 1)], bpm=160, duty=0.25, drums="khskhshk"),
    "jingle_level_complete_02": dict(
        notes=[("A5", .25), ("F5", .25), ("C6", .5), ("A5", .25), ("C6", .25), ("F6", 1.5)],
        bass=[("F3", 1), ("C3", 1), ("F2", 1)], bpm=150, duty=0.5),
    "jingle_game_over_01": dict(
        notes=[("E5", .75), ("D#5", .75), ("D5", .75), ("C#5", 2)],
        bass=[("A3", .75), ("G#3", .75), ("G3", .75), ("F#3", 2)], bpm=110, duty=0.5),
    "jingle_game_over_02": dict(
        notes=[("C5", .5), ("G4", .5), ("E4", .5), ("A4", .33), ("B4", .33), ("A4", .34), ("G#4", .5), ("A#4", .5), ("G#4", .5), ("G4", .25), ("F4", .25), ("G4", 1.5)],
        bass=[("C3", 1.5), ("F3", 1), ("G#2", 1.5), ("C3", 2)], bpm=140, duty=0.25),
    "jingle_victory_fanfare_01": dict(
        notes=[("C5", .33), ("C5", .33), ("C5", .34), ("C5", 1), ("G#4", 1), ("A#4", 1), ("C5", .67), ("A#4", .33), ("C5", 2)],
        bass=[("C3", 1), ("C3", 1), ("G#2", 1), ("A#2", 1), ("C3", 2)], bpm=150, duty=0.25, drums="khkhkhkhkhkh"),
    "jingle_victory_fanfare_02": dict(
        notes=[("G5", .25), ("G5", .25), ("G5", .25), ("E6", 1.25), ("D6", .5), ("C6", .5), ("D6", .5), ("E6", 2)],
        bass=[("C3", 1), ("E3", 1), ("G3", 1), ("C3", 2)], bpm=150, duty=0.5, drums="kkhskhskhskh"),
    "jingle_snowfall_menu_loop": dict(
        notes=[("E5", 1), ("G5", .5), ("A5", .5), ("G5", 1), ("E5", 1), ("D5", 1), ("E5", .5), ("G5", .5), ("C5", 2),
               ("E5", 1), ("G5", .5), ("A5", .5), ("B5", 1), ("A5", 1), ("G5", 1), ("A5", .5), ("F#5", .5), ("G5", 2)],
        bass=[("C3", 2), ("A2", 2), ("F2", 2), ("G2", 2), ("C3", 2), ("E3", 2), ("A2", 2), ("D3", 1), ("G2", 1)],
        bpm=100, duty=0.25, wave_type="triangle", legato=0.95),
    "jingle_cozy_cabin_loop": dict(
        notes=[("A4", .5), ("C5", .5), ("E5", 1), ("D5", .5), ("C5", .5), ("D5", 1), ("E5", .5), ("G5", .5), ("A5", 1), ("G5", .5), ("E5", .5), ("D5", 1),
               ("A4", .5), ("C5", .5), ("E5", 1), ("D5", .5), ("C5", .5), ("A4", 1), ("G4", .5), ("C5", .5), ("B4", 1), ("A4", 2)],
        bass=[("A2", 2), ("F2", 2), ("C3", 2), ("G2", 2), ("A2", 2), ("F2", 2), ("E2", 2), ("A2", 2)],
        bpm=96, duty=0.125, drums="kh-hsh-h" * 4),
}


# ------------------------------------------------------------------ catalog
CATALOG = [
    # (category, base name, generator, count)
    ("ui", "ui_click", ui_click, 6),
    ("ui", "ui_hover", ui_hover, 4),
    ("ui", "ui_confirm", ui_confirm, 6),
    ("ui", "ui_cancel", ui_cancel, 4),
    ("ui", "ui_error", ui_error, 4),
    ("ui", "ui_menu_open_close", ui_menu_open, 4),
    ("ui", "ui_toggle", ui_toggle, 4),
    ("pickups", "pickup_coin", coin, 8),
    ("pickups", "pickup_gem", gem, 4),
    ("pickups", "pickup_gift", gift_pickup, 4),
    ("pickups", "pickup_health", health, 4),
    ("pickups", "powerup", powerup, 6),
    ("movement", "jump", jump, 6),
    ("movement", "land", land, 3),
    ("movement", "dash", dash, 3),
    ("movement", "ice_slide", ice_slide, 3),
    ("movement", "snow_step", snow_step, 8),
    ("combat", "hit", hit, 6),
    ("combat", "snowball_throw", snowball_throw, 4),
    ("combat", "snowball_splat", snowball_splat, 4),
    ("combat", "explosion", explosion, 4),
    ("combat", "laser", laser, 4),
    ("festive", "sparkle", sparkle, 6),
    ("festive", "sleigh_bells", sleigh_shake, 4),
    ("festive", "bell_ding", bell_ding, 4),
    ("festive", "magic_chime", magic_chime, 4),
    ("festive", "present_open", present_open, 3),
    ("ambience", "fire_crackle", fire_crackle, 3),
    ("ambience", "wind_gust", wind_gust, 3),
]


def write_wav(path: Path, x: np.ndarray) -> None:
    data = (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data)


def render_all(out: Path, ogg: bool = True) -> list[dict]:
    manifest = []
    for cat, base, gen, count in CATALOG:
        for v in range(count):
            seed = sum(map(ord, base)) * 1000 + v
            r = np.random.default_rng(seed)
            x = finalize(gen(r, v), peak_db=-1.0)
            manifest.append(_save(out, cat, f"{base}_{v + 1:02d}", x, seed, ogg))
    for name, spec in JINGLES.items():
        r = np.random.default_rng(sum(map(ord, name)))
        spec = dict(spec)
        bpm = spec.pop("bpm")
        x = melody(spec.pop("notes"), bpm, r=r, **spec)
        x = finalize(x, peak_db=-1.5)
        manifest.append(_save(out, "jingles", name, x, sum(map(ord, name)), ogg))
    return manifest


def _save(out: Path, cat: str, name: str, x: np.ndarray, seed: int, ogg: bool) -> dict:
    wav_dir = out / "wav" / cat
    wav_dir.mkdir(parents=True, exist_ok=True)
    wav_path = wav_dir / f"{name}.wav"
    write_wav(wav_path, x)
    entry = {"category": cat, "name": name, "seed": seed,
             "seconds": round(len(x) / SR, 3),
             "peak_dbfs": round(20 * np.log10(np.max(np.abs(x)) + 1e-12), 2),
             "rms_dbfs": round(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12), 2),
             "wav": str(wav_path.relative_to(out))}
    if ogg:
        ogg_dir = out / "ogg" / cat
        ogg_dir.mkdir(parents=True, exist_ok=True)
        ogg_path = ogg_dir / f"{name}.ogg"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav_path),
                        "-c:a", "libvorbis", "-q:a", "5", str(ogg_path)], check=True)
        entry["ogg"] = str(ogg_path.relative_to(out))
    return entry


if __name__ == "__main__":
    out_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "build")
    out_dir.mkdir(parents=True, exist_ok=True)
    items = render_all(out_dir, ogg="--no-ogg" not in sys.argv)
    (out_dir / "manifest.json").write_text(json.dumps(items, indent=1))
    print(f"rendered {len(items)} sounds -> {out_dir}")
