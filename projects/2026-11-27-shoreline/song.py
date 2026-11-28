#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.9"
# dependencies = [
#     "numpy",
#     "progic @ git+https://github.com/robenkleene/progic@a603d250a6d8fdd53f7ba74629de5253a447b27c",
#     "soundfile",
# ]
# ///
"""Builds "Shoreline", a trance track, as `Shoreline <VERSION>.logicx` beside
this script, from the template in `Assets/` and library sounds, with `progic`:

    uv run song.py

Ambience, a 127 kick, shimmering generated drums, and a Purpose melody from
bar 65. It starts on the kick, for mixing in, and runs about 8 minutes. Over
it, after Ricardo Villalobos's "Primer Encuentro Latino-Americano" and
"Erso", play pitched, shuffled 808 congas, rims, and toms in loops of odd
lengths, whose effects keep changing as they move between copies of the drums
with different effects, and wonky blips from Mania and Depth.

`Assets/` holds exactly what the song uses that can't be found elsewhere: the
build stops if a file it names is missing, or if a file there is never named.

The ambience is sounds from the user's libraries on the Macs, in `LIBRARY`,
fetched over SSH into `Cache/` the first time they're needed, then made into
the loops the song uses. `Cache/` can be deleted to fetch and make them again.
"""

import json
import random
import subprocess
import sys
from pathlib import Path
from shlex import quote

import numpy as np
import soundfile as sf

NAME = "Shoreline"
# `VERSION` is bumped for each attempt, so earlier builds stay beside this one.
VERSION = 4
TEMPLATE = "Template.logicx"

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "Assets"
CACHE = HERE / "Cache"
used = set()


def asset(name):
    """Returns `name` for an edit file, recording that the song uses it."""
    if not (ASSETS / name).exists():
        sys.exit(f"Missing asset: {name}")
    used.add(name)
    return name


ADOBE = "~/Documents/Audio/Adobe/Adobe Audition Sound Effects/Ambience_2/"
FCP = "/Library/Audio/Apple Loops/Apple/Final Cut Pro Sound Effects/Ambience/"
# Each sound the song uses, by the name it has in Logic, and the Mac and path
# it's in. The Final Cut Pro sound effects are only on the MacBook Pro.
LIBRARY = {
    "Ocean Shore 01.wav": ("mac-mini", ADOBE + "Ambience Ocean Shore 01.wav"),
    "Nature Field Windy 02.wav": ("mac-mini", ADOBE + "Ambience Nature Field Windy 02.wav"),
    "Traffic In Rain From Bridge 01.wav": ("mac-mini", ADOBE + "Ambience Traffic In Rain From Bridge 01.wav"),
    "Beach FX 01.wav": ("macbook-pro", FCP + "Beach FX 01.caf"),
    "Cave and Wind.wav": ("macbook-pro", FCP + "Cave and Wind.caf"),
    "City 1.wav": ("macbook-pro", FCP + "City 1.caf"),
}


def fetch(name):
    """Returns the path of library sound `name` in `Cache/Library`, converted
    on its Mac to a 24-bit WAV at 44.1 kHz and copied there if it's missing."""
    out = CACHE / "Library" / name
    if not out.exists():
        host, path = LIBRARY[name]
        # `~/` is left unquoted, so the Mac's shell expands it.
        src = "~/" + quote(path[2:]) if path.startswith("~/") else quote(path)
        tmp = "/tmp/agents-songs/" + name
        print(f"Fetching {name} from {host}", file=sys.stderr)
        subprocess.run(["ssh", host, f"mkdir -p /tmp/agents-songs && afconvert -f WAVE -d LEI24@44100 {src} {quote(tmp)}"], check=True)
        out.parent.mkdir(parents=True, exist_ok=True)
        # `scp` copies over SFTP, which takes the path as it is, unquoted.
        subprocess.run(["scp", "-q", f"{host}:{tmp}", str(out)], check=True)
        subprocess.run(["ssh", host, "rm -r /tmp/agents-songs"], check=True)
    return out


def loop(name, fade=4.0, target=-24.0, ceiling=-1.0):
    """Returns the path of library sound `name` made into a seamless loop in
    `Cache/Loops`: its last `fade` seconds crossfaded (equal power) into its
    start, so it repeats back to back without a jump, and its gain set to
    `target` dBFS RMS without peaks over `ceiling`."""
    out = CACHE / "Loops" / name
    if not out.exists():
        d, rate = sf.read(fetch(name), always_2d=True)
        n = int(fade * rate)
        t = np.linspace(0, np.pi / 2, n)[:, None]
        body = d[:-n].copy()
        body[:n] = d[:n] * np.sin(t) + d[-n:] * np.cos(t)
        rms = 20 * np.log10(np.sqrt(np.mean(body ** 2)))
        peak = 20 * np.log10(np.abs(body).max())
        gain = min(target - rms, ceiling - peak)
        out.parent.mkdir(parents=True, exist_ok=True)
        sf.write(out, body * 10 ** (gain / 20), rate, subtype="PCM_24")
    return str(out)


