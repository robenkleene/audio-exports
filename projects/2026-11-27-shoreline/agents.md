# Shoreline

A trance track made with Progic from the Abstract Song Template: ocean, wind, rain, and city ambience, a kick at velocity 127, shimmering drums whose patterns keep shifting, and, from bar 65, a hypnotic melody from the Purpose plugin that re-rolls itself every 8 bars. 132 BPM, A minor, 192 bars (about 5:50). The user is happy with it, so edits should change what they ask for and leave the rest as it is.

## Read First

- The `logic-songs` skill: how songs are made, revised, and balanced.
- The `logic-pro` skill: exporting from Logic and measuring levels.
- The `remote-mac` skill: working on a Mac over SSH.
- Progic's skill, `progic skill`: the edit format.
- The `audio-samples` skill: where to find more sounds, on the user's Macs and online, and how to credit them.
- `~/Text/Projects/audio-projects/projects/2026-11-04-abstract-plugins/agents.md`: the Macs, syncing, the template's tracks, and how the Abstract plugins' parameters work.

## Files

The song's source, which is all that needs keeping in version control:

- `song.py`: builds the latest version, `uv run song.py`, as `Shoreline <VERSION>.logicx`. It refuses to overwrite a build, so bump `VERSION` for each new attempt.
- `Assets/`: exactly what `song.py` reads that can't be found elsewhere, now just `Template.logicx` (a copy of the Abstract Song Template). The build stops if a file is missing or unused, so add and remove files along with the change to `song.py` that uses or drops them.
- `agents.md` and `prompts.md`.

Everything else is made again from the source, so it needn't be kept:

- `Cache/`: the ambience. `song.py` names each sound in `LIBRARY` by the Mac and library path it's in (the Adobe Audition sound effects on the Mac Mini, and the Final Cut Pro sound effects, only on the MacBook Pro), fetches any that are missing over SSH, converted to 24-bit WAV at 44.1 kHz, into `Cache/Library`, then makes them into level-matched, seamless loops, and the ocean loop rotated by quarters, in `Cache/Loops`. Delete it to fetch and make them again, e.g., after changing how the loops are made.
- `Shoreline.logicx` and `Shoreline (rough mix).wav`: the first version, which the user approved: 132 BPM, A minor, 192 bars.
- `Shoreline 2.logicx` and `Shoreline 2 (rough mix).wav`: a revision that starts on the kick alone, brings the ocean in and out in swells (each its own region, cycling through the loop rotated by quarters), and adds a Bridge (177), Breakdown 2 (209), and Drop 2 (225) before the Outro (249), for 264 bars (8:00). Its drum patterns differ from the first version's, since the order of the random calls changed.
- `Shoreline 3.logicx`: version 2 with percussion after Ricardo Villalobos ("Primer Encuentro Latino-Americano", "Erso") added, before balancing. `Shoreline 4.logicx` and `Shoreline 4 (rough mix).wav`: the same, balanced, which `song.py` builds. The kits' pieces play pitched (each transposes its sample by the note), so the TR-808's congas, toms, rims, cowbell, and claves, and the Modular Drop's toms, play loops of odd lengths in A minor, swung and loose. Each part moves, per 2 bars, between copies of the drum with different effects (dry, Phaser, St-Delay, ChromaVerb, Enveloper), following a wetness that drifts with the odd jump, which is how the drums' treatment keeps changing without plugin automation. Track 1 is now Blips, Mania and Depth randomizing every 2 bars. The new parts use their own random generator, so version 2's parts keep their patterns.
- `Source/`: the scripts that built versions 1 to 4 before `song.py`, `song.py` to `song4.py`, which read their audio from `Shoreline.logicx` and `Source/Audio`.

This folder, on the Linux server, is where the song is worked on. The Macs only run Logic. The user also has a copy in `~/Documents/Projects/Audio/Songs/Agents/2026-11-27 Shoreline/` on the MacBook Pro, which SSH can't read or write without Full Disk Access.

## The Arrangement

| Bars | Section | What plays |
|---|---|---|
| 1–16 | Intro | Ocean, wind, and beach; shaker from 9; Shimmer Perc fades in from 5 |
| 17–48 | Groove | Kick, offbeat hats, Shimmer Hats from 25, Chords; clap, bass, and rain from 33 |
| 49–64 | Build | City, open hat; snare roll 61–64; Lead fades in from 57 |
| 65–128 | Melody | Lead, ride |
| 129–144 | Breakdown | No kick or bass; Chords up, cave, wind, and rain |
| 145–176 | Drop | Everything |
| 177–192 | Outro | Kick until 185, then ocean, wind, cave, and beach |

