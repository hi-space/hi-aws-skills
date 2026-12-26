# motion-diagram

기술이나 시스템이 **어떻게 작동하는지** 한 화면의 움직이는 그림으로 설명하는 스킬입니다. 그림의 각 부분이 작동 순서대로 하나씩 나타나면서 연결선이 이어지고, 아래에는 설명 문장이 나옵니다. 아직 설명하지 않은 부분은 흐리게도 미리 보여 주지 않습니다. 전체 그림은 gif와 mp4로 나오고, **부분 하나만 gif나 svg로 따로 빼서** 슬라이드나 문서에 넣을 수도 있습니다.

## 미리보기

아래는 모두 이 스킬로 만든 움직이는 svg입니다. 페이지를 열면 바로 재생되고, 파일은 [docs/samples/](docs/samples/)에 있습니다.

### AI 에이전트의 도구 사용 과정

고리 형태, 흰 배경. LLM이 사용할 도구를 고르면 프로그램이 그 도구를 실행합니다. 실행 결과를 컨텍스트에 추가하고 LLM이 다시 판단합니다. ([svg](docs/samples/agent-tool-use-moving.svg) · [원본](skills/motion-diagram/examples/agent-tool-use/diagram.py))

![판단, 도구 호출, 도구 실행, 결과 추가가 고리로 이어진 움직이는 그림](docs/samples/agent-tool-use-moving.svg)

### RAG 적용 전후의 답변 비교

좌우 비교, 크림색 배경. 질문만 입력했을 때의 추측한 답변과, 검색한 원문을 함께 입력했을 때의 출처가 있는 답변을 비교합니다. ([svg](docs/samples/rag-or-guess-moving.svg) · [원본](skills/motion-diagram/examples/rag-or-guess/diagram.py))

![같은 질문에 대한 두 답변을 좌우로 비교하는 움직이는 그림](docs/samples/rag-or-guess-moving.svg)

### 로봇의 Sim-to-Real 학습 과정

장소 하나를 그린 큰 그림, 어두운 배경. 시뮬레이션에서 학습한 정책 신경망을 실제 로봇에 배포하고, 현장의 실패 기록을 시뮬레이션 조건에 추가합니다. ([svg](docs/samples/robot-sim-to-real-moving.svg) · [원본](skills/motion-diagram/examples/robot-sim-to-real/diagram.py))

![왼쪽 시뮬레이션에서 학습한 정책 신경망이 오른쪽 현장의 로봇에 배포되는 움직이는 그림](docs/samples/robot-sim-to-real-moving.svg)

### LLM 도구 호출의 요청과 실행 순서

주고받는 순서, 남색 배경. LLM은 호출할 도구와 입력값을 텍스트로 출력합니다. 프로그램이 도구를 실행하고 결과를 LLM에 보냅니다. ([svg](docs/samples/tool-exchange-moving.svg) · [원본](skills/motion-diagram/examples/tool-exchange/diagram.py))

![사용자, 프로그램, LLM, 도구가 주고받는 요청과 결과를 위에서 아래로 그린 움직이는 그림](docs/samples/tool-exchange-moving.svg)

### 로봇 팔의 카메라 기반 물체 파지 과정

장소 하나를 그린 큰 그림, 흰 배경. 카메라가 측정한 상자의 위치를 로봇 기준 위치로 변환하고, 그 위치에 맞는 관절 각도를 계산합니다. ([svg](docs/samples/robot-arm-grasping-moving.svg) · [원본](docs/samples/robot-arm-grasping.py))

요청: `로봇 팔이 카메라로 물체를 보고 집는 과정을 움직이는 다이어그램으로 설명해줘. 흰 배경 문서에 넣을 거야.`

![로봇 팔, 카메라, 상자를 한 작업대에 그리고 좌표 변환과 관절 각도 계산을 보여 주는 움직이는 그림](docs/samples/robot-arm-grasping-moving.svg)

### S3 업로드 이벤트의 처리 과정

