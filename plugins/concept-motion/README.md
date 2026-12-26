# concept-motion

기술이나 시스템이 **어떻게 작동하는지** 애니메이션 영상으로 설명하는 플러그인입니다. 스킬은 [concept-film](skills/concept-film/SKILL.md) 하나이고, 무엇을 설명하는지 먼저 정리한 뒤 세 엔진 중 맞는 것을 골라 만듭니다. 영상은 AI로 생성하지 않고 코드로 그리며, 렌더링까지 이 컴퓨터에서 끝납니다. 로그인, 업로드, 유료 서비스는 쓰지 않습니다.

## 엔진

엔진 이름은 가져온 원본 저장소의 이름입니다. 스킬이 하나를 고르고, 무엇을 왜 골랐는지 결과와 함께 알려줍니다. 요청에 엔진 이름이나 "시뮬레이션으로", "단면으로" 같은 말을 적으면 그대로 따릅니다.

| 엔진 | 이럴 때 | 요청 예시 |
|---|---|---|
| [hyperframes](skills/concept-film/engines/hyperframes/GUIDE.md) | 작동 순서를 장면으로 나눠 설명할 때. 따로 맞는 엔진이 없으면 이것을 씁니다 | `RAG가 문서를 찾아 답하는 과정을 애니메이션으로 설명해줘` |
| [claude-motion](skills/concept-film/engines/claude-motion/GUIDE.md) | 수백 개가 동시에 움직이는 모습, 한 화면에서 두 상태 비교, 물체 하나를 돌아보는 3D | `KV 캐시를 쓰면 왜 빨라지는지 시뮬레이션으로 보여줘` |
| [explainer-video](skills/concept-film/engines/explainer-video/GUIDE.md) | 실제 같은 장소와 기계, 단면도와 분해도. 가로 영상과 세로 영상을 함께 만들 때 | `로봇 관절 안의 감속기가 어떻게 움직이는지 단면으로 보여줘` |

쇼츠용 세로 영상은 `hyperframes`와 `explainer-video`로 만들 수 있습니다. 한 화면에서 부분이 하나씩 나타나는 구조도와 gif·svg는 별도 플러그인 [motion-diagram](../motion-diagram/)을 씁니다.

## 1.0.0에서 올릴 때

- `scene-film`, `sim-film`, `explainer-film` 스킬이 `concept-film` 하나로 합쳐졌습니다. `/concept-motion:scene-film`처럼 부르던 명령은 `/concept-motion:concept-film`으로 바꾸세요.
- 스킬 폴더를 직접 연결했다면 예전 링크 세 개를 지우고 `concept-film`을 새로 연결하세요.
- **예전에 만든 영상 폴더는 그대로 쓰면 됩니다.** 폴더 안에 엔진과 글꼴이 들어 있어서 수정과 렌더링 명령이 바뀌지 않습니다.

## 샘플 영상

그림을 누르면 YouTube에서 재생됩니다. 앞의 세 편은 같은 주제를 엔진별로 만든 것이라 표현 방식의 차이를 비교할 수 있습니다.

