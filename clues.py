"""Clue writing.

Default writer is deterministic and template-based so the whole loop reruns
identically with no API key: take the sentence that reports the answer,
blank the answer out, and that is the clue. Two registers exist on purpose:

  * detail="headline" -- clue built from the headline. A reader who only saw
    headlines can answer it.
  * detail="full"     -- clue built from a body sentence carrying extra
    article-only detail (a place, a score fragment, a supporting fact).
    Only a reader of the full article reliably gets it.

That distinction is the creator's main difficulty dial after word choice,
and the player model reacts to it exactly as the brief describes
(expert persona reads full articles; the others read headlines only).

If OPENAI_API_KEY is set, an OpenAI-compatible model may rewrite the blanked
sentence into a descriptive clue; any answer leak or failure falls back to
the template clue. The rewrite is opt-in because it is non-deterministic,
costs money and cannot run in an offline review environment -- see
ONE_PAGE.md ("what we rejected").
"""
import json
import os
import re
import urllib.request


_ASCII = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
          "\u2013": "-", "\u2014": "-", "\u2026": "..."}


def _blank(sentence, answer):
    for src, dst in _ASCII.items():
        sentence = sentence.replace(src, dst)
    pattern = re.compile(rf"\b{re.escape(answer)}(?:'s)?\b", re.I)
    clue = pattern.sub("______", sentence)
    clue = re.sub(r"\s+", " ", clue).strip()
    clue = re.sub(r"\s+([,.;:!?])", r"\1", clue)
    if clue:
        clue = clue[0].upper() + clue[1:]
    return clue


def _llm_rewrite(sentence, answer, detail):
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not key:
        return None
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    prompt = (
        "Write one crossword clue (no answer, no blank underscores) for the "
        f"answer {answer} using only this news sentence: {sentence}. "
        "Keep it under 70 characters. Reply with the clue only."
    )
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.4,
    }).encode()
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions", data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read())
        clue = data["choices"][0]["message"]["content"].strip().strip('"')
    except Exception:
        return None
    if not clue or answer.lower() in clue.lower() or len(clue) > 95:
        return None
    return clue


def _scrub_answer_substrings(clue, answer):
    """Guarantee the official checker's clue rule: the answer, as a substring
    of the clue's letters-only text, must not appear. Blanking the exact word
    is not enough (INDIA hides in "Indian", DUA in "individual"), so any
    other word containing the answer as a substring is blanked too.
    """
    needle = answer.lower()
    if needle not in re.sub(r"[^a-z]", "", clue.lower()):
        return clue
    out = []
    for tok in clue.split(" "):
        letters = re.sub(r"[^a-z]", "", tok.lower())
        out.append("______" if needle in letters and tok != "______" else tok)
    return " ".join(out)


def make_clue(candidate, detail):
    sentence = candidate.headline_sentence if detail == "headline" else candidate.body_sentence
    if not sentence:
        sentence = candidate.body_sentence or candidate.headline_sentence or candidate.source_title
    clue = _blank(sentence, candidate.answer)
    if len(clue) > 95:  # keep clues punchy: cut at the last clause boundary
        cut = clue[:92].rsplit(",", 1)[0]
        clue = (cut if len(cut) > 35 else clue[:92]).rstrip()
    rewrite = _llm_rewrite(sentence, candidate.answer, detail) if os.environ.get("OPENAI_API_KEY") else None
    return _scrub_answer_substrings(rewrite or clue, candidate.answer)