AWS 구성도, 흰 배경. 공식 AWS 아이콘을 씁니다. S3가 객체 생성 이벤트로 Lambda 함수를 호출하고, 함수가 파일 이름과 크기를 DynamoDB에 저장합니다. ([svg](docs/samples/s3-upload-event-moving.svg) · [원본](skills/motion-diagram/examples/s3-upload-event/diagram.py))

![S3, Lambda, DynamoDB 아이콘이 차례로 나타나며 이벤트가 전달되는 움직이는 그림](docs/samples/s3-upload-event-moving.svg)

## 형태와 배경

형태는 정해져 있지 않습니다. 무엇을 설명하는지 보고 고르며, 부분의 수도 내용에 따라 달라집니다.

| 설명의 핵심 | 형태 | 예시 원본 |
|---|---|---|
| 같은 과정을 반복하면서 데이터가 쌓이거나 결과가 좋아진다 | 고리. 가운데에는 반복할 때마다 바뀌는 것을 둡니다 | [agent-tool-use](skills/motion-diagram/examples/agent-tool-use/diagram.py) (흰 배경) |
| 두 방식이 무엇이 다른가 | 좌우 비교 | [rag-or-guess](skills/motion-diagram/examples/rag-or-guess/diagram.py) (크림색 배경) |
| 어디에서 무엇이 움직이는가 | 장소 하나를 그린 큰 그림 | [robot-sim-to-real](skills/motion-diagram/examples/robot-sim-to-real/diagram.py) (어두운 배경) |
| 누가 누구에게 무엇을 보내는가 | 주고받는 순서 | [tool-exchange](skills/motion-diagram/examples/tool-exchange/diagram.py) (남색 배경) |
| 단계마다 안을 들여다봐야 한다 | 줄지어 놓은 카드 | [rag-answer](skills/motion-diagram/examples/rag-answer/diagram.py) (어두운 배경) |
| 요청이 어느 AWS 서비스를 지나가는가 | 공식 아이콘을 쓴 AWS 구성도 | [s3-upload-event](skills/motion-diagram/examples/s3-upload-event/diagram.py) (흰 배경) |

층, 나무, 깔때기, 시간축처럼 다른 모양이 맞으면 그 모양으로 그립니다. 놓는 방법은 [references/forms.md](skills/motion-diagram/references/forms.md)에 있습니다.

배경은 흰색, 어두운 색, 또는 원하는 색으로 정하고 글자와 선은 배경에 맞춰 바뀝니다. 넣을 곳을 알려주면 그 색에 맞추고, 알 수 없으면 흰색으로 그립니다. 이미 만든 그림도 `--page` 하나로 다른 배경에 다시 그릴 수 있습니다.

## 공식 AWS 아이콘

