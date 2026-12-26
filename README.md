# hi-aws-skills

AWS 작업용 Agent Skills 모음입니다. Claude Code 플러그인 마켓플레이스로 설치하거나, `plugins/<name>/skills/<name>` 을 그대로 스킬 디렉터리에 복사·심링크해 Kiro 등 다른 런타임에서도 쓸 수 있습니다.

| 스킬 | 하는 일 | 문서 |
|---|---|---|
| [aws-diagram-design](plugins/aws-diagram-design/) | 공식 AWS Architecture Icons + Amazon Ember 스킨의 에디토리얼 다이어그램 27종을 HTML/SVG/PNG로 생성. draw.io·Mermaid 재작도. `scripts/pygen` Python 생성기로 한 레이아웃에서 ko/en PNG 세트를 일괄 생성 | [README](plugins/aws-diagram-design/README.md) · [SKILL.md](plugins/aws-diagram-design/skills/aws-diagram-design/SKILL.md) |
| [aws-drawio-diagram](plugins/aws-drawio-diagram/) | **편집 가능한 `.drawio` 파일**을 생성. draw.io 소스에서 재생성한 스텐실 카탈로그(1,000개+), 서비스/리소스 두 패턴 규칙, 레이아웃 관례, 템플릿 5종, 검증 스크립트, draw.io에 없는 아이콘(Bedrock AgentCore 리소스)의 SVG 폴백 | [README](plugins/aws-drawio-diagram/README.md) · [SKILL.md](plugins/aws-drawio-diagram/skills/aws-drawio-diagram/SKILL.md) |
| [aws-ppt-master](plugins/aws-ppt-master/) | ppt-master 포크. 문서·주제에서 네이티브 편집 가능한 PPTX 생성. AI 이미지는 Amazon Bedrock(Stability) 만 사용, PPTX 레이아웃·한국어 카피 보이스 QA, AWS 아이콘 304개 | [README](plugins/aws-ppt-master/README.md) · [SKILL.md](plugins/aws-ppt-master/skills/aws-ppt-master/SKILL.md) |
| [aws-tech-blog-writer](plugins/aws-tech-blog-writer/) | AWS 기술 블로그(한국어) 원고 작성과 검토. `aws-tech-blog-writer`가 자료에서 사실 목록, 계획, 리서치와 다이어그램, 초안(새 서브에이전트)까지 만들고 `aws-blog-review`에 넘기면, 리뷰 스킬이 린트·AWS 문서 팩트체크·첫 독자 스토리 리뷰를 병렬로 돌려 보고서와 개정본, 글 제목으로 이름 붙인 Word(.docx)를 냅니다. 다 쓴 원고(.md/.docx)만 검토할 때도 `aws-blog-review`를 씁니다 |
| [aws-workshop-studio](plugins/aws-workshop-studio/) | [workshop-scaffold](https://github.com/netsgo0319/workshop-scaffold) 포크. 주제·시나리오·대상 고객에서 **핸즈온 AWS 워크샵 한 벌**(quick-* VitePress 사이트, 시나리오 실습, 샘플 데이터셋)을 8단계 파이프라인으로 생성. **왜 이 아키텍처인지·서비스별 가치·도입 전후**를 개요 페이지에 필수로 담고(INV-9), 아키텍처 다이어그램은 `aws-diagram-design` 으로 그림. 레벨×직군 페르소나 리뷰와 참가자 워크스루 루프로 검수. 단독 스킬 `aws-fact-check`(GA/리전 사실 확인), `persona-review` 포함 | [README](plugins/aws-workshop-studio/README.md) · [SKILL.md](plugins/aws-workshop-studio/skills/workshop-scaffold/SKILL.md) |
| [svg-figure](plugins/svg-figure/) | **설명용 그림**을 SVG로 직접 그려 `.svg`와 `.png`로 냄(HTML 인라인도 가능). 색을 상태 토큰(확정·신규·위험·제안)으로만 써서 라이트·다크에서 그대로 읽히고, 캔버스별 글자 크기 하한과 물체·동작 도해 6종을 따름. 검사기, 라이트·다크·휴대폰 미리보기, 내보내기 스크립트 포함. AWS 전용 아님 | [README](plugins/svg-figure/README.md) · [SKILL.md](plugins/svg-figure/skills/svg-figure/SKILL.md) |
| [concept-motion](plugins/concept-motion/) | 기술이나 시스템이 **어떻게 작동하는지 설명하는 애니메이션 영상**. 구성 요소, 작동 순서, 이유, 한계를 먼저 정리한 뒤 코드로 그려 이 컴퓨터에서 렌더링합니다. 스킬 3종: `scene-film`(장면으로 나눠 단계별로 설명), `sim-film`(수백 개가 함께 움직이는 시뮬레이션이나 물체 하나를 도는 3D), `explainer-film`(실제 같은 공간과 기계, 단면도, 가로·세로 영상). AWS 전용 아님 | [README](plugins/concept-motion/README.md) · [샘플 영상](plugins/concept-motion/README.md#샘플-영상) · [scene-film](plugins/concept-motion/skills/scene-film/SKILL.md) · [sim-film](plugins/concept-motion/skills/sim-film/SKILL.md) · [explainer-film](plugins/concept-motion/skills/explainer-film/SKILL.md) |
| [motion-diagram](plugins/motion-diagram/) | **부분이 작동 순서대로 하나씩 나타나는 움직이는 그림 한 장**. 형태는 내용에 따라 고리, 좌우 비교, 장소 하나를 그린 큰 그림, 주고받는 순서, 줄지어 놓은 카드 중에서 고르고 배경색도 자유. 설명 중인 부분만 움직임. 전체는 gif·mp4·png·svg로, **부분 하나씩은 따로 움직이는 gif·svg**로 냄(글자나 배경을 빼고 그림만도 가능). 한글은 외곽선으로 그려 어디서나 똑같이 보임. AWS 전용 아님 | [README](plugins/motion-diagram/README.md) · [샘플 도표](plugins/motion-diagram/README.md#미리보기) · [SKILL.md](plugins/motion-diagram/skills/motion-diagram/SKILL.md) |
| [demo-video-recorder](plugins/demo-video-recorder/) | 웹 UI **데모·링크드인 영상**. 스토리 대본을 먼저 쓰고, Playwright로 실시간 녹화하면서 페이지 안 CSS 카메라로 선명하게 확대, UI 이벤트에 앵커한 비트로 타이틀 카드·자막을 입히고, 대기 구간은 배속, 여러 클립을 하이라이트 릴로 묶음. 고객 제안용 **원테이크 워킹 데모**(끊김 없는 한 번의 녹화, 대기 구간 빨리 감기, 목적과 동작 방식을 담은 3줄 자막)도 지원. 직접 찍은 화면 녹화(.mov)에 자막만 넣는 것도 가능. GUI 없는 리눅스에서 Playwright + ffmpeg만 필요. AWS 전용 아님 | [README](plugins/demo-video-recorder/README.md) · [SKILL.md](plugins/demo-video-recorder/skills/recording-demo-videos/SKILL.md) |

**어느 쪽을 쓸까?** 문서·슬라이드·블로그에 넣을 완성된 그림이면 `aws-diagram-design`, draw.io에서 계속 편집할 `.drawio` 파일이 필요하면 `aws-drawio-diagram`. 기존 `.drawio`를 하우스 스타일로 **재작도**하는 것은 `aws-diagram-design`의 `/aws-diagram-design:import-drawio` 가 담당합니다. PPTX 발표자료 자체를 만들 때는 `aws-ppt-master` 를, AWS 기술 블로그 원고를 쓸 때는 `aws-tech-blog-writer` 를, 다 쓴 원고를 게재 전에 검토할 때는 같은 플러그인의 `aws-blog-review` 를 씁니다(다이어그램은 두 다이어그램 스킬을 내부에서 호출). 고객 대상 핸즈온 워크샵 사이트를 만들 때는 `aws-workshop-studio` 를 씁니다. 공식 아이콘 없이 도형과 라벨로 개념·구조·실물을 설명하는 그림(문서·페이지·슬라이드용 `.svg`/`.png`)은 `svg-figure` 를 씁니다. 원리나 작동 과정을 **움직이는 영상**으로 설명할 때는 `concept-motion` 을, 한 화면의 그림을 단계별로 보여 주거나 부분별 gif·svg가 필요할 때는 `motion-diagram` 을 씁니다. 웹 UI 화면을 녹화한 영상은 `demo-video-recorder` 가 맡습니다.

## 설치 (Claude Code)

```
/plugin marketplace add hi-space/hi-aws-skills
/plugin install aws-diagram-design@hi-aws-skills
/plugin install aws-drawio-diagram@hi-aws-skills
/plugin install aws-ppt-master@hi-aws-skills
/plugin install aws-tech-blog-writer@hi-aws-skills
/plugin install aws-workshop-studio@hi-aws-skills
/plugin install concept-motion@hi-aws-skills
/plugin install demo-video-recorder@hi-aws-skills
/plugin install motion-diagram@hi-aws-skills
/plugin install svg-figure@hi-aws-skills
/reload-plugins
```

원본 `aws-diagram-design@aws-diagram-design` 이나 `diagram-design` 플러그인, 원본 `workshop-scaffold@workshop-scaffold-marketplace` 가 켜져 있으면 같은 트리거에 스킬이 경쟁하므로 하나만 남기세요. `concept-motion` 은 원본인 `hyperframes`, `explainer-video` 와, `motion-diagram` 은 `fireworks-tech-graph` 와 요청이 겹칩니다.

## 스킬 단독 설치 (슬래시 커맨드 없이)

```bash
git clone https://github.com/hi-space/hi-aws-skills.git
ln -s "$PWD/hi-aws-skills/plugins/aws-diagram-design/skills/aws-diagram-design" ~/.claude/skills/aws-diagram-design
ln -s "$PWD/hi-aws-skills/plugins/aws-drawio-diagram/skills/aws-drawio-diagram" ~/.claude/skills/aws-drawio-diagram
ln -s "$PWD/hi-aws-skills/plugins/aws-ppt-master/skills/aws-ppt-master" ~/.claude/skills/aws-ppt-master
ln -s "$PWD/hi-aws-skills/plugins/aws-tech-blog-writer/skills/aws-tech-blog-writer" ~/.claude/skills/aws-tech-blog-writer
ln -s "$PWD/hi-aws-skills/plugins/concept-motion/skills/scene-film" ~/.claude/skills/scene-film
ln -s "$PWD/hi-aws-skills/plugins/concept-motion/skills/sim-film" ~/.claude/skills/sim-film
ln -s "$PWD/hi-aws-skills/plugins/concept-motion/skills/explainer-film" ~/.claude/skills/explainer-film
ln -s "$PWD/hi-aws-skills/plugins/demo-video-recorder/skills/recording-demo-videos" ~/.claude/skills/recording-demo-videos
ln -s "$PWD/hi-aws-skills/plugins/motion-diagram/skills/motion-diagram" ~/.claude/skills/motion-diagram
ln -s "$PWD/hi-aws-skills/plugins/svg-figure/skills/svg-figure" ~/.claude/skills/svg-figure
```

`aws-workshop-studio` 는 스킬이 플러그인 루트의 `references/`·`scripts/`·`assets/` 를 참조하고 커맨드·에이전트·훅을 함께 쓰므로 심링크 단독 설치가 아니라 플러그인으로 설치해야 합니다.

## PNG 내보내기 사전 준비

```bash
pip install playwright && playwright install chromium
```

## 출처와 라이선스

`aws-diagram-design` 은 [masangbeom/aws-diagram-design](https://github.com/masangbeom/aws-diagram-design) 1.2.0 (MIT, [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) 기반)을 가져와 Python 생성기와 문서 작성 관례를 더한 것입니다. 라이선스와 서드파티 고지는 각 플러그인 디렉터리의 `LICENSE`, `THIRD_PARTY_LICENSES.md` 를 따릅니다. AWS Architecture Icons 는 [AWS 이용 약관](https://aws.amazon.com/architecture/icons/)에 따라 변형·재채색이 금지됩니다.

`aws-drawio-diagram` 은 [vidanov/aws-architecture-diagram-skill](https://github.com/vidanov/aws-architecture-diagram-skill) (MIT, 커밋 `29c1bab`)을 기반으로, 아이콘 카탈로그를 draw.io 원본(`Sidebar-AWS4.js`, `stencils/aws4.xml`, Apache-2.0)에서 스크립트로 재생성하고 검증 스크립트와 SVG 폴백을 더한 것입니다.

`aws-workshop-studio` 는 [netsgo0319/workshop-scaffold](https://github.com/netsgo0319/workshop-scaffold) 0.2.6 (커밋 `50e370a`, 저장소에 라이선스 파일 없음)을 가져와 플러그인 이름과 설치 경로만 hi-aws-skills 에 맞춘 것입니다. 생성되는 모든 워크샵 페이지에는 원본 출처 표기가 유지됩니다. 변경 내역은 `plugins/aws-workshop-studio/UPSTREAM.md` 를 따릅니다.

`concept-motion` 은 세 프로젝트를 스킬로 옮긴 것입니다. `scene-film` 은 [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) (Apache-2.0, 커밋 `f2bb82f`), `sim-film` 은 [whaleyxbt/claude-motion](https://github.com/whaleyxbt/claude-motion) (MIT, 커밋 `6f80380`), `explainer-film` 은 [doorlessai/explainer-video](https://github.com/doorlessai/explainer-video) (MIT, 커밋 `1dbcafc`)에서 가져왔습니다. 변경 내역은 `plugins/concept-motion/UPSTREAM.md` 를 따릅니다.

`motion-diagram` 은 [yizhiyanhua-ai/fireworks-tech-graph](https://github.com/yizhiyanhua-ai/fireworks-tech-graph) (MIT, 커밋 `8a6972b`)로 만든 도표에서 출발해 카드 배치와 색을 이어받고, 다른 형태와 생성기는 새로 만든 것입니다. 원본 파일은 들어 있지 않습니다. 차이는 `plugins/motion-diagram/UPSTREAM.md` 를 따릅니다.
