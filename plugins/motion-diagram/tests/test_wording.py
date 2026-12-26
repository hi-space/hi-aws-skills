"""The words on the picture: a title names the subject, and every sentence says literally what a part does."""
import pytest

from motiondiagram import checks, parts as p, scene, wording
from motiondiagram.spec import PLAN, build

pytestmark = pytest.mark.draws


@scene(seconds=3, still=2, size=(320, 160))
def bar(c):
    return p.rect(60, 50, 160 + 40 * c.swing(), 60, p.MINT, 8)


def said(scene=bar, name="검색", line="문서 조각을 검색", label="요청", **more):
    """What the check says about the words of a small diagram."""
    cards = [dict(id="ask", name="질문", scene=bar), dict(id="find", name=name, line=line, scene=scene)]
    steps = [dict(light="ask", say="사용자가 질문을 입력합니다"), dict(light="find", say=more.pop("say", "검색기가 문서를 조회합니다")), dict(light="all", say="결과를 출력합니다")]
    given = dict(id="words", title="문서 검색 과정", zones=[dict(name=more.pop("zone", "질문 처리"), cards=cards)], connectors=[dict(source="ask", target="find", label=label)], steps=steps)
    return "\n".join(str(one) for one in checks.findings(build({**given, **more}, dict.fromkeys(PLAN, "x")), motion=False))


@pytest.mark.parametrize("title", [
    "AI 에이전트의 도구 사용 과정", "RAG 적용 전후의 답변 비교", "LLM 도구 호출의 요청과 실행 순서", "로봇의 Sim-to-Real 학습 과정", "시스템 개요", "전력 수요", "AWS Lambda 람다",
    "Tool use of an AI agent", "캐시 적용 전후 응답 시간 비교 (예시)"])
def test_a_title_that_names_the_subject_passes(title):
    assert wording.title(title) == [] and said(title=title) == ""


@pytest.mark.parametrize("title, why", [
    ("AI 에이전트는 모르는 것을 도구로 확인하며 일한다", "is a sentence"), ("RAG는 답하기 전에 문서부터 찾아 읽어요", "is a sentence"), ("왜 답이 맞을까", "is a sentence"),
    ("LLM은 요청만 쓰고, 실행은 프로그램이 한다", "has a comma"), ("요청은 LLM, 실행은 프로그램", "has a comma"), ("왜 RAG인가?", "ends like a sentence"), ("Search first!", "ends like a sentence")])
def test_a_title_that_is_a_sentence_or_a_slogan_is_found(title, why):
    found = said(title=title)
    assert found.startswith("warning title: ") and why in found and title in found


def test_names_labels_and_lines_are_no_sentences_either():
    for given, where in ((dict(name="문서를 찾는다"), "card find"), (dict(line="질문과 가까운 조각을 고른다"), "card find"), (dict(label="끝에 붙인다"), "connector ask-to-find"),
                         (dict(zone="질문만 줘요"), "zone zone-1"), (dict(subtitle="두 세계에서 로봇을 움직인다"), "subtitle")):
        assert f"warning {where}: " in said(**given) and "is a sentence" in said(**given), given
    assert said(subtitle="에이전트 루프(Agent Loop): 판단, 도구 호출, 결과 추가를 반복하는 구조") == ""         # a list may have commas there


@pytest.mark.parametrize("words, why", [
    ("벡터 저장소는 도서관처럼 문서를 보관합니다", "'처럼'"), ("LLM은 마치 사람과 같이 판단합니다", "'마치'"), ("정책이 살아 있는 듯이 움직입니다", "'듯이'"),
    ("여러 조건을 학습한 정책이 현장에서 버팁니다", "'버팁'"), ("LLM은 에이전트의 두뇌입니다", "'두뇌'"), ("검색이 정답의 열쇠입니다", "'열쇠'"), ("한 바퀴마다 비용이 늘어납니다", "'한 바퀴'"),
    ("한 조건에만 맞는 요령은 통하지 않습니다", "'요령'"), ("게이트웨이는 두 서비스의 다리 역할을 합니다", "'다리 역할'"), ("Think of it as a library", "'think of'"), ("The LLM is the brain of the agent", "'brain'")])
def test_figures_of_speech_are_found(words, why):
    found = said(say=words)
    assert "warning step 2: " in found and why in found and "say what the part does" in found


@pytest.mark.parametrize("words, why", [
    ("요청은 게이트웨이에 의해 전달됩니다", "'에 의해'"), ("API를 통해 결과를 받습니다", "'를 통해'"), ("사용자로부터 질문을 받습니다", "'로부터'"), ("캐시는 빠른 응답을 가능하게 합니다", "'가능하게 합'"),
    ("문서가 세 조각으로 나뉘어집니다", "'나뉘어집'"), ("모델은 여덟 개의 헤드를 가지고 있습니다", "'가지고 있'"), ("결과를 저장합니다. 이는 다음 요청에 쓰입니다", "'이는'"), ("검색이 핵심이라고 볼 수 있습니다", "'라고 볼 수 있'"),
    ("단어가 아니라 의미로 검색합니다", "'가 아니라'"), ("속도뿐만 아니라 비용도 줄어듭니다", "'뿐만 아니라'"), ("검색을 함에 있어서 순서가 중요합니다", "'함에 있어서'"), ("추가 메모리를 필요로 합니다", "'필요로 합'")])
def test_wording_that_reads_like_a_translation_is_found(words, why):
    found = said(say=words)
    assert "warning step 2: " in found and why in found and "reads like a translation" in found


@pytest.mark.parametrize("words", ["원문을 잘못 찾으면 이쪽도 틀립니다", "반복은 여기서 끝납니다", "LLM은 이것만 보고 판단합니다"])
def test_words_that_point_somewhere_are_found(words):
    assert "name the thing itself" in said(say=words)


@pytest.mark.parametrize("words", [
    "같은 LLM이 원문에 적힌 값으로 답합니다", "값이 캐시에 있어 바로 응답합니다", "로봇 다리의 관절 각도를 출력합니다", "바퀴의 회전 속도를 측정합니다", "단어가 달라도 의미가 비슷하면 거리가 가깝습니다",
    "LLM은 도구를 직접 실행하지 않습니다", "프로그램이 두 값을 더합니다. 이때의 결과를 저장합니다", "여러 기기가 동시에 접속합니다", "이전 결과와 이번 결과를 비교합니다", "The program runs the tool and adds its result"])
def test_plain_words_pass(words):
    assert said(say=words) == ""


def test_words_inside_a_scene_and_on_the_ground_are_read_too():
    @scene(seconds=3, still=2, size=(320, 160))
    def compares(c):
        return p.text(160, 80, "사람처럼 판단") if c.words else p.tick(160, 80)
    assert "warning card find: '처럼' in '사람처럼 판단'" in said(compares)
    given = [dict(id="ask", name="질문", at=(500, 330), width=160, shape="open", words="below", scene=bar)]
    made = build(dict(id="placed", title="검색 과정", canvas=(1000, 640), cards=given, ground=lambda g: p.text(200, 200, "여기서 시작", 18, g.ink),
                      steps=[dict(light="ask", say="질문을 입력합니다"), dict(light="all", say="답변을 출력합니다")]), dict.fromkeys(PLAN, "x"))
    assert "warning ground: '여기'" in "\n".join(map(str, checks.findings(made, motion=False)))