def rotated(name, quarters, letter):
    """Returns the path of the loop of `name` rotated to start `quarters`
    quarters of the way through, named with `letter`, e.g., `Foo B.wav`."""
    out = CACHE / "Loops" / name.replace(".wav", f" {letter}.wav")
    if not out.exists():
        d, rate = sf.read(loop(name), always_2d=True)
        sf.write(out, np.roll(d, -quarters * len(d) // 4, axis=0), rate, subtype="PCM_24")
    return str(out)


BPM = 132
END = 265
# The ambience is loops, level-matched and crossfaded to repeat seamlessly.
# `OCEANS` is the ocean loop and it rotated by a quarter, a half, and three
# quarters, so each swell of it starts somewhere else in the recording.
OCEANS = [loop("Ocean Shore 01.wav")] + [rotated("Ocean Shore 01.wav", k, c) for k, c in enumerate("BCD", 1)]

# Sections, by bar
INTRO, GROOVE, BUILD, MELODY, BREAK, DROP = 1, 17, 49, 65, 129, 145
# A second groove without the lead, a short breakdown, and a second drop
BRIDGE, BREAK2, DROP2, OUTRO = 177, 209, 225, 249

rng = random.Random(1)


def bars(a, b):
    return range(a, b)


def drum_region(bar, length_bars, hits, name=None):
    """A region of `hits`, (quarter-note start, pitch, velocity)."""
    r = {"bar": bar, "length_bars": length_bars,
         "notes": [{"start": round(s, 4), "length": 0.125, "pitch": p, "velocity": max(1, min(127, int(v)))}
                   for s, p, v in hits]}
    if name:
        r["name"] = name
    return r


def kick(spans):
    regions = []
    for a, b in spans:
        hits = [(q, 36, 127) for q in range(0, (b - a) * 4)]
        regions.append(drum_region(a, b - a, hits, "Kick"))
    return regions


def clap(spans):
    regions = []
    for a, b in spans:
        hits = []
        for bar in range(b - a):
            for beat in (1, 3):
                hits.append((bar * 4 + beat, 39, rng.randint(100, 118)))
        regions.append(drum_region(a, b - a, hits, "Clap"))
    return regions


def shimmer(spans, pitch, base, swing_density, offbeat=False):
    """Sixteenths whose density and accents drift every 2 bars, so the
    pattern keeps shifting."""
    regions = []
    for a, b in spans:
        hits = []
        density = swing_density
        accent = rng.randrange(4)
        for bar in range(b - a):
            if bar % 2 == 0:
                density = min(0.95, max(0.25, density + rng.uniform(-0.15, 0.15)))
                accent = (accent + rng.choice((0, 1, 3))) % 4
            for step in range(16):
                q = bar * 4 + step / 4
                if offbeat and step % 4 == 2:
                    hits.append((q, pitch, base + 12 + rng.randint(-6, 6)))
                    continue
                if offbeat:
                    continue
                if rng.random() < density:
                    v = base + (14 if step % 4 == accent else 0) + rng.randint(-12, 8)
                    hits.append((q, pitch, v))
        regions.append(drum_region(a, b - a, hits))
    return regions


def sparse(spans, pitch, chance, base):
    regions = []
    for a, b in spans:
        hits = [(bar * 4 + step / 4, pitch, base + rng.randint(-15, 10))
                for bar in range(b - a) for step in range(16) if rng.random() < chance]
        regions.append(drum_region(a, b - a, hits))
    return regions


def roll(bar, length_bars, pitch):
    """A snare roll speeding up and rising to the next section."""
    hits = []
    total = length_bars * 4
    q = 0.0
    while q < total:
        frac = q / total
        hits.append((q, pitch, 50 + 70 * frac))
        q += 1 if frac < 0.25 else 0.5 if frac < 0.5 else 0.25 if frac < 0.85 else 0.125
    return [drum_region(bar, length_bars, hits, "Roll")]


def ambience(track, name, file, spans, points):
    return {"track": track, "name": name, "clear_regions": True,
            "audio_regions": [{"bar": a, "file": loop(file), "until": {"bar": b}} for a, b in spans],
            "automation": [{"param": "volume", "points": [{"bar": b, "db": d} for b, d in points]}]}


def swells(track, name, files, shapes):
    """A sound that comes and goes: each swell, (fade in from, full from, full
    until, faded out by, dB), is its own region, cycling through `files` so
    each starts somewhere else in the recording."""
    regions, points = [], []
    for i, (a, b, c, d, db) in enumerate(shapes):
        regions.append({"bar": a, "file": files[i % len(files)], "until": {"bar": d}})
        points += [{"bar": a, "db": SILENT}, {"bar": b, "db": db}, {"bar": c, "db": db}]
        if d < END:
            points.append({"bar": d, "db": SILENT})
    return {"track": track, "name": name, "clear_regions": True, "audio_regions": regions,
            "automation": [{"param": "volume", "points": points}]}


def pan_sweep(period_bars, depth, start=1, end=END):
    pts, left = [], True
    for bar in range(start, end + 1, period_bars // 2):
        pts.append({"bar": bar, "value": 64 + (-depth if left else depth)})
        left = not left
    return {"param": "pan", "points": pts}


SILENT = -96

tracks = [
    # The generators play from the start whatever the regions, so the spare
    # ones are silenced

    # Chords: E-Piano with Purpose's chords, washed in reverb
    {"track": 2, "name": "Chords",
     "plugins": [
         {"plugin": "Purpose", "params": {
             "key": 9, "scale": 1, "chords": 4, "length": 3, "progression_seed": 31,
             "track1_mode": 0, "track1_notes": 3, "track1_chord_shape": 1, "track1_lowest": 57,
             "track1_division": 5, "track1_steps": 4, "track1_pulses": 1, "track1_duration": 6,
             "track1_velocity": 70, "track1_variation": 15, "track1_randomize": 0}},
         {"add": {"track": 22, "plugin": "ChromaVerb"}},
     ],
     "automation": [{"param": "volume", "points": [
         {"bar": 1, "db": SILENT}, {"bar": 9, "db": SILENT}, {"bar": 17, "db": -6},
         {"bar": 49, "db": -6}, {"bar": 65, "db": -10}, {"bar": 129, "db": -10},
         {"bar": 133, "db": 0}, {"bar": 144, "db": 0}, {"bar": 145, "db": -8},
         {"bar": 177, "db": -6}, {"bar": 209, "db": -6}, {"bar": 213, "db": 0}, {"bar": 224, "db": 0},
         {"bar": 225, "db": -8}, {"bar": 249, "db": -8}, {"bar": 261, "db": SILENT}]}]},

    # Drums: Modular Drop pieces, pitches as the kit's pads
    {"track": 23, "name": "Kick", "volume": 90, "clear_regions": True,
     "regions": kick([(INTRO, GROOVE), (GROOVE, BUILD), (BUILD, BUILD + 15), (MELODY, BREAK), (DROP, BRIDGE),
                  (BRIDGE, BREAK2), (DROP2, OUTRO), (OUTRO, OUTRO + 8)])},
    {"track": 27, "name": "Clap", "volume": 66,
     "regions": clap([(33, BUILD), (BUILD, MELODY - 1), (MELODY, BREAK), (DROP, BRIDGE),
                  (BRIDGE + 8, BREAK2), (DROP2, OUTRO)])},
    {"track": 24, "name": "Roll", "volume": 70, "regions": roll(BUILD + 12, 4, 38) + roll(DROP - 4, 4, 38) + roll(DROP2 - 4, 4, 38)},
    {"track": 28, "name": "Hats", "volume": 110,
     "plugins": [{"add": {"track": 22, "plugin": "Phaser"}}],
     "regions": shimmer([(GROOVE, BREAK), (DROP, BREAK2), (DROP2, OUTRO + 8)], 42, 78, 0.0, offbeat=True),
     "automation": [pan_sweep(8, 14)]},
    {"track": 29, "name": "Shimmer Hats", "volume": 100,
     "plugins": [{"add": {"track": 22, "plugin": "St-Delay"}}, {"add": {"track": 22, "plugin": "Phaser"}}],
     "regions": shimmer([(25, BREAK), (BREAK + 8, BREAK2), (BREAK2 + 8, OUTRO)], 44, 72, 0.55),
     "automation": [pan_sweep(4, 30)]},
    {"track": 36, "name": "Shaker", "volume": 100,
     "plugins": [{"add": {"track": 22, "plugin": "ChromaVerb"}}],
     "regions": shimmer([(9, OUTRO + 12)], 70, 66, 0.7),
     "automation": [pan_sweep(16, 40)]},
    {"track": 30, "name": "Open Hat", "volume": 95,
     "regions": sparse([(BUILD, BREAK), (DROP, BREAK2), (DROP2, OUTRO)], 46, 0.04, 80)},
    {"track": 32, "name": "Ride", "volume": 90,
     "regions": shimmer([(MELODY, BREAK), (DROP, BRIDGE), (DROP2, OUTRO)], 51, 70, 0.0, offbeat=True)},
    {"track": 37, "name": "Perc FX 1", "volume": 85,
     "plugins": [{"add": {"track": 22, "plugin": "St-Delay"}}],
     "regions": sparse([(GROOVE, OUTRO)], 37, 0.03, 85), "automation": [pan_sweep(8, 50)]},
    {"track": 38, "name": "Perc FX 2", "volume": 85,
     "plugins": [{"add": {"track": 22, "plugin": "ChromaVerb"}}],
     "regions": sparse([(BUILD, OUTRO)], 39, 0.02, 80), "automation": [pan_sweep(12, 50)]},
    {"track": 31, "name": "Crash", "volume": 62,
     "regions": [drum_region(b, 1, [(0, 49, 110)]) for b in (GROOVE, BUILD, MELODY, 97, DROP, 161, BRIDGE, DROP2, 241)]},

    # Perc: Mania's polyrhythms on a metallic Depth, both randomizing on their
    # own every few bars
    {"track": 46, "name": "Shimmer Perc",
     "plugins": [
         {"plugin": "Mania", "params": {
             "rand_auto": 16,
             "track1_note": 36, "track1_steps": 16, "track1_pulses": 7, "track1_division": 2,
             "track2_enabled": 1, "track2_note": 36, "track2_steps": 12, "track2_pulses": 5, "track2_division": 2,
             "track2_rotate": 3,
             "track3_enabled": 1, "track3_note": 36, "track3_steps": 10, "track3_pulses": 3, "track3_division": 2,
             "track3_rotate": 1,
             "rand_velocity_min": 60, "rand_velocity_max": 115}},
         {"plugin": "Depth", "params": {
             "1-OscShape": 6, "1-OscFreq": 3200, "1-PitchEnvAmt": 0, "1-AmpAttack": 0, "1-AmpDecay": 90,
             "1-Gain": -8, "1-Overtone": 30,
             "2-OscShape": 4, "2-AmpDecay": 40, "2-Gain": -14,
             "FiltType": 1, "FiltFreq": 4000, "FiltQ": 2, "Vol": -4,
             "RandAuto": 16,
             "1-RandOscFreq-Min": 1800, "1-RandOscFreq-Max": 7000,
             "1-RandOscDecay-Min": 30, "1-RandOscDecay-Max": 220,
             "1-RandOscPchEnvAmt": 0, "1-RandOscPchEnvDur": 0, "1-RandOscPchEnvCur": 0,
             "2-RandOscFreq": 0, "2-RandOscDecay-Min": 10, "2-RandOscDecay-Max": 80,
             "RandFiltFreq-Min": 2500, "RandFiltFreq-Max": 9000, "RandFiltQ-Min": 1, "RandFiltQ-Max": 4}},
         {"add": {"track": 22, "plugin": "St-Delay"}},
     ],
     "automation": [
         {"param": "volume", "points": [
             {"bar": 1, "db": SILENT}, {"bar": 5, "db": -26}, {"bar": 17, "db": -12}, {"bar": 129, "db": -10},
             {"bar": 145, "db": -8}, {"bar": 177, "db": -10}, {"bar": 225, "db": -8}, {"bar": 249, "db": -10},
             {"bar": END, "db": SILENT}]},
         pan_sweep(8, 35)]},

    # Bass: Purpose's chord roots on the offbeats, a saw from Depth
    {"track": 47, "name": "Bass",
     "plugins": [
         {"plugin": "Purpose", "params": {
             "key": 9, "scale": 1, "chords": 4, "length": 3, "progression_seed": 31,
             "track1_mode": 0, "track1_notes": 0, "track1_lowest": 33, "track1_range": 0,
             "track1_division": 3, "track1_steps": 8, "track1_pulses": 4, "track1_rotate": 1,
             "track1_duration": 3, "track1_velocity": 100, "track1_variation": 10, "track1_randomize": 0}},
         {"plugin": "Depth", "params": {
             "1-OscShape": 3, "1-OscNote": 1, "1-PitchEnvAmt": 0, "1-AmpAttack": 2, "1-AmpDecay": 300,
             "1-Gain": -4, "2-OscShape": 2, "2-OscNote": 1, "2-OscSemi": -12, "2-AmpDecay": 200, "2-Gain": -10,
             "2-PitchEnvAmt": 0,
             "FiltType": 0, "FiltFreq": 700, "FiltQ": 3, "Vol": -8, "RandAuto": 0}},
     ],
     "automation": [{"param": "volume", "points": [
         {"bar": 1, "db": SILENT}, {"bar": 32, "db": SILENT}, {"bar": 33, "db": 2}, {"bar": 128, "db": 2},
         {"bar": 129, "db": SILENT}, {"bar": 144, "db": SILENT}, {"bar": 145, "db": 4}, {"bar": 176, "db": 4},
         {"bar": 177, "db": 2}, {"bar": 208, "db": 2}, {"bar": 209, "db": SILENT}, {"bar": 224, "db": SILENT},
         {"bar": 225, "db": 4}, {"bar": 248, "db": 4}, {"bar": 249, "db": SILENT}]}]},

    # Lead: a hypnotic sixteenth-note line from Purpose that re-rolls its
    # progression, motif and rhythm every 8 bars, on a gliding Depth saw
    {"track": 45, "name": "Lead",
     "plugins": [
         {"plugin": "Purpose", "params": {
             "key": 9, "scale": 1, "chords": 4, "length": 3, "progression_seed": 31,
             "rand_auto": 32, "rand_motif": 1, "rand_rotate": 1, "rand_rests": 1, "rand_rests_max": 25,
             "track1_mode": 2, "track1_line_shape": 2, "track1_anchor": 1, "track1_motif": 80,
             "track1_repeat": 30, "track1_lowest": 64, "track1_range": 2,
             "track1_division": 2, "track1_steps": 16, "track1_pulses": 11, "track1_duration": 2,
             "track1_velocity": 100, "track1_variation": 20, "track1_randomize": 1}},
         {"plugin": "Depth", "params": {
             "1-OscShape": 3, "1-OscNote": 1, "1-PitchEnvAmt": 0, "1-AmpAttack": 3, "1-AmpDecay": 320,
             "1-Gain": -4, "2-OscShape": 2, "2-OscNote": 1, "2-OscSemi": 12, "2-AmpDecay": 260,
             "2-Gain": -14, "2-PitchEnvAmt": 0, "2-OscFilt": 1,
             "FiltType": 0, "FiltFreq": 2400, "FiltQ": 3, "Glide": 25, "Vol": -8,
             "RandAuto": 16, "RandOsc1": 0, "RandOsc2": 0,
             "RandFiltFreq-Min": 1400, "RandFiltFreq-Max": 4500, "RandFiltQ-Min": 1, "RandFiltQ-Max": 5}},
         {"add": {"track": 22, "plugin": "St-Delay"}},
         {"add": {"track": 22, "plugin": "ChromaVerb"}},
     ],
     "automation": [{"param": "volume", "points": [
         {"bar": 1, "db": SILENT}, {"bar": 57, "db": SILENT}, {"bar": 65, "db": -14}, {"bar": 73, "db": -2},
         {"bar": 128, "db": -2}, {"bar": 133, "db": -6}, {"bar": 145, "db": 0}, {"bar": 177, "db": -2},
         {"bar": 185, "db": SILENT}, {"bar": 209, "db": SILENT}, {"bar": 217, "db": -6}, {"bar": 225, "db": 0},
         {"bar": 249, "db": -2}, {"bar": 261, "db": SILENT}]}]},

    # The kit's own effects are now on the pieces that want them, so the kick
    # stays dry
    {"track": 22, "plugins": [{"plugin": "ChromaVerb", "remove": True}, {"plugin": "Phaser", "remove": True},
                              {"plugin": "St-Delay", "remove": True}]},

    # Ambience. The ocean comes and goes in swells, rather than playing
    # throughout, and the song starts on the kick alone
    swells(39, "Ocean", OCEANS, [
        (9, 13, 15, 21, -8), (37, 41, 45, 51, -12), (81, 85, 91, 97, -12), (123, 129, 141, 147, -4),
        (159, 163, 169, 175, -12), (185, 189, 197, 203, -8), (205, 209, 221, 227, -4), (245, 253, END, END, -3)]),
    ambience(40, "Wind", "Nature Field Windy 02.wav", [(1, 49), (121, 145), (201, 225), (249, END)],
             [(1, SILENT), (9, -10), (17, -14), (49, -14), (121, -16), (129, -8), (145, -16),
              (201, -16), (209, -8), (225, -16), (249, -8)]),
    ambience(41, "Cave", "Cave and Wind.wav", [(129, 145), (209, 225), (257, END)],
             [(129, -16), (137, -10), (145, -20), (209, -16), (217, -10), (225, -20), (257, -14)]),
    ambience(42, "Rain", "Traffic In Rain From Bridge 01.wav", [(33, 97), (129, 177), (185, 225)],
             [(33, -24), (41, -14), (89, -14), (97, -24), (129, -8), (145, -16), (177, -24),
              (185, -24), (193, -14), (209, -8), (225, -20)]),
    ambience(43, "City", "City 1.wav", [(49, 65), (161, 177), (193, 209)],
             [(49, -24), (57, -16), (65, -26), (161, -20), (177, -26), (193, -24), (201, -18), (209, -26)]),
    ambience(44, "Beach", "Beach FX 01.wav", [(1, 17), (257, END)],
             [(1, SILENT), (5, -16), (13, -14), (17, -20), (257, -14)]),
]


# Villalobos: percussion whose effects keep changing. The new parts draw from
# their own generator, so the parts above keep their patterns
vrng = random.Random(3)

# How wet the drums are, per 2 bars: a slow drift with the odd sudden jump,
# as the drums' delay and reverb drift on "Primer Encuentro Latino-Americano"
WET = {}
_w = 0.2
for _b in range(1, END, 2):
    if _b in (BREAK, BREAK2):
        _w = 0.9
    elif _b in (GROOVE, DROP, DROP2, OUTRO):
        _w = 0.15
    elif vrng.random() < 0.08:
        _w = vrng.random()
    else:
        # Pulled back toward the middle, so it keeps moving rather than
        # sitting at either end
        _w = min(1.0, max(0.0, _w + vrng.uniform(-0.15, 0.15) + 0.12 * (0.4 - _w)))
    WET[_b] = WET[_b + 1] = _w


def wet_at(bar):
    return WET.get(int(bar), 0.2)


def lane(lanes, bar, throw=0.0):
    """The lane, dry to wet, for this bar's wetness; `throw` sends the odd hit
    to the wettest lane, like a dub delay throw."""
    if throw and vrng.random() < throw:
        return lanes[-1]
    return lanes[min(len(lanes) - 1, int(wet_at(bar) * len(lanes)))]


def swung(step, swing=0.035, loose=0.006):
    """A sixteenth's position in quarter notes, its offbeats late and every
    hit slightly loose."""
    return max(0.0, step / 4 + (swing if step % 2 else 0) + vrng.uniform(-loose, loose))


def to_regions(hits_by_track, name):
    """Hits as {track: [(absolute bar, quarter note in bar, pitch, velocity)]}
    into one region per 2 bars that has any."""
    out = {}
    for t, hits in hits_by_track.items():
        blocks = {}
        for bar, q, p, v in hits:
            b0 = bar - (bar - 1) % 2
            blocks.setdefault(b0, []).append(((bar - b0) * 4 + q, p, v))
        out[t] = [drum_region(b0, 2, sorted(h), name) for b0, h in sorted(blocks.items())]
    return out


def loop_part(spans, lanes, pitches, lengths, density, vel, throw=0.05, swing=0.035,
              level=lambda bar: 1.0):
    """A loop of an odd number of sixteenths, so it drifts against the bar,
    each step a pitch from `pitches`, mutating every 8 bars: a step flips, a
    pitch changes, or the loop changes length."""
    def new_step():
        return (vrng.random() < density, vrng.choice(pitches), vrng.randint(-18, 8))
    n = vrng.choice(lengths)
    loop = [new_step() for _ in range(n)]
    hits = {t: [] for t in lanes}
    for a, b in spans:
        for step in range((b - a) * 16):
            bar = a + step // 16
            if step % 128 == 0 and step:
                r = vrng.random()
                if r < 0.25:
                    n = vrng.choice(lengths)
                    loop = (loop * 4)[:n]
                i = vrng.randrange(len(loop))
                on, p, dv = loop[i]
                loop[i] = (not on, p, dv) if r < 0.7 else (on, vrng.choice(pitches), dv)
            on, p, dv = loop[step % len(loop)]
            if not on:
                continue
            accent = 12 if step % len(loop) == 0 else 0
            v = int((vel + dv + accent) * level(bar))
            t = lane(lanes, bar, throw)
            hits[t].append((bar, swung(step % 16, swing), p, v))
    return hits


VSPANS = [(9, BREAK), (BREAK, DROP), (DROP, BREAK2), (BREAK2, DROP2), (DROP2, OUTRO + 8)]


def vlevel(bar):
    """Quieter in the intro and outro, and under the Lead's Melody."""
    if bar < GROOVE or bar >= OUTRO:
        return 0.7
    if MELODY <= bar < BREAK:
        return 0.85
    return 1.0


def fx(*names):
    return [{"add": {"track": 22, "plugin": n}} for n in names]


# Congas that talk: the 808's conga and toms are much the same drum, so the
# loop moves between them for its effects, dry, phased, delayed, and reverbed,
# pitched in A minor
conga_lanes = [18, 15, 17, 16]
congas = to_regions(loop_part(VSPANS, conga_lanes, [57, 60, 62, 64, 67, 69], (5, 7, 10, 11), 0.5, 92,
                              level=vlevel), "Congas")
# Clicks: rims pitched up, in a shorter loop, dry, or through the Enveloper and
# a delay
rim_lanes = [8, 26]
rims = to_regions(loop_part([(5, BREAK), (BREAK, DROP), (DROP, BREAK2), (BREAK2, DROP2), (DROP2, END - 8)],
                            rim_lanes, [72, 74, 76, 79], (3, 5, 6), 0.55, 84, throw=0.04, swing=0.04,
                            level=vlevel), "Clicks")
# Low toms that bend down in short phrases every 2 bars or so
tom_lanes = [33, 34, 35]
toms = {t: [] for t in tom_lanes}
for a, b in [(BUILD, BREAK), (BREAK + 4, DROP), (DROP, BREAK2), (BREAK2 + 4, OUTRO)]:
    for bar in range(a, b, 2):
        if vrng.random() < 0.55:
            start = vrng.choice((5, 6, 9, 11, 13, 14))
            p = vrng.choice((50, 52, 55))
            t = lane(tom_lanes, bar)
            for k in range(vrng.randint(2, 5)):
                step = start + k * vrng.choice((1, 2, 3))
                if step >= 32:
                    break
                toms[t].append((bar + step // 16, swung(step % 16), p, int((96 - 8 * k) * vlevel(bar))))
                p -= vrng.choice((1, 2, 3, 5))
toms = to_regions(toms, "Toms")
# Odd sounds: a cowbell pitched down to a gong, and claves pitched up to ticks
odd = {20: [], 21: []}
for a, b in [(GROOVE, OUTRO)]:
    for bar in range(a, b):
        if vrng.random() < 0.18:
            odd[20].append((bar, swung(vrng.choice((3, 7, 10, 14))), vrng.choice((36, 38, 41)), vrng.randint(80, 105)))
        if vrng.random() < 0.3:
            s0 = vrng.choice((1, 5, 9, 11, 15))
            for k in range(vrng.randint(1, 3)):
                odd[21].append((bar, swung((s0 + 2 * k) % 16), vrng.choice((84, 86, 89)), vrng.randint(60, 95)))
odd = to_regions(odd, "Odd")

# The claps keep their pattern, but their 2-bar blocks move to the 808's clap,
# reverbed and delayed, when the drums are wet
for t in tracks:
    if t["track"] == 27:
        dry, wet = [], []
        for r in t["regions"]:
            for k in range(0, r["length_bars"], 2):
                bar = r["bar"] + k
                notes = [dict(n, start=round(n["start"] - k * 4, 4)) for n in r["notes"]
                         if k * 4 <= n["start"] < (k + 2) * 4]
                if not notes:
                    continue
                (wet if wet_at(bar) > 0.7 else dry).append(
                    {"bar": bar, "length_bars": min(2, r["length_bars"] - k), "notes": notes, "name": "Clap"})
        t["regions"] = dry
        tracks.append({"track": 9, "name": "Wet Clap", "volume": 92, "plugins": fx("ChromaVerb", "St-Delay"),
                       "regions": wet})

tracks += [
    {"track": 18, "name": "Conga Dry", "volume": 78, "regions": congas[18], "automation": [pan_sweep(12, 25)]},
    {"track": 15, "name": "Conga Phased", "volume": 66, "plugins": fx("Phaser"), "regions": congas[15],
     "automation": [pan_sweep(6, 40)]},
    {"track": 17, "name": "Conga Delay", "volume": 64, "plugins": fx("St-Delay"), "regions": congas[17],
     "automation": [pan_sweep(10, 45)]},
    {"track": 16, "name": "Conga Verb", "volume": 62, "plugins": fx("ChromaVerb", "St-Delay"),
     "regions": congas[16]},
    {"track": 8, "name": "Clicks Dry", "volume": 52, "regions": rims[8], "automation": [pan_sweep(4, 30)]},
    {"track": 26, "name": "Clicks Enveloped", "volume": 70, "plugins": fx("St-Delay"), "regions": rims[26],
     "automation": [pan_sweep(7, 50)]},
    {"track": 33, "name": "Toms Dry", "volume": 74, "regions": toms[33]},
    {"track": 34, "name": "Toms Delay", "volume": 72, "plugins": fx("St-Delay"), "regions": toms[34],
     "automation": [pan_sweep(8, 40)]},
    {"track": 35, "name": "Toms Verb", "volume": 62, "plugins": fx("ChromaVerb"), "regions": toms[35]},
    {"track": 20, "name": "Gong", "volume": 54, "plugins": fx("ChromaVerb"), "regions": odd[20]},
    {"track": 21, "name": "Ticks", "volume": 80, "plugins": fx("St-Delay"), "regions": odd[21],
     "automation": [pan_sweep(6, 55)]},

    # Blips: Mania's loose polyrhythms on a Depth whose pitch, bend, decay,
    # bursts, and filter re-roll every 2 bars, through a delay and reverb
    {"track": 1, "name": "Blips", "volume": 90,
     "plugins": [
         {"plugin": "Mania", "params": {
             "rand_auto": 8, "rand_steps": 0, "rand_pulses": 1, "rand_pulses_min": 1, "rand_pulses_max": 4,
             "rand_rotate": 1, "rand_loose": 1, "rand_loose_min": 5, "rand_loose_max": 30,
             "rand_velocity": 1, "rand_velocity_min": 50, "rand_velocity_max": 110, "swing": 20,
             "track1_note": 60, "track1_steps": 13, "track1_pulses": 3, "track1_division": 2,
             "track2_enabled": 1, "track2_note": 67, "track2_steps": 9, "track2_pulses": 2, "track2_division": 2,
             "track2_rotate": 4}},
         {"plugin": "Depth", "params": {
             "1-OscShape": 0, "1-OscFreq": 700, "1-PitchEnvAmt": 200, "1-AmpDecay": 120, "1-Gain": -6,
             "2-Gain": -30,
             "1-RandOscFreq-Min": 250, "1-RandOscFreq-Max": 1800,
             "1-RandOscDecay-Min": 25, "1-RandOscDecay-Max": 260,
             "1-RandOscPchEnvAmt-Min": 60, "1-RandOscPchEnvAmt-Max": 400,
             "1-RandOscPchEnvDur-Min": 10, "1-RandOscPchEnvDur-Max": 150,
             "1-RandBurst": 1, "1-RandBurst-Min": 1, "1-RandBurst-Max": 4,
             "1-RandBurstGap": 1,
             "FiltType": 2, "FiltFreq": 1500, "FiltQ": 6,
             "RandFiltFreq-Min": 700, "RandFiltFreq-Max": 5000, "RandFiltQ-Min": 2, "RandFiltQ-Max": 10,
             "RandAuto": 8, "Vol": -2}},
         *fx("St-Delay", "ChromaVerb"),
     ],
     "regions": [{"bar": 1, "length_bars": END - 1, "notes": []}],
     "automation": [
         {"param": "volume", "points": [
             {"bar": 1, "db": SILENT}, {"bar": 33, "db": SILENT}, {"bar": 41, "db": -14}, {"bar": 65, "db": -20},
             {"bar": 128, "db": -20}, {"bar": 129, "db": -10}, {"bar": 145, "db": -16}, {"bar": 177, "db": -14},
             {"bar": 185, "db": -8}, {"bar": 209, "db": -8}, {"bar": 225, "db": -16}, {"bar": 249, "db": -16},
             {"bar": 257, "db": SILENT}]},
         pan_sweep(16, 45)]},
]

# The kit's effects are copied from its bus above, so they're removed from it
# last
tracks.append(tracks.pop(next(i for i, t in enumerate(tracks) if t["track"] == 22)))

# Logic only exports tracks with regions, and the generators play whatever
# the regions, so each gets one empty region the length of the song
for t in tracks:
    if t["track"] in (2, 45, 46, 47):
        t["regions"] = [{"bar": 1, "length_bars": END - 1, "notes": []}]

doc = {
    "tempo": BPM,
    "end": {"bar": END},
    "markers": [{"bar": b, "name": n} for b, n in (
        (INTRO, "Intro"), (GROOVE, "Groove"), (BUILD, "Build"), (MELODY, "Melody"),
        (BREAK, "Breakdown"), (DROP, "Drop"), (BRIDGE, "Bridge"), (BREAK2, "Breakdown 2"),
        (DROP2, "Drop 2"), (OUTRO, "Outro"))],
    "tracks": tracks,
}


def main():
    template = asset(TEMPLATE)
    # `name[0] != "."` skips files like `.DS_Store` that macOS writes itself.
    unused = sorted(p.name for p in ASSETS.iterdir() if p.name[0] != "." and p.name not in used)
    if unused:
        sys.exit("Unused assets: " + ", ".join(unused))
    out = HERE / f"{NAME} {VERSION}.logicx"
    if out.exists():
        sys.exit(f"{out.name} exists, bump VERSION")
    # `-` reads the edits from stdin, resolving audio paths against `cwd`, so
    # `Assets/` files are named relative to it, and `Cache/` ones in full.
    run = subprocess.run(
        [sys.executable, "-m", "progic", "apply", template, "-", "-o", str(out)],
        input=json.dumps(doc),
        text=True,
        cwd=ASSETS,
    )
    # `progic` prints its own errors, so only its exit status is passed on.
    if run.returncode:
        sys.exit(run.returncode)
    print(out)


main()
