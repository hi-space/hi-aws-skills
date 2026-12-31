<!-- ppt-master-schema: spec-lock/v1 -->
# Execution Lock

## canvas
- viewBox: 0 0 1280 720
- format: PPT 16:9

## communication
- primary_language: ko-KR
- audience: Lambda를 쓰기 시작한 개발자
- objective: event가 함수에 도착하는 방법과 실행 환경의 동작을 그림으로 이해하게 한다
- core_message: 호출 방식과 실행 환경의 동작을 알면 재시도, 중복, 비용을 설계할 수 있다
- consumption_mode: presentation

## mode
- mode: instructional

## visual_style
- visual_style: custom
- visual_style_behavior: references/explain-by-drawing.md를 따른다. 검은 바탕에 흰 선과 글을 바로 놓고, 주황색 하나는 그 쪽에서 설명하는 대상에만 쓴다.

## colors
- bg: #000000
- primary: #FFFFFF
- accent: #FF9900
- text: #FFFFFF
- secondary_text: #C4C4C4
- divider: #6E6E6E

## typography
- font_family: Amazon Ember, Noto Sans KR
- title_family: Amazon Ember, Noto Sans KR
- body_family: Amazon Ember, Noto Sans KR
- code_family: Amazon Ember Mono, Noto Sans KR
- cover: 60
- title: 50
- subtitle: 26
- label: 22
- body: 20
- code: 20

## icons
- library: tabler-outline
- stroke_width: 1.5
- inventory: aws/dynamodb, aws/lambda, aws/s3, tabler-outline/camera, tabler-outline/device-desktop, tabler-outline/folder, tabler-outline/id, tabler-outline/inbox, tabler-outline/key, tabler-outline/lambda, tabler-outline/player-play, tabler-outline/puzzle, tabler-outline/variable, tabler-outline/x

## page_rhythm
- P01: anchor
- P02: dense
- P03: dense
- P04: dense
- P05: breathing
- P06: dense
- P07: dense
- P08: breathing

## images
- scene_cover: images/scene_cover.jpg | source=user | crop=adaptive
- scene_wide: images/scene_wide.jpg | source=user | crop=adaptive

## pptx_structure
- mode: flat

## forbidden
- `mask`, `<style>`, `class`, external CSS, `<foreignObject>`, `textPath`, `@font-face`, `<animate*>`, `<set>`, `<script>` / event attributes, `<iframe>`
- HTML named entities in text; write typography as raw Unicode and escape XML reserved characters
