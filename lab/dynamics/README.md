# Dynamics matched to Dolby

How Music (Warm, Balanced, Detailed, Off) and Movie react to loud and quiet sound, fitted to the recordings of Dolby Access made in October 2026
(measured from outside, on noise and sweeps). Result: the modes `music-*-dolby2`, `music-warm-dolby4` and `movie-dolby3`, with `v=2` of `MemLeveler.dll`.

## What Dolby does in the recordings

- The gain hardly moves while the level stays the same (0.03 to 0.16 dB).
- A jump of 20 dB or more is followed within 20 to 60 ms, both up and down.
- Quiet sound returns to about its old gain, 1 to 2 dB lower, after a loud passage of 3 to 10 s. After 30 s of loud sound it stays 6 to 8 dB lower.
- Tone adapts slowly: bright sound is made darker for up to a minute. Sweeps (single tones) do not do that.

## Difference from the recordings

Real plug-ins, 50 s of noise with changing tone and level, RMS in dB. The settings were fitted to these recordings, so this says how well they are
reproduced, not how close real music is: there is no recording of Dolby playing music or speech in these modes.

| Mode | whole signal, 2.1.0 | new | 4 to 12 kHz, 2.1.0 | new |
|---|---|---|---|---|
| Music Warm | 2.35 | 0.44 | 3.85 | 0.80 |
| Music Balanced | 5.06 | 0.41 | 4.77 | 0.80 |
| Music Detailed | 3.96 | 0.43 | 3.66 | 0.45 |
| Music Off | 3.52 | 0.41 | 3.57 | 0.37 |
| Movie Balanced | 4.02 | 0.51 | 6.58 | 1.19 |

Two more recordings exist for Warm and Movie only. Level jumps, 3 minutes: Warm 1.21 to 0.96, Movie 1.65 to 0.82. Changing tone, 2 minutes: the treble is
further off than before, Warm 0.83 to 1.40, Movie 0.99 to 1.38. The recordings disagree with each other by about 1.5 dB there; the new modes sit in between.

Known differences: after a loud passage of 3 s the quiet sound is 1 to 3 dB lower than before it, much like Dolby (see above), on purpose. After a
jump up the new modes take about 0.1 s to settle; a loud kick drum over a quiet chord still moves the chord by 1 to 2.5 dB, because the peak stage
works harder now that the modes are as loud as Dolby.

## Run it

Needs Linux with `python3` (numpy, scipy, numba, cma), `wine64` and `gcc-mingw-w64-x86-64`, and the recordings: `dolby-probe/runs` in the maintainer's
project folder, not on GitHub. Never change them; Dolby Access is no longer active there.

```bash
export DYN_WORK=/tmp/dyn DYN_RUNS=/path/to/runs WINEPREFIX=/tmp/dyn/wine; mkdir -p $DYN_WORK
x86_64-w64-mingw32-gcc -O2 -o $DYN_WORK/host.exe host.c; cp ../../app/sound/*.dll $DYN_WORK
python3 run_fit.py W - W.pkl 600 1 0.2      # fit (W, M or O); fitted.json holds the numbers in use
python3 final.py fitted.json                 # corrects the EQ with the real plug-ins, compares with 2.1.0, writes final.pkl
python3 write.py final.pkl                   # writes modes/
python3 compare_recordings.py final.pkl      # the other two recordings
```
`../soundmode/native/build_leveler.sh` builds `MemLeveler.dll`; settings without `v=2` sound exactly as before.