| hyperframes | claude-motion |
|---|---|
| [![로봇의 Sim-to-Real 학습 과정 (hyperframes)](https://img.youtube.com/vi/Vr1BJRsoEE4/maxresdefault.jpg)](https://youtu.be/Vr1BJRsoEE4) | [![로봇의 Sim-to-Real 학습 과정 (claude-motion)](https://img.youtube.com/vi/sb6Wns35Obg/maxresdefault.jpg)](https://youtu.be/sb6Wns35Obg) |
| **로봇의 Sim-to-Real 학습 과정**, 40초. 작동 순서를 장면으로 나눠 설명합니다. 실제 로봇으로만 학습할 때의 문제부터 실패 사례를 다시 학습하는 단계까지 보여 줍니다. | **로봇의 Sim-to-Real 학습 과정**, 55초. 로봇 441대가 동시에 학습하면서 성공률이 달라지는 모습을 보여 주고, 시뮬레이션과 실제 환경을 한 화면에서 비교합니다. |

| explainer-video | explainer-video, 단면도 |
|---|---|
| [![로봇의 Sim-to-Real 학습 과정 (explainer-video)](https://img.youtube.com/vi/KwN2yKJ4UuY/maxresdefault.jpg)](https://youtu.be/KwN2yKJ4UuY) | [![볼 밸브의 개폐 구조 (explainer-video)](https://img.youtube.com/vi/hZfVkX-tKLM/maxresdefault.jpg)](https://youtu.be/hZfVkX-tKLM) |
| **로봇의 Sim-to-Real 학습 과정**, 76초. 작업대와 로봇을 3D로 그리고, 시뮬레이션 학습과 실제 환경의 작업을 번갈아 보여 줍니다. 학습에 없던 모양의 물체에서 실패하는 경우도 나옵니다. | **볼 밸브의 개폐 구조**, 22초. 기계의 단면을 보여 줍니다. 손잡이를 90도 돌리면 볼의 구멍이 관을 열거나 막습니다. |

## 참고용 데모

`explainer-video` 엔진에 들어 있는 24초짜리 데모 6개입니다. 요청에 "`exploded-view`처럼"이라고 적으면 그 표현 기법을 참고하고, 내용은 요청한 주제로 새로 만듭니다. 그림은 각 데모의 2, 6, 9, 14, 18, 22초 장면입니다.

### machine-cutaway (기계 단면)

불도저의 유압 실린더를 떼어 내 반투명하게 열고, 기름이 피스톤을 양쪽으로 미는 과정을 보여 줍니다. 한 부품을 따라가며 안을 열어 볼 때 참고합니다. ([코드](skills/concept-film/engines/explainer-video/toolkit/styles/machine-cutaway/) · [기법 설명](skills/concept-film/engines/explainer-video/toolkit/styles/machine-cutaway/STYLE.md))

![기계 단면 데모 machine-cutaway의 장면 6개](docs/samples/machine-cutaway.jpg)

### exploded-view (분해도)

수랭식 AI 연산 장비를 층별로 들어 올려 냉각수, 공기, 데이터, 열의 경로를 보여 줍니다. 여러 층으로 된 장치와 그 사이의 흐름을 설명할 때 참고합니다. ([코드](skills/concept-film/engines/explainer-video/toolkit/styles/exploded-view/) · [기법 설명](skills/concept-film/engines/explainer-video/toolkit/styles/exploded-view/STYLE.md))

![분해도 데모 exploded-view의 장면 6개](docs/samples/exploded-view.jpg)

### industrial-flow (공정 흐름)

원유가 증류탑에 들어가 증기와 액체로 분리되고 옆 관으로 나오는 과정을 따라갑니다. 원료 하나가 설비를 지나며 바뀌는 과정을 설명할 때 참고합니다. ([코드](skills/concept-film/engines/explainer-video/toolkit/styles/industrial-flow/) · [기법 설명](skills/concept-film/engines/explainer-video/toolkit/styles/industrial-flow/STYLE.md))

![공정 흐름 데모 industrial-flow의 장면 6개](docs/samples/industrial-flow.jpg)

### intuitive-physics (보이지 않는 물리량)

MOSFET의 게이트 전압이 전류를 조절하는 원리를 화살표와 구슬로 보여 줍니다. 전류, 전압, 전기장처럼 눈에 보이지 않는 것을 설명할 때 참고합니다. ([코드](skills/concept-film/engines/explainer-video/toolkit/styles/intuitive-physics/) · [기법 설명](skills/concept-film/engines/explainer-video/toolkit/styles/intuitive-physics/STYLE.md))

![보이지 않는 물리량 데모 intuitive-physics의 장면 6개](docs/samples/intuitive-physics.jpg)

### monolith-world (큰 장소 하나)

평형추가 내려가면서 다리가 올라가고 배가 지나가는 과정을 여러 카메라로 보여 줍니다. 규모가 큰 시설과 함께 움직이는 부분을 설명할 때 참고합니다. ([코드](skills/concept-film/engines/explainer-video/toolkit/styles/monolith-world/) · [기법 설명](skills/concept-film/engines/explainer-video/toolkit/styles/monolith-world/STYLE.md))

![큰 장소 하나 데모 monolith-world의 장면 6개](docs/samples/monolith-world.jpg)

### transformer-interior (소프트웨어 내부)

LLM이 토큰 임베딩, 어텐션, 소프트맥스를 거쳐 다음 단어를 고르는 과정을 입체로 보여 줍니다. 모델이나 소프트웨어의 계산 과정을 설명할 때 참고합니다. ([코드](skills/concept-film/engines/explainer-video/toolkit/styles/transformer-interior/) · [기법 설명](skills/concept-film/engines/explainer-video/toolkit/styles/transformer-interior/STYLE.md))

![소프트웨어 내부 데모 transformer-interior의 장면 6개](docs/samples/transformer-interior.jpg)

## 설명의 기준

어느 엔진이든 코드를 쓰기 전에 같은 기획표를 채웁니다. 다 보고 나서 "이래서 이렇게 작동한다"고 말할 수 있어야 합니다.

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

- 1920x1080, 30fps(`claude-motion`은 60fps), 요청한 언어의 자막. 한국어 글꼴 Pretendard가 들어 있습니다.
- 초안을 먼저 만들어 보여 주고, 최종 렌더링에 걸릴 예상 시간을 알린 뒤 렌더링합니다. GPU가 없는 컴퓨터는 오래 걸립니다. `hyperframes`로 만든 60초 영상은 GPU 없는 64코어 서버에서 초안 5분, 최종 57분이 걸렸습니다.
- 내레이션 없음. 효과음은 영상의 시간표에서 합성합니다.
- 영상마다 작업 폴더를 따로 만들고, 필요한 패키지도 그 안에만 설치합니다.

## 필요한 것

| 엔진 | 필요한 프로그램 | 브라우저 |
|---|---|---|
| hyperframes | Node 22.19 이상, Python 3, ffmpeg | 처음 실행할 때 렌더링 도구와 Chrome을 합쳐 약 320 MB를 받습니다 |
| claude-motion | Node 20 이상, Python 3, ffmpeg | 설치된 Chromium을 찾아 씁니다. 없으면 작업 폴더에서 `npx playwright install chromium`을 한 번 실행합니다 |
| explainer-video | Node 20 이상, Python 3와 numpy·scipy·Pillow, ffmpeg | 설치된 Chrome, Chromium, Brave, Edge 중 하나를 씁니다. 없으면 작업 폴더에서 `npx playwright-core install chromium`을 한 번 실행합니다 |

## 설치

```
/plugin marketplace add hi-space/hi-aws-skills
/plugin install concept-motion@hi-aws-skills
```

스킬만 쓸 때는 폴더 하나만 연결합니다. 이 폴더만 있으면 작동합니다.

```bash
ln -s "$PWD/hi-aws-skills/plugins/concept-motion/skills/concept-film" ~/.claude/skills/concept-film
```

원본인 HyperFrames, explainer-video가 함께 설치되어 있으면 같은 요청에 두 스킬이 경쟁합니다. 하나만 남기세요.

## 원본과 라이선스

| 엔진 | 원본 | 라이선스 |
|---|---|---|
| `engines/hyperframes` | [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | Apache-2.0 |
| `engines/claude-motion` | [whaleyxbt/claude-motion](https://github.com/whaleyxbt/claude-motion) | MIT |
| `engines/explainer-video` | [doorlessai/explainer-video](https://github.com/doorlessai/explainer-video) | MIT |

무엇을 유지하고 바꾸고 뺐는지는 [UPSTREAM.md](UPSTREAM.md)와 각 엔진 폴더의 `UPSTREAM.md`에, 라이선스 고지는 [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)에 있습니다. `claude-motion`의 Remotion 경로는 요청할 때만 설치하며, 직원이 4명 이상인 영리 조직은 Remotion 회사 라이선스가 필요합니다.

## 다른 스킬과의 구분

웹 화면을 녹화한 데모 영상은 `demo-video-recorder`, 정지 그림은 `svg-figure`, 공식 AWS 아이콘이 들어간 구성도는 `aws-diagram-design`(정지), `motion-diagram`(움직이는 gif·mp4)을 씁니다.

## 테스트

```bash
cd plugins/concept-motion && python3 -m pytest tests -q
```

브라우저와 네트워크 없이 돌아갑니다.
