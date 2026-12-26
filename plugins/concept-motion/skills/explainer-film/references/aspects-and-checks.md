# Formats and checks

## 16:9 and 9:16

| | 16:9 | 9:16 |
|---|---|---|
| Picture | 1920x1080 | 1080x1920 |
| Safe area | x 96 to 1824, y 72 to 988 | x 72 to 1008, y 140 to 1700 |

The edges of a vertical video lie under the buttons and titles of the app that plays it.

A vertical film is composed again, not cropped. `stage.isPortrait` tells which one is being drawn, `stage.safe` has the edges.

- Turn or restack the machine: what stood left and right stands above and below.
- Move the camera back or turn it until the working part fills the width.
- Heading at the top, machine in the middle, caption at the bottom. Names go above and below the machine, not beside it.
- A split screen is top and bottom instead of left and right.
- Keep times and sounds the same, so both versions are one film.

A film that is drawn for one format says so: `new ExplainerStage({ aspects: ["16:9"] })`. Then the tools refuse the other one, and `readcheck` checks only this one.

## Look at it

```bash
node core/render/stills.mjs film --sheet out/sheet.jpg
node core/render/stills.mjs film --at 3.2,7.5 --scale 1 --out out/full
node core/render/stills.mjs film --aspect 9:16 --cols 6 --sheet out/sheet-9x16.jpg
```

Open the pictures and look, after every change that can be seen. Take one still in the middle of each shot, one just before and one just after each cut, two during every move of the camera or of a cover (shadows that break off and parts that pass through each other show only there), and one at full size to judge small text. Exit code 1 means the page reported a problem; the output names it.

Switches in the address of the page: `safe=1` draws the safe area; `nocap=1` leaves out the captions drawn by the three caption functions, so you see whether the picture explains the step without them. The scripts pass them on: `"film?nocap=1"`.

What to look for: Is the part that causes the effect visible? Does something hide it? Do parts touch where they should, and stay out of each other? Does every name point at its part? Is any text in front of the thing it explains? Is the light telling the shape?

## Check the text

```bash
node core/render/readcheck.mjs film
```

It opens the film in every format it is drawn for and reports text that leaves the frame, text that covers other text, an empty or frozen picture, script and shader errors, missing files, and requests to the internet. `smallestText` is the smallest text it saw. It sees only text drawn with `stage.drawText` and its relatives, and it cannot see text in front of a machine or a wrong name on a part. That is what the stills are for.

## Check the finished file

```bash
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration -of csv=p=0 out/film.mp4
ffmpeg -v error -y -ss 7.5 -i out/film.mp4 -frames:v 1 out/check.jpg
ffmpeg -v error -y -i out/film.mp4 -filter_complex showwavespic=s=1600x240 -frames:v 1 out/wave.png
```

Open the frame and the waveform. The sounds must stand where the picture has its events.

## When it does not start

| Message | Do |
|---|---|
| The film did not start | read the lines below it: a script error, a missing file or a blocked request |
| The bundled font did not load | `assets/fonts/PretendardVariable.woff2` is missing from the film folder |
| A film uses only files from its own folder | something is loaded from the internet; put the file into the film folder |
| No browser was found | install Chrome, Chromium, Brave or Edge, set `CHROME_PATH`, or run `npx playwright-core install chromium` in the film folder |
| This step needs Python | `python3 -m pip install numpy scipy pillow`; another Python: set `EXPLAINER_PYTHON` |

The pages are served to the browser by a small file server on 127.0.0.1 that closes with the command. It gives out files of the film folder only.
