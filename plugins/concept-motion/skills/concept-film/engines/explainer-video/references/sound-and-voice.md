# Sound and voice

All sound is computed on this computer from the film's own events. There are no sample files.

## Events

```js
events: [{ t: 2.65, sfx: "click", gain: 0.6, pan: -0.3 }]
```

`t` in seconds, `gain` 0.3 to 0.9 (0.72 when left out), `pan` from -1 (left) to 1 (right). Take `t` from the motion instead of typing it twice: the starter computes when a gear has made a full turn and puts the click there.

| Sound | For | Gain |
|---|---|---|
| `click`, `ui_click`, `data_tick` | contact, a tooth, a count; quiet | 0.4 to 0.9 |
| `pop`, `chime` | a part or a name appears; something works | 0.4 to 0.75 |
| `stamp`, `impact`, `stomp`, `sub_drop` | a heavy part lands, a failure | 0.4 to 0.85 |
| `whoosh`, `paper_flip`, `paper` | the camera or a cover moves | 0.4 to 0.8 |
| `riser` | something builds up before a change | 0.3 to 0.75 |
| `radar_ping` | a sensor, a scan | 0.35 to 0.7 |
| `marker`, `highlighter` | a line is drawn | 0.4 to 0.9 |
| `keystroke`, `typewriter` | typing; quiet | 0.45 to 0.9 |
| `shutter`, `glitch` | the condition changes; a signal breaks | 0.3 to 0.6 |

At the same gain the clicks, ticks and keys are 7 to 10 dB quieter than `pop` and `chime`, and `impact`, `stomp` and `sub_drop` are 6 dB louder. A click disappears under the music bed.

One sound for one visible event. The step that matters most gets the clearest sound (`pop`, `stamp`, `chime`, not `click`), and there is nothing just before it. Repeated contacts alternate between two quiet sounds. A name that is not in the table stops the build.

Listen to one: `python3 core/audio/synth_audio.py --sfx chime --out out/chime.wav`.

## Music bed

| `bgm` | |
|---|---|
| `minimal_pad` | calm, few notes |
| `editorial_pulse` | steady, forward |
| `bento_warm` | friendly |
| `docu_drone` | low and serious |
| `cyber_grid` | electronic |
| `finance_drive` | driving |
| `none` | effects only |

`bgmGain: 0.15` in the stage's options, or `--bgm-gain 0.15` for one build, puts the bed further back; 0.28 is the usual level. Quiet effects need it, or a film with long pauses between them.

The finished mix is as long as the film and measures about -14 LUFS with peaks under -1.5 dBTP; compressed in the mp4 they can come out a few tenths higher. The bed goes down by 9 dB while a voice speaks, and every voice is brought to one level first, so a quiet recording is as clear as a loud one.

## Voice

A film has no voice. The captions explain. When the user wants one, there are three ways:

| Option of `build-film.mjs` | Voice | Leaves the computer |
|---|---|---|
| `--voice-file talk.wav` | a recording | nothing |
| `--local-voice` | the macOS voice reads the page's `narration` | nothing |
| `--online-voice` | a neural voice reads it. Needs `python3 -m pip install edge-tts` | **the narration text goes to Microsoft's speech service** |

Before `--online-voice`, tell the user that the text is sent to Microsoft and use it only after they have agreed. Do not choose it because it sounds better.

- `narration: "one text"` starts at 0.25 s (`--voice-offset`). `narration: [{ at: 4.5, text: "..." }]` starts each line at its own time, which keeps voice and picture together.
- A line that does not fit before the next one or before the end stops the build, with how much it is too long. Shorten the text or move the line.
- `--voice-name` picks another voice. `say -v '?'` lists the ones on a Mac. The defaults exist for Korean, English, Japanese and Chinese.
- With a voice the build also writes the captions as an `.srt` beside the mp4.
- The result names the engine it used: `recording`, `macos-say` or `edge-tts`. Repeat that to the user. A voice that fails stops the build; it is never replaced by another one or by silence.
