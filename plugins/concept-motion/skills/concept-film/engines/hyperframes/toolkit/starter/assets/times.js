// The moments the picture and the sound share, in seconds. world.js and cues.py both read this file:
// move a moment here and both follow. Keep the object plain JSON.
// presses: when each box is stamped and by which press, in the order the boxes stand on the belt.
export default {
  "duration": 10,
  "presses": [
    [0.45, 0], [1.3, 0], [2.15, 0],
    [3.2, 0], [3.8, 0], [4.4, 0], [5.0, 0], [5.6, 0], [6.2, 0], [6.8, 0], [7.4, 0],
    [7.3, 1], [8.0, 0], [7.9, 1], [8.6, 0], [8.5, 1], [9.2, 0], [9.1, 1]
  ],
  "jam": [3.6, 6.7],
  "secondPress": 5.8
}
