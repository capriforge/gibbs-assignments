SNOWCHIP SFX - 140 winter-themed 8-bit sound effects + jingles

Folders
  wav/   44.1 kHz 16-bit mono WAV (peak-normalised to -1 dBFS)
  ogg/   Vorbis q5 versions of the same sounds (smaller, for web/mobile)
  synth.py  the generator. Every sound is rendered from a fixed seed, so you can
            regenerate the pack, change pitches/lengths, or make new variations:
            python3 synth.py my_build      (needs numpy; ffmpeg for OGG)
  manifest.json  name, category, seed, length and loudness of every file

Categories: ambience, combat, festive, jingles, movement, pickups, ui

The two *_loop jingles are bar-aligned for looping as menu/background music.

How it was made: all sounds are synthesised by code (square/triangle/noise
oscillators, FM bells, filtered noise). No samples, no recordings and no
machine-learning audio models were used. The generator code was written with
the help of an AI assistant (Claude) and checked by script (levels, lengths).

License: CC0 - see LICENSE.txt.
