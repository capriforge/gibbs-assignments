# Open Source Christmas and Winter Sounds
Free festive sound effects and music for mobile games, Steam games, and web games. Every file here is **CC0 1.0 (public domain)** or **public domain**. This library sits next to `Open_Source_Sounds/`, which holds general-purpose game sounds.
## Can I use these in a paid game?
- **Yes.** CC0 and public domain works can be used commercially, changed, and shared.
- **No credit is required.** Authors are listed in `SOUND_INDEX.csv` and `LICENSES/` if you want to credit them.
- You may ship these sounds inside a paid or free game on mobile, Steam, or the web.
- The license notes for each source are in `LICENSES/`.
## Folder layout
- `By_Length/` - ready-to-use OGG Vorbis files with plain names, grouped by length.
- `Original_Reference_Packs/` - the source files unchanged (MP3, WAV, FLAC, OGG) with their original names.
- `LICENSES/` - CC0 legal text, per-source license notes, and the full credit list for the soundboard picks.
- `SOUND_INDEX.csv` - every sound with its length, source, license, author, and source link.
## Grouping rule
Each folder holds clips rounded to that many seconds (minimum 1 second). For example, a 3.06-second clip goes in `3_seconds`, and a 94.5-second loop goes in `94_seconds`.

| Folder | Length | Clips |
|---|---|---:|
| `By_Length/1_second/` | 1 second | 244 |
| `By_Length/2_seconds/` | 2 seconds | 17 |
| `By_Length/3_seconds/` | 3 seconds | 12 |
| `By_Length/4_seconds/` | 4 seconds | 7 |
| `By_Length/5_seconds/` | 5 seconds | 6 |
| `By_Length/6_seconds/` | 6 seconds | 2 |
| `By_Length/7_seconds/` | 7 seconds | 4 |
| `By_Length/8_seconds/` | 8 seconds | 4 |
| `By_Length/9_seconds/` | 9 seconds | 1 |
| `By_Length/10_seconds/` | 10 seconds | 5 |
| `By_Length/11_seconds/` | 11 seconds | 5 |
| `By_Length/12_seconds/` | 12 seconds | 3 |
| `By_Length/13_seconds/` | 13 seconds | 5 |
| `By_Length/14_seconds/` | 14 seconds | 2 |
| `By_Length/15_seconds/` | 15 seconds | 1 |
| `By_Length/16_seconds/` | 16 seconds | 3 |
| `By_Length/17_seconds/` | 17 seconds | 2 |
| `By_Length/18_seconds/` | 18 seconds | 1 |
| `By_Length/20_seconds/` | 20 seconds | 2 |
| `By_Length/21_seconds/` | 21 seconds | 2 |
| `By_Length/23_seconds/` | 23 seconds | 1 |
| `By_Length/24_seconds/` | 24 seconds | 3 |
| `By_Length/25_seconds/` | 25 seconds | 1 |
| `By_Length/27_seconds/` | 27 seconds | 1 |
| `By_Length/28_seconds/` | 28 seconds | 2 |
| `By_Length/29_seconds/` | 29 seconds | 1 |
| `By_Length/30_seconds/` | 30 seconds | 1 |
| `By_Length/32_seconds/` | 32 seconds | 1 |
| `By_Length/34_seconds/` | 34 seconds | 1 |
| `By_Length/38_seconds/` | 38 seconds | 1 |
| `By_Length/43_seconds/` | 43 seconds | 2 |
| `By_Length/54_seconds/` | 54 seconds | 2 |
| `By_Length/61_seconds/` | 61 seconds | 1 |
| `By_Length/70_seconds/` | 70 seconds | 1 |
| `By_Length/71_seconds/` | 71 seconds | 1 |
| `By_Length/88_seconds/` | 88 seconds | 1 |
| `By_Length/93_seconds/` | 93 seconds | 1 |
| `By_Length/94_seconds/` | 94 seconds | 1 |

Total: **351 sounds** (29.4 MB), all in OGG Vorbis format.
## Sounds by source
| Source | Sounds | License | Link |
|---|---:|---|---|
| Snowchip SFX (winter 8-bit) | 140 | CC0 1.0 | [fverconvertman-sudo.itch.io/snowchip-sfx](https://fverconvertman-sudo.itch.io/snowchip-sfx) |
| Christmas Soundboard (CC0 and public domain picks) | 101 | CC0 1.0 / Public domain | [github.com/mayerwin/christmas-soundboard](https://github.com/mayerwin/christmas-soundboard) |
| OpenGameArt CC0 | 110 | CC0 1.0 | [opengameart.org](https://opengameart.org/) |

The Christmas Soundboard picks are the clips from that project that are CC0 1.0 or public domain, up to 100 seconds long. The longer public-domain band and choir carols (1-6 minutes) stay in the source project; this library keeps mostly short game-ready clips. Public-domain music includes recordings by U.S. Army Band and U.S. Air Force Band.
## Naming
- `xmas_bell_` = church bells, sleigh bells, handbells, jingles, wind chimes
- `xmas_carol_` = short carols by choirs and bands
- `xmas_santa_`, `xmas_voice_`, `xmas_kid_`, `xmas_elf_`, `xmas_stnick_` = voices, ho ho ho, elves, Saint Nicholas
- `xmas_winter_` = snow footsteps, snowballs, ice, reindeer
- `xmas_fire_` = fireplace and candle sounds
- `xmas_gift_`, `xmas_party_`, `xmas_magic_`, `xmas_door_`, `xmas_reindeer_` = presents, crackers and cheers, sparkles, doors, animals
- `xmas_music_` = music box carol, fireplace loops, crowd ambience
- `snowchip_` = 140 winter 8-bit game sounds and jingles (UI, pickups, snow, snowballs, jingles)
- `oga_` = OpenGameArt CC0 sounds: bell dings, snow footsteps (dry, wet, snow shoes, gravel, gravel and ice), fire loops, toy xylophone

The last number is a variant number (for example `snowchip_snow_step_01` to `_08`). Open several variants to avoid the same sound repeating.
## Format note
Source files were converted to OGG Vorbis (quality 5) so every sound in `By_Length/` plays in the same way in Godot, Unity, Unreal, GameMaker, Construct, and browsers. The untouched originals are in `Original_Reference_Packs/`.
