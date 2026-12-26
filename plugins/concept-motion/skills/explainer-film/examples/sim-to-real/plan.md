# Plan: how a robot learns in simulation and works in the real world

40 seconds, 16:9, Korean text, no narration. The film's job is a technical explanation: afterwards a viewer can say how the thing works and why. The order of the film is the order in which the system works.

| Row | This film |
|---|---|
| Takeaway | The policy works on the real robot because it was trained in simulation under conditions that kept changing, so the real conditions lie within the range it was trained on. |
| Parts | 시뮬레이션(Simulation), 강화학습(Reinforcement Learning) with its 보상(Reward), 도메인 랜덤화(Domain Randomization), 정책(Policy), 관측(Observation) and 행동(Action) |
| Steps | 1. Build the cell again in simulation: the real cell goes in, a copy that can fail without damage comes out. 2. Many copies are trained at the same time: attempts go in, each is a success or a failure, and that is the reward. 3. Change light, friction, weight and position: the same job goes in under new conditions, a policy that succeeds under them comes out. 4. Move the policy into the real robot's controller. 5. See, decide, move, over and over: a camera image goes in, a joint movement comes out. 6. A failure in the real cell goes back into the simulation. |
| What moves | the box; the policy, a chip with a small network, from the virtual to the real robot; the failed case, a photo of the fallen box, back into the simulation |
| Why | training in the real cell only is slow (the clock races through one careful attempt), expensive (crushed boxes) and dangerous (a person at the fence) |
| Limit | a tall box in slippery film, a condition the training did not have, still falls; it is added to the simulation and trained again |
| Example | an arm that moves boxes from one conveyor to another |
| Facts | No numbers on screen. Simulation gives plenty of data without the safety concerns: Peng et al., https://arxiv.org/abs/1710.06537. With enough variation in the simulator the real world looks like one more variation: Tobin et al., https://arxiv.org/abs/1703.06907. Policies trained under changed friction, mass and appearance work on real robots: OpenAI, https://arxiv.org/abs/1808.00177. A few real attempts correct the simulation: Chebotar et al., https://arxiv.org/abs/1810.05687 |

## Place, machine, camera

- Place: one factory cell, built once and shown twice: sunlit with yellow enamel when it is real, dark with a green grid when it is virtual. Red is failure in both.
- Machine: an arm built with the modelling kit. The same movement drives both arms, so a split screen shows one pose in two worlds.
- Camera: along the arm and past the clock, back to see many copies, back to one arm while the conditions change, then almost still while the seam between the two worlds moves.

## Shots

| Seconds | Step | Picture and camera | Text on screen, with the technical name |
|---|---|---|---|
| 0 to 6 | the problem | the real cell: a racing clock, crushed boxes, a person who jumps back | 실제 로봇으로만 학습하면 느리고, 비싸고, 위험합니다 |
| 6 to 10 | 1 | the green line sweeps across and leaves the virtual cell; a box falls, the arm tries again | 시뮬레이션에 똑같이 만듭니다. 실패하면 다시 시도합니다; 시뮬레이션(Simulation) |
| 10 to 14 | 2 | back to many arms; the floor under each turns red or green | 여러 로봇이 동시에 학습합니다; 강화학습(Reinforcement Learning); 실패, 성공 → 보상(Reward) → 정책(Policy) 수정 |
| 14 to 22 | 3 | one arm, one changed condition every 1.6 s, then many arms with all of them | 시도할 때마다 조건을 바꿉니다, 조건이 달라져도 성공합니다; 도메인 랜덤화(Domain Randomization); 조명, 마찰, 무게, 위치 |
| 22 to 26 | 4 | split screen; the chip flies into the real cabinet and the arm's joints light up | 학습한 정책을 실제 로봇에 배포합니다; 실제 로봇 배포(Sim-to-Real Transfer), 정책(Policy) |
| 26 to 30 | 5 | the camera sees, the cabinet decides, the joints move; a loop below shows which of the three is at work | 촬영하고, 추론하고, 움직입니다. 이 과정을 계속 반복합니다; 폐루프 제어(Closed-loop Control); 관측(Observation), 정책(Policy), 행동(Action) |
| 30 to 36 | 6 | the new box slips; its photo flies back into the virtual cell, a better policy returns | 학습에 없던 조건에서 실패하면 그 조건을 시뮬레이션에 추가해 다시 학습합니다; 실패 조건 추가(Real-to-Sim); 실패 사례 |
| 36 to 40 | the end | many virtual arms beside the real one, which now places the tall box | 여러 조건에서 학습했기 때문에 실제 환경에서도 성공합니다 |

## What the plan has and the film does not

- That a reward changes the policy is written but not shown. The short film shows it at 24 s.
