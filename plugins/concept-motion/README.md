# concept-motion

기술이나 시스템이 **어떻게 작동하는지** 애니메이션 영상으로 설명하는 플러그인입니다. 스킬 세 개가 들어 있고, 표현 방식이 서로 다릅니다. 영상은 AI로 생성하지 않고 코드로 그리며, 렌더링까지 이 컴퓨터에서 끝납니다. 로그인, 업로드, 유료 서비스는 쓰지 않습니다.

## 어떤 스킬을 쓸까

| 스킬 | 이럴 때 | 요청 예시 |
|---|---|---|
| [scene-film](skills/scene-film/SKILL.md) | 작동 순서를 장면으로 나눠 설명할 때. "애니메이션으로 설명해줘"라고만 하면 이 스킬을 씁니다 | `RAG가 문서를 찾아 답하는 과정을 애니메이션으로 설명해줘` |
| [sim-film](skills/sim-film/SKILL.md) | 수백 개가 동시에 움직이는 모습, 한 화면에서 두 상태 비교, 물체 하나를 돌아보는 3D | `KV 캐시를 쓰면 왜 빨라지는지 시뮬레이션으로 보여줘` |
| [explainer-film](skills/explainer-film/SKILL.md) | 실제 같은 장소와 기계, 단면도와 분해도. 가로 영상과 세로 영상을 함께 만들 때 | `로봇 관절 안의 감속기가 어떻게 움직이는지 단면으로 보여줘` |

한 화면에서 부분이 하나씩 나타나는 구조도는 별도 플러그인 [motion-diagram](../motion-diagram/)을 씁니다.

## 샘플 영상

그림을 누르면 YouTube에서 재생됩니다. 앞의 세 편은 같은 주제를 스킬별로 만든 것이라 표현 방식의 차이를 비교할 수 있습니다.