## The Tracks

The template's track numbers, which `song.py` and Progic's edits use. Tracks 3–21 (the TR-808 kit), and the Modular Drop pieces not listed, aren't used.

| # | Name | What it is |
|---|---|---|
| 1 | Spare Depth | Depth played by Mania, fader at 0, since it plays whatever the regions |
| 2 | Chords | E-Piano played by Purpose (4 chords, 2 bars each, A minor, progression seed 31), into ChromaVerb |
| 22 | Modular Drop | The kit's bus, its effects removed so the kick stays dry |
| 23 | Kick | Every beat at velocity 127 |
| 24 | Roll | Snare rolls into bars 65 and 145 |
| 27 | Clap | Beats 2 and 4 |
| 28 | Hats | Offbeat closed hats into a Phaser, panned slowly |
| 29 | Shimmer Hats | 16ths whose density and accents drift every 2 bars, into St-Delay and Phaser, panned |
| 30 | Open Hat | Sparse random hits |
| 31 | Crash | Bars 17, 49, 65, 97, 145, and 161 |
| 32 | Ride | Offbeats in the Melody and the Drop |
| 36 | Shaker | Drifting 16ths into ChromaVerb, panned widely |
| 37–38 | Perc FX 1–2 | Sparse random hits into St-Delay and ChromaVerb |
| 39–44 | Ocean, Wind, Cave, Rain, City, Beach | The ambience loops, levels automated per section |
| 45 | Lead | A Purpose line of 16ths (11 pulses in 16, `rand_auto` 32 re-rolling the progression, motif, rotation, and rests) on a gliding Depth saw, into St-Delay and ChromaVerb |
| 46 | Shimmer Perc | Three Mania rhythms (7 in 16, 5 in 12, 3 in 10) on a metallic Depth, both randomizing every 16 beats, into St-Delay |
| 47 | Bass | Purpose's chord roots on the offbeats, on a Depth saw |

Each Purpose instance has its own harmony. Chords and Bass share their settings and don't randomize, so they play the same progression throughout, but the Lead re-rolls its progression every 8 bars, so after bar 65 it isn't necessarily over the same chords as them. That's part of how the song sounds now; to tie them together, turn off the Lead's `rand_progression`, or give Chords and Bass the same `rand_auto` and randomizing.

Purpose and Mania play from bar 1 whatever the regions, so tracks 2 and 45–47 come in and out with volume automation, and each has an empty region the length of the song so it's exported.

## Making an Edit

Change `song.py`, bump its `VERSION`, and run `uv run song.py`, so each version is a new `Shoreline <n>.logicx` beside the earlier ones for the user to compare. It builds from the template, so it loses anything changed in a project in Logic, and its random drum patterns stay the same only while the order of the random calls does.

## Exporting and Checking

On the Mac Mini, after `~/Developer/Settings/Platforms/Mac/Server/abstract/sync.sh mac-mini`:

1. Copy the version to `/tmp/agents-abstract/` there.
2. Export every track with `EXPORT_AUTOMATION=1 EXPORT_TAIL=1`, with `~/Developer/Projects/Audio/JUCE/abstract_modules/scripts/logic/export_tracks.sh` in a `tmux` session. A whole export takes several minutes.
3. Copy the files back and measure them:

       uv run --with numpy --with soundfile ~/.claude/skills/logic-pro/scripts/analyze-tracks.py <folder> 132 1,17,49,65,129,145,177,193 \
         --skip "Kick,Clap,Roll,Hats,Shimmer Hats,Shaker,Open Hat,Ride,Perc FX 1,Perc FX 2,Crash"

   The kit's pieces are skipped in the mix since the `Modular Drop` file already sums them.
4. Quit Logic, and clean up `/tmp/agents-abstract`.

The approved version measured, in dBFS RMS per section (Groove / Melody / Breakdown / Drop): Kick −20 / −20 / silent / −20, Lead silent / −25 / −25 / −23, Bass −40 / −37 / silent / −34, Chords −37 / −42 / −32 / −39, Shimmer Perc −44 / −41 / −41 / −39, and the mix −19 / −18 / −22 / −18, with peaks at most −1.4. Keep every part's peaks under the kick's, or Logic's overload protection turns the whole export down.

## Handing Over

Write a rough mix of the new version beside it, `Shoreline 2 (rough mix).wav`, and tell the user what changed, what was measured, and what still needs listening.
