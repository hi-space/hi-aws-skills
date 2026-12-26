# Learned in simulation, working in reality

54.5 s, 1920x1080, 60 fps, stereo at −16 LUFS. One robot arm, one task, two worlds drawn from the same camera in the same pose.

Asked for with one line: "로봇이 가상에서 배워 현실에서 일하는 과정을 애니메이션으로 이쁘게 설명해줘".

| Seconds | On screen | Technical name shown |
|---|---|---|
| 0–5.5 | both worlds in one frame, one part crossing the seam | |
| 5.5–10.7 | the virtual copy: same joints, same gravity | Physics Simulation |
| 10.7–20.6 | failing, then the first success and its reward | Reinforcement Learning |
| 20.6–28.6 | 441 copies practise at once, and the success rate climbs | Parallel Simulation |
| 28.6–35 | light, size and shape change; the rate drops and climbs again | Domain Randomization |
| 35–42.2 | the trained policy gathers, drops into the robot, and the real world opens | Sim-to-Real |
| 42.2–49 | camera in, joint movements out: real work | Policy Inference |
| 49–54.5 | both worlds again | |

The success rate is counted from the robots in the picture. The curve they follow is scripted, so it illustrates learning and is not a measurement.

```bash
node sims/build.mjs film
python3 -m sfx sims/film/cues.py
node sims/capture.mjs film --crf 17 --out out/sims/film-silent.mp4
ffmpeg -y -i out/sims/film-silent.mp4 -i out/sims/film.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -movflags +faststart -shortest out/sims/film.mp4
```

`film` is the folder name `new-film.mjs` gives the copy.