| scene-film | sim-film |
|---|---|
| [![로봇의 Sim-to-Real 학습 과정 (scene-film)](https://img.youtube.com/vi/Vr1BJRsoEE4/maxresdefault.jpg)](https://youtu.be/Vr1BJRsoEE4) | [![로봇의 Sim-to-Real 학습 과정 (sim-film)](https://img.youtube.com/vi/sb6Wns35Obg/maxresdefault.jpg)](https://youtu.be/sb6Wns35Obg) |
| **로봇의 Sim-to-Real 학습 과정**, 40초. 작동 순서를 장면으로 나눠 설명합니다. 실제 로봇으로만 학습할 때의 문제부터 실패 사례를 다시 학습하는 단계까지 보여 줍니다. | **로봇의 Sim-to-Real 학습 과정**, 55초. 로봇 441대가 동시에 학습하면서 성공률이 달라지는 모습을 보여 주고, 시뮬레이션과 실제 환경을 한 화면에서 비교합니다. |

| explainer-film | explainer-film, 단면도 |
|---|---|
| [![로봇의 Sim-to-Real 학습 과정 (explainer-film)](https://img.youtube.com/vi/KwN2yKJ4UuY/maxresdefault.jpg)](https://youtu.be/KwN2yKJ4UuY) | [![볼 밸브의 개폐 구조 (explainer-film)](https://img.youtube.com/vi/hZfVkX-tKLM/maxresdefault.jpg)](https://youtu.be/hZfVkX-tKLM) |
| **로봇의 Sim-to-Real 학습 과정**, 76초. 작업대와 로봇을 3D로 그리고, 시뮬레이션 학습과 실제 환경의 작업을 번갈아 보여 줍니다. 학습에 없던 모양의 물체에서 실패하는 경우도 나옵니다. | **볼 밸브의 개폐 구조**, 22초. 기계의 단면을 보여 줍니다. 손잡이를 90도 돌리면 볼의 구멍이 관을 열거나 막습니다. |

## 설명의 기준

세 스킬은 코드를 쓰기 전에 같은 기획표를 채웁니다. 다 보고 나서 "이래서 이렇게 작동한다"고 말할 수 있어야 합니다.

| 항목 | 정하는 것 |
|---|---|
| Takeaway | 원인과 결과를 담은 한 문장 |
| Parts | 실제 구성 요소와 정확한 기술 이름. 예: 도메인 랜덤화(Domain Randomization) |
| Steps | 시스템이 일하는 순서대로 4~6단계. 단계마다 입력, 처리, 출력 |
| What moves | 단계 사이를 오가는 데이터를 실제 모습으로. 예: 요청, 벡터, 보상, 관절 각도 |
| Why | 이 방식이 없을 때와의 비교 |
| Limit | 작동하지 않는 조건이나 추가되는 비용 |
| Example | 실무자가 알아볼 업무 상황 |
| Facts | 숫자와 주장의 출처. 없으면 화면에 "예시"로 표시 |

제목은 `로봇의 Sim-to-Real 학습 과정`처럼 대상과 내용을 적은 명사구로 씁니다. 자막은 무엇이 무엇을 하는지 그대로 적은 완전한 문장이며, 은유와 비유, 번역체를 쓰지 않습니다. 기술 용어는 화면에 그대로 두고 문장으로 설명합니다.

## 공통 기본값

한 줄 요청이면 묻지 않고 아래 값으로 만든 뒤, 무엇을 정했는지 결과와 함께 알려줍니다.

- 1920x1080, 30fps(`sim-film`은 60fps), 요청한 언어의 자막. 한국어 글꼴 Pretendard가 들어 있습니다.
- 내레이션 없음. 효과음은 영상의 시간표에서 합성합니다.
- 영상마다 작업 폴더를 따로 만들고, 필요한 패키지도 그 안에만 설치합니다.

## 필요한 것

| 스킬 | 필요한 프로그램 | 브라우저 |
|---|---|---|
| scene-film | Node 22.19 이상, Python 3, ffmpeg | 처음 실행할 때 렌더링 도구와 Chrome을 합쳐 약 320 MB를 받습니다 |
| sim-film | Node 20 이상, Python 3, ffmpeg | 설치된 Chromium을 찾아 씁니다. 없으면 작업 폴더에서 `npx playwright install chromium`을 한 번 실행합니다 |
| explainer-film | Node 20 이상, Python 3와 numpy·scipy·Pillow, ffmpeg | 설치된 Chrome, Chromium, Brave, Edge 중 하나를 씁니다. 없으면 작업 폴더에서 `npx playwright-core install chromium`을 한 번 실행합니다 |

## 설치

```
/plugin marketplace add hi-space/hi-aws-skills
/plugin install concept-motion@hi-aws-skills
```

스킬만 쓸 때는 필요한 폴더만 연결합니다. 폴더마다 따로 작동합니다.

```bash
ln -s "$PWD/hi-aws-skills/plugins/concept-motion/skills/scene-film" ~/.claude/skills/scene-film
ln -s "$PWD/hi-aws-skills/plugins/concept-motion/skills/sim-film" ~/.claude/skills/sim-film
ln -s "$PWD/hi-aws-skills/plugins/concept-motion/skills/explainer-film" ~/.claude/skills/explainer-film
```

원본인 HyperFrames, explainer-video가 함께 설치되어 있으면 같은 요청에 두 스킬이 경쟁합니다. 하나만 남기세요.

## 원본과 라이선스

| 스킬 | 원본 | 라이선스 |
|---|---|---|
| scene-film | [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | Apache-2.0 |
| sim-film | [whaleyxbt/claude-motion](https://github.com/whaleyxbt/claude-motion) | MIT |
| explainer-film | [doorlessai/explainer-video](https://github.com/doorlessai/explainer-video) | MIT |

무엇을 유지하고 바꾸고 뺐는지는 [UPSTREAM.md](UPSTREAM.md)와 각 스킬 폴더의 `UPSTREAM.md`에, 라이선스 고지는 [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)에 있습니다. `sim-film`의 Remotion 경로는 요청할 때만 설치하며, 직원이 4명 이상인 영리 조직은 Remotion 회사 라이선스가 필요합니다.

## 다른 스킬과의 구분

웹 화면을 녹화한 데모 영상은 `demo-video-recorder`, 정지 그림은 `svg-figure`, 공식 AWS 아이콘이 들어간 아키텍처 그림은 `aws-diagram-design`을 씁니다.

## 테스트

```bash
cd plugins/concept-motion && python3 -m pytest tests -q
```

브라우저와 네트워크 없이 돌아갑니다.
