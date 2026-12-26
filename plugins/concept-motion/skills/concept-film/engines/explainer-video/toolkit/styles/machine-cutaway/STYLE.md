# Machine cutaway

A bulldozer lifts its blade. The film isolates one hydraulic cylinder, turns half of its barrel transparent, takes it apart, and shows oil pushing the piston each way. Technique: **from the whole machine to one part, then through its wall**.

| Seconds | Step | Picture |
|---|---|---|
| 0 to 3.9 | What does the work | orbit from the blade to the cylinders behind it, names pinned to the parts |
| 3.9 to 6.6 | Where it happens | the camera follows one cylinder while the rest falls away; the front half of the barrel turns transparent |
| 6.6 to 10.9 | The parts | rod, piston, guide, barrel and end cap move apart along the bore, then together again |
| 10.9 to 18.8 | How it works | oil fills one chamber, then the other; "Oil in" and "Oil out" swap as the arrow turns round |
| 18.8 to 24 | The result | back on the machine: both rods pull, the blade swings up |

What to borrow

- Leader lines are projected from a point on the part (`projectWorldToStage`), so a name stays on its part while the camera moves.
- The cut face stays opaque beside the ghosted shell. Without it the wall has no thickness.
- Rod length is computed from the two pivots at every frame. The offsets that pull the parts apart are separate from the working stroke, so both can move at once.
- Red is oil coming in, blue is the return side, green is motion. Nothing else uses those colours.

Look at 2, 6, 9, 14 and 21 s.
