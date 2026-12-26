# Plan: training in simulation, work in the real world

76 seconds, 16:9 and 9:16, Korean text. The captions carry the explanation; `--local-voice` can read them. The film's job is a technical explanation: afterwards a viewer can say how the thing works and why. The order of the film is the order in which the system works.

| Row | This film |
|---|---|
| Takeaway | The robot succeeds in its first real attempt because its policy was trained in simulation under conditions that kept changing, so the real conditions lie within the range it was trained on. |
| Parts | 물리 시뮬레이션(Physics Simulation), 강화학습(Reinforcement Learning), 보상(Reward), 정책 최적화(Policy Optimization), 병렬 시뮬레이션(Parallel Simulation), 도메인 랜덤화(Domain Randomization), 정책(Policy), 폐루프 제어(Closed-loop Control) |
| Steps | 1. Copy the robot and its table into a simulation with gravity and weight. 2. Try: a movement goes in, the cup stands or falls, a reward comes out. 3. Change the movement a little towards more reward, in hundreds of copies at once. 4. Change light, shape, weight and slipperiness, so that the policy keeps the movements that succeed under all of them. 5. Move the policy into the real robot. 6. See, decide, move; an unknown object that falls goes back into the simulation. |
| What moves | the cup; the reward as a score at the hand that earned it; the policy as a glowing core that passes from the virtual to the real robot |
| Why | a fall in the simulation breaks nothing, and hundreds of copies can fall at the same time |
| Limit | a vase, a shape the training did not have (학습 분포 밖, Out of Distribution), slips out of the hand |
| Example | a robot that takes cups from a belt and puts them on a tray |
| Facts | The scores +1 and -1 are marked as examples (보상(Reward) 예시). Hundreds at once is a cautious statement: a simulator on one graphics card runs tens of thousands, Makoviychuk et al., https://arxiv.org/abs/2108.10470. Changed conditions: Tobin et al., https://arxiv.org/abs/1703.06907, and Peng et al., https://arxiv.org/abs/1710.06537. Back into the simulation: Chebotar et al., https://arxiv.org/abs/1810.05687 |

## Place, machine, camera

- Place: one table, warm and sunlit when it is real, violet with a grid when it is virtual.
- Machine: an arm whose hand has a screen, so attention and failure can be read from it. The same function moves both robots.
- Camera: a slow drift, once back to see hundreds of tables, and a seam that wipes from one world into the other. In portrait the camera stands further back and the split screen is top and bottom.

## Shots

| Seconds | Step | Picture | Heading, and the technical name under it |
|---|---|---|---|
| 0 to 9 | the question | a real robot places a cup correctly in its first job | 첫 작업 |
| 9 to 14 | 1 | the seam wipes the table into its virtual copy, gravity as an arrow | 실제와 같은 시뮬레이션, 물리 시뮬레이션(Physics Simulation) |
| 14 to 24 | 2 | hits the cup, drops the cup, places the cup, each with its score | 첫 시도, 반복 시도, 성공한 시도, 강화학습(Reinforcement Learning) |
| 24 to 28 | 3 | many paths close in on the good one | 보상이 커지는 동작, 정책 최적화(Policy Optimization) |
| 28 to 35 | 3 | hundreds of tables, red and green | 수백 대 동시 학습, 병렬 시뮬레이션(Parallel Simulation) |
| 35 to 46 | 4 | the same movement under four changed conditions | 실제 환경과의 차이, 시뮬레이션과 현실의 차이(Sim-to-Real Gap); 조명, 모양, 무게, 마찰, 도메인 랜덤화(Domain Randomization) |
| 46 to 51 | 5 | split screen, the core passes over, the real robot opens its eyes | 가상, 실제, Sim-to-Real 전이 |
| 51 to 60 | 6 | cups in different places, each found by the camera first | 촬영, 추론, 제어: 관측(Observation), 정책(Policy), 행동(Action); 컵 위치에 따른 동작, 폐루프 제어(Closed-loop Control) |
| 60 to 67 | 6 | the vase falls; the same vase in the simulation | 학습에 없던 물체, 학습 분포 밖(Out of Distribution); 시뮬레이션에 추가, Real-to-Sim |
| 67 to 76 | the end | one movement, half virtual and half real | 시뮬레이션 학습, 실제 환경 작업 |

## What the plan has and the film does not

- The contrast is told and not shown: no robot trained without changed conditions fails next to this one.