공식 [AWS Architecture Icons](https://aws.amazon.com/architecture/icons/)(릴리스 07312026, 812개)가 들어 있어 이 플러그인만 설치해도 됩니다. gif, mp4, svg, png에 모두 들어갑니다. 압축한 아이콘 파일은 0.8 MB입니다.

- 아이콘의 모양과 색은 바꾸지 않습니다. 배경을 바꿔도 아이콘 색은 그대로이고, 돌리거나 늘이거나 자르면 `check`가 오류로 알려줍니다.
- 공식 패키지에 없는 이름은 오류와 함께 비슷한 이름을 알려줍니다. 비슷하게 그리거나 다른 서비스의 아이콘으로 대신하지 않습니다. Bedrock AgentCore의 Runtime, Gateway 같은 세부 아이콘은 공식 패키지에 없어서 AgentCore 서비스 아이콘만 쓸 수 있습니다.
- 움직이지 않는 구성도나 HTML에서 단계별로 넘겨 보는 구성도는 [aws-diagram-design](../aws-diagram-design/)을 씁니다.

## 요청 예시

- `RAG가 문서를 찾아 답하는 과정을 움직이는 다이어그램으로 그려줘`
- `AI 에이전트가 도구를 쓰며 반복해서 일하는 과정을 움직이는 그림으로 설명해줘`
- `두 방식의 차이를 나란히 비교하는 gif로 만들어줘. 발표 자료 배경은 남색이야`
- `S3에 파일이 올라오면 Lambda가 처리하는 과정을 AWS 아이콘이 들어간 gif로 만들어줘`
- `방금 만든 그림에서 강화학습 부분만 gif로 빼줘`

## 산출물

| 파일 | 내용 |
|---|---|
| `<이름>.mp4`, `<이름>.gif`, `<이름>-moving.svg` | 전체 그림. **설명 중인 부분만 움직이고**, 설명이 끝난 부분은 핵심을 보여 주는 장면에서 멈춥니다. 30~45초이며 끝나면 처음으로 이어집니다. 첫 화면은 완성된 그림이라 슬라이드나 미리보기에서 비어 보이지 않고, 재생하면 0.3초 안에 사라진 뒤 하나씩 다시 나타납니다. 에이전트나 강화학습처럼 반복되는 과정은 앞으로 되돌아가 **두 번째에는 무엇이 달라지는지** 보여 줍니다 |
| `<이름>.png`, `<이름>.svg` | 모든 부분이 나타난 완성 화면. **움직이지 않습니다** |
| `cards/01-<부분>.gif`, `.svg`, `.png` | 부분 하나씩. gif와 svg는 움직이고 끊김 없이 반복됩니다. 번호는 작동 순서입니다 |

**움직이는 svg는 `<이름>-moving.svg`입니다.** 이름이 비슷한 `<이름>.svg`는 정지 그림입니다. `cards/`의 svg는 이름에 `-moving`이 없어도 움직입니다.

글자는 외곽선으로 그려 넣어서 어느 컴퓨터에서 열어도 똑같이 보입니다. svg에는 스크립트나 외부 주소가 없어서 `<img>`로 넣어도 움직입니다. PowerPoint처럼 svg 애니메이션을 재생하지 않는 곳에는 gif를 쓰세요.

## 명령

그림은 Python 파일 하나로 적습니다. 부분, 연결선, 단계, 움직이는 장면이 모두 그 안에 있습니다. 이 파일은 실행되는 코드이므로 믿을 수 있는 파일만 여세요.

```bash
S=skills/motion-diagram/scripts/motion_diagram.py
python3 $S doctor                         # 준비되었는지 확인
python3 $S setup                          # 처음 한 번. 필요한 패키지를 별도 환경에 설치
python3 $S icons  lambda                  # 이 단어가 들어간 공식 AWS 아이콘의 이름
python3 $S check  my-diagram              # 겹친 글자, 잘린 문장, 끊기는 반복, 비유나 번역체 문장을 찾습니다
python3 $S sheet  my-diagram -o look.png  # 모든 단계를 그림 한 장으로 모아 봅니다
python3 $S render my-diagram -o out       # 전체 그림. 모든 형식에 2분쯤 걸립니다
python3 $S render my-diagram -o out-navy --page "#0f1f3d"   # 같은 그림을 남색 배경으로
python3 $S cards  my-diagram -o out/cards # 모든 부분을 따로
```

부분을 따로 뺄 때 고를 수 있는 것:

| 옵션 | 결과 |
|---|---|
| `--only learn,policy` | 고른 부분만 |
| `--formats gif` | 고른 형식만. `gif,svg,png` 중에서 |
| `--picture-only` | 제목과 설명 없이 그림만 |
| `--no-number` | 순서 번호 없이 |
| `--background transparent` | 배경 없이. 색 이름이나 `#ffffff`도 됩니다 |
| `--width 480` | 가로 크기(픽셀) |
| `--page "#ffffff"` | 올릴 페이지의 색. 글자와 선을 이 색에 맞추고, 배경 없는 gif의 가장자리도 이 색에 맞춰 부드럽게 만듭니다 |

## 설명의 기준

그리기 전에 정하는 항목이 [concept-motion](../concept-motion/)과 같습니다. 핵심 문장, 구성 요소의 정확한 기술 이름, 작동 순서, 오가는 데이터, 이유, 한계, 업무 예시, 숫자의 출처입니다. 여기에 그림의 형태와 배경색, 그렇게 고른 이유를 더합니다. 이름은 한글 용어와 원어를 함께 적습니다.

## 화면에 쓰는 문장

- 제목은 설명하는 대상과 내용을 적은 명사구입니다. `AI 에이전트의 도구 사용 과정`처럼 쓰고, `~한다`로 끝나는 문장이나 쉼표가 있는 제목은 쓰지 않습니다.
- 이름, 연결선, 카드의 짧은 설명도 명사로 끝냅니다. 연결선에는 전달되는 데이터의 이름을 적습니다.
- 아래쪽 설명은 완전한 문장입니다. 무엇이 무엇을 하는지 그대로 적고 은유, 비유, 번역체를 쓰지 않습니다. `LLM은 지난 대화를 기억하지 못해요` 대신 `LLM은 이전 대화를 저장하지 않습니다`라고 씁니다.

`check`가 제목과 문장을 검사해 고칠 곳을 알려줍니다. 규칙과 전후 예문은 [SKILL.md](skills/motion-diagram/SKILL.md)에 있습니다.

## 필요한 것

Python 3.10 이상과 인터넷 연결(`setup`을 실행할 때만). ffmpeg가 없으면 `setup`이 함께 받습니다. 패키지는 `~/.cache/motion-diagram`에만 설치되고, 브라우저는 필요 없습니다.

## 설치

```
/plugin marketplace add hi-space/hi-aws-skills
/plugin install motion-diagram@hi-aws-skills
```

스킬만 쓸 때:

```bash
ln -s "$PWD/hi-aws-skills/plugins/motion-diagram/skills/motion-diagram" ~/.claude/skills/motion-diagram
```

원본인 fireworks-tech-graph가 함께 설치되어 있으면 같은 요청에 두 스킬이 경쟁합니다. 하나만 남기세요.

## 원본과 라이선스

[fireworks-tech-graph](https://github.com/yizhiyanhua-ai/fireworks-tech-graph)(MIT)로 만든 도표에서 출발했습니다. 카드 배치와 색을 이어받았고, 다른 형태와 생성기는 새로 만들었습니다. 차이는 [UPSTREAM.md](UPSTREAM.md)에, 라이선스 고지는 [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)에 있습니다. AWS 아이콘은 MIT가 아니라 [AWS 이용 약관](https://aws.amazon.com/architecture/icons/)을 따릅니다.

## 문서

- [SKILL.md](skills/motion-diagram/SKILL.md): 기획표, 형태와 배경 고르기, 문장 쓰는 법, 작업 순서, 명령, 부분별 내보내기
- [references/forms.md](skills/motion-diagram/references/forms.md): 형태별로 놓는 방법과 코드 조각
- [references/spec.md](skills/motion-diagram/references/spec.md): 그림 파일에 적는 항목, 시간, 검사에 걸렸을 때 고치는 방법
- [references/scenes.md](skills/motion-diagram/references/scenes.md): 움직이는 장면. 준비된 장면 10가지와 직접 그리는 방법

## 다른 스킬과의 구분

장면이 바뀌거나 카메라가 움직이는 영상은 `concept-motion`의 `concept-film`, 움직이지 않는 설명 그림은 `svg-figure`, 움직이지 않는 AWS 구성도와 HTML 단계 표시는 `aws-diagram-design`, draw.io에서 계속 편집할 파일은 `aws-drawio-diagram`을 씁니다.

## 테스트

```bash
cd plugins/motion-diagram && python3 -m pytest tests -q
```

`setup`을 먼저 실행하면 모두 돌아갑니다. 실행하지 않았으면 그림을 그리는 테스트는 건너뛰고, 건너뛴 이유를 알려줍니다.
