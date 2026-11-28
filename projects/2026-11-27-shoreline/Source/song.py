"""Writes the edit file for "Shoreline", a trance track built from the
Abstract Song Template: ambience, a 127 kick, shimmering generated drums, and
a Purpose melody from bar 65. To rebuild the project:

    python3 song.py > song.json
    progic apply "$HOME/Developer/Settings/Apps/Logic Pro/Abstract Song Template.logicx" \
      song.json -o "../Shoreline 2.logicx"

The ambience is the project's own loops, so rebuilding it needs this folder's
`Shoreline.logicx`.
"""

import json
import random
import sys

BPM = 132
END = 193
# The ambience loops, level-matched and crossfaded to repeat seamlessly
SOUNDS = "../Shoreline.logicx/Media/Audio Files/"

# Sections, by bar
INTRO, GROOVE, BUILD, MELODY, BREAK, DROP, OUTRO = 1, 17, 49, 65, 129, 145, 177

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
            "audio_regions": [{"bar": a, "file": SOUNDS + file, "until": {"bar": b}} for a, b in spans],
            "automation": [{"param": "volume", "points": [{"bar": b, "db": d} for b, d in points]}]}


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
    {"track": 1, "name": "Spare Depth", "volume": 0},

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
         {"bar": 177, "db": -8}, {"bar": 189, "db": SILENT}]}]},

    # Drums: Modular Drop pieces, pitches as the kit's pads
    {"track": 23, "name": "Kick", "volume": 90, "clear_regions": True,
     "regions": kick([(GROOVE, BUILD), (BUILD, BUILD + 15), (MELODY, BREAK), (DROP, OUTRO), (OUTRO, OUTRO + 8)])},
    {"track": 27, "name": "Clap", "volume": 66,
     "regions": clap([(33, BUILD), (BUILD, MELODY - 1), (MELODY, BREAK), (DROP, OUTRO)])},
    {"track": 24, "name": "Roll", "volume": 70, "regions": roll(BUILD + 12, 4, 38) + roll(DROP - 4, 4, 38)},
    {"track": 28, "name": "Hats", "volume": 110,
     "plugins": [{"add": {"track": 22, "plugin": "Phaser"}}],
     "regions": shimmer([(GROOVE, BREAK), (DROP, OUTRO + 8)], 42, 78, 0.0, offbeat=True),
     "automation": [pan_sweep(8, 14)]},
    {"track": 29, "name": "Shimmer Hats", "volume": 100,
     "plugins": [{"add": {"track": 22, "plugin": "St-Delay"}}, {"add": {"track": 22, "plugin": "Phaser"}}],
     "regions": shimmer([(25, BREAK), (BREAK + 8, OUTRO)], 44, 72, 0.55),
     "automation": [pan_sweep(4, 30)]},
    {"track": 36, "name": "Shaker", "volume": 100,
     "plugins": [{"add": {"track": 22, "plugin": "ChromaVerb"}}],
     "regions": shimmer([(9, OUTRO + 12)], 70, 66, 0.7),
     "automation": [pan_sweep(16, 40)]},
    {"track": 30, "name": "Open Hat", "volume": 95,
     "regions": sparse([(BUILD, BREAK), (DROP, OUTRO)], 46, 0.04, 80)},
    {"track": 32, "name": "Ride", "volume": 90,
     "regions": shimmer([(MELODY, BREAK), (DROP, OUTRO)], 51, 70, 0.0, offbeat=True)},
    {"track": 37, "name": "Perc FX 1", "volume": 85,
     "plugins": [{"add": {"track": 22, "plugin": "St-Delay"}}],
     "regions": sparse([(GROOVE, OUTRO)], 37, 0.03, 85), "automation": [pan_sweep(8, 50)]},
    {"track": 38, "name": "Perc FX 2", "volume": 85,
     "plugins": [{"add": {"track": 22, "plugin": "ChromaVerb"}}],
     "regions": sparse([(BUILD, OUTRO)], 39, 0.02, 80), "automation": [pan_sweep(12, 50)]},
    {"track": 31, "name": "Crash", "volume": 62,
     "regions": [drum_region(b, 1, [(0, 49, 110)]) for b in (GROOVE, BUILD, MELODY, 97, DROP, 161)]},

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
             {"bar": 145, "db": -8}, {"bar": 177, "db": -10}, {"bar": 193, "db": SILENT}]},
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
         {"bar": 177, "db": SILENT}]}]},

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
         {"bar": 189, "db": SILENT}]}]},

    # The kit's own effects are now on the pieces that want them, so the kick
    # stays dry
    {"track": 22, "plugins": [{"plugin": "ChromaVerb", "remove": True}, {"plugin": "Phaser", "remove": True},
                              {"plugin": "St-Delay", "remove": True}]},

    # Ambience
    ambience(39, "Ocean", "Ocean Shore 01.wav", [(1, END)],
             [(1, -2), (17, -10), (49, -12), (129, -4), (145, -12), (177, -4), (193, -2)]),
    ambience(40, "Wind", "Nature Field Windy 02.wav", [(1, 49), (121, 145), (177, END)],
             [(1, -8), (17, -14), (49, -14), (121, -16), (129, -8), (145, -16), (177, -8)]),
    ambience(41, "Cave", "Cave and Wind.wav", [(129, 145), (185, END)],
             [(129, -16), (137, -10), (145, -20), (185, -14)]),
    ambience(42, "Rain", "Traffic In Rain From Bridge 01.wav", [(33, 97), (129, 177)],
             [(33, -24), (41, -14), (89, -14), (97, -24), (129, -8), (145, -16), (177, -24)]),
    ambience(43, "City", "City 1.wav", [(49, 65), (161, 177)],
             [(49, -24), (57, -16), (65, -26), (161, -20), (177, -26)]),
    ambience(44, "Beach", "Beach FX 01.wav", [(1, 17), (185, END)],
             [(1, -14), (17, -20), (185, -14)]),
]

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
        (BREAK, "Breakdown"), (DROP, "Drop"), (OUTRO, "Outro"))],
    "tracks": tracks,
}
json.dump(doc, sys.stdout, indent=1)
