# VellotoneLSP.dll

The compressor, the multiband compressor and the limiter of [LSP Plugins](https://lsp-plug.in) 1.2.38 in one VST 2 file that Equalizer APO can use.
LSP's own VST 2 file asks the host which of its plug-ins to start, a question Equalizer APO does not answer; `vst2.cpp` takes the answer from the settings.
It has no windows, starts no threads and uses no shared memory, because it runs inside Windows Audio.

`build.sh` downloads LSP's source, checks the version, builds it on Linux and writes `app/sound/VellotoneLSP.dll`. The licence is LGPL-3.0-or-later.

## Settings

`ChunkData` is this text in base64: the plug-in's id, then its settings by their LSP names, in LSP's units (`dB` turns decibels into a factor).
The line above each plug-in in `mode.txt` shows the same text.

```
limiter_stereo;boost=0;alr=0;th=-1dB;at=3;rt=20;lk=3
```

To make a line: `python3 -c "import base64,sys; print(base64.b64encode(sys.argv[1].encode()).decode())" "limiter_stereo;..."`

## How the settings were found

They replace TDR Nova and were fitted to it: 72 s of music, speech and noise bursts, each step played through the real Equalizer APO 1.4.2 with the old and
the new plug-in, levels compared in four bands every 50 ms.

| Step | LSP plug-in | Typical difference (RMS) |
|---|---|---|
| Treble that softens when loud (Music Warm) | `mb_compressor_stereo` | 0.2 dB |
| The same for Movie, two bands | `mb_compressor_stereo` | 0.2 dB |
| Slow loudness leveling (Music Balanced, Detailed, Off) | `compressor_stereo` | 0.6 dB |
| Peaks: a fast compressor, then a limiter at -1 dBFS | `compressor_stereo`, `limiter_stereo` | 0.5 dB |

The limiter alone would distort loud bass (17 % at 50 Hz, 3 dB over); with the compressor in front it is about 1 %, as before. Noise bursts come out 1.2 to 1.5 dB
louder than before in some modes. Old peaks reached +2.1 dBFS, new ones stop at -1.
Since `lab/dynamics`, `MemLeveler.dll` does the leveling in all Music and Movie modes; the peak stages are the ones above.
`music-warm-dolby` and `movie-dolby`, two earlier attempts that the app does not offer, are matched only roughly.
