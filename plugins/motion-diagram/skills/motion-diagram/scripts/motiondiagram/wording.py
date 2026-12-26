"""Do the words on the picture say plainly what happens? The rules stand in SKILL.md, under "Write the words".

Each function returns what is wrong with some words, in a few words of its own. All of it is a warning, because
only the author knows whether 심장 is a figure of speech or the organ the diagram is about.
"""
from __future__ import annotations

import re

ENDS = re.compile(r"[가-힣]*(?:다|요|까|죠)$")
NOUNS = re.compile(r"(?:람다|판다|소다|바다|캐나다|개요|수요|필요|소요|중요|주요|동요)$")               # they end like a sentence and are none

FIGURES = re.compile("|".join((
    r"(?<![가-힣])마치(?=\s)", "처럼", "듯이", "(?<!그럴)듯한", "비유하", "버[티텨팁틴]", "두뇌", "심장", "열쇠", "나침반", "등불", "항해", "무대", "톱니바퀴", "퍼즐",
    "징검다리", "다리 역할", "발판", "지렛대", "밑거름", "뼈대", "씨앗", "이정표", "청사진", "빙산", "날개를 [다단달]", "문을 [여연열]", "길을 [여연열]", "(?<!고객 )(?<!사용자 )여정",
    "마법", "요령", "(?:한|두|세|네|다음|이번|매) 바퀴", "바퀴마다", "머릿속", "손발", "눈을 뜨",
    r"\bas if\b", r"\blike an? ", r"\bthink of\b", r"\bimagine\b", r"\bbrain\b", r"\bheart of\b", r"\bbackbone\b", r"(?<!customer )(?<!user )\bjourney\b", r"\bmagic\b", r"\bunlocks?\b",
    r"\bheavy lifting\b", r"\bunder the hood\b", r"\bsecret sauce\b", r"\bsupercharge\w*")), re.I)

TRANSLATED = (
    (re.compile("에 의(?:해|한|하여)|[을를] 통(?:해|하여|한)"), "let the one who does it be the subject"),
    (re.compile("으?로부터"), "write 에서 or 에게서, or let the sender be the subject"),
    (re.compile("가능(?:하게|케) [하합해했한]|할 수 있게 [되됩된]"), "write 할 수 있습니다"),
    (re.compile("되어[지집진졌질]|(?:보여|쓰여|잊혀|읽혀|나뉘어|불리워|불려|짜여|담겨|모여|놓여|닫혀|열려|잡혀|묶여)[지집진졌질]"), "one passive is enough, or none"),
    (re.compile("(?:가지고|갖고|지니고) 있"), "write 이 있습니다"),
    (re.compile("라고 (?:할|볼|말할) 수 있"), "say it, or leave it out"),
    (re.compile(r"(?<![가-힣])(?:이는|이를)(?=\s)"), "repeat the noun"),
    (re.compile("[이가] 아니라|뿐(?:만)? 아니라"), "say only what is the case"),
    (re.compile("함?에 있어서|함에 있어"), "write 할 때 or 에서"),
    (re.compile("필요로 [하합해했한]"), "write 이 필요합니다"),
    (re.compile("에도 불구하고"), "write 인데도 or 해도"),
    (re.compile("함으로써"), "write 해서"),
)
POINTS = re.compile("(?<![가-힣])(?:이쪽|저쪽|그쪽|여기|거기|저기|이것|그것|저것|이거|그거)")


def sentence(words: str) -> list[str]:
    """Anything that can be read: a caption, a name, words in a scene."""
    found = [f"{hit[0].strip().lower()!r} in {words!r} is a figure of speech, unless it is meant literally here; say what the part does" for hit in [FIGURES.search(words)] if hit]
    found += [f"{hit[0]!r} in {words!r} reads like a translation; {advice}" for pattern, advice in TRANSLATED for hit in [pattern.search(words)] if hit]
    return found + [f"{hit[0]!r} in {words!r} only points somewhere; name the thing itself" for hit in [POINTS.search(words)] if hit]


def name(words: str, instead: str = "name the thing or the action with a noun, such as 문서 검색 or 원문을 질문 아래에 추가") -> list[str]:
    """A name, a line on a card, a label, a subtitle: a noun or a phrase that ends in one."""
    last = ENDS.search(words.rstrip(" .!?"))
    return ([f"{words!r} is a sentence; {instead}"] if last and not NOUNS.search(last[0]) else []) + sentence(words)


def title(words: str) -> list[str]:
    """The subject of the diagram and what is shown of it, as one noun phrase."""
    instead = 'name the subject and what is shown of it, such as "AI 에이전트의 도구 사용 과정"'
    found = name(words, instead)
    if re.search("[.!?。]$", words) and not any("is a sentence" in one for one in found):
        found.insert(0, f"{words!r} ends like a sentence or a question; {instead}")
    if re.search("[,，、]", words):
        found.insert(0, f"{words!r} has a comma; a title has one subject, and the rest belongs into the subtitle")
    return found
