"""Extract crossword-candidate answers from a day's articles.

Stdlib-only heuristic extractor (the creator must run anywhere, with no key):
  * Capitalised words occurring mid-sentence, plus ALL-CAPS acronyms, are
    treated as proper-name candidates ("Virat Kohli" -> KOHLI, VIRAT).
  * Each candidate keeps the best headline and body sentence mentioning it;
    the clue writer later turns those sentences into clues. This is also what
    makes the headline-vs-full-article clue distinction possible.
  * Prominence = how much that day's news pushes the entity at a reader:
    headline appearances weigh most, then total mentions / spread across
    articles. The player model and the creator's difficulty control both
    read this score, which is exactly the surface a real reader sees.
"""
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

STOP = set("""
THE AND FOR WITH FROM THIS THAT HAVE HAS WAS WERE ARE WILL QTR SAID SAYS SAY FIRST NEW ONE TWO
BBC NEWS TODAY YESTERDAY TOMORROW MR MRS MISS DR PROF FINALLY ALSO AFTER OVER UNDER MORE MOST
MUCH MANY INTO ABOUT BETWEEN THROUGH DURING BEFORE WHEN WHILE WHERE WHICH WHO WHAT THEIR THERE
THAN THEN THEM THEY THESE THOSE BEEN BEING HAVING CAN COULD SHOULD WOULD MAY MIGHT MUST SHALL WHY HOW
JANUARY FEBRUARY MARCH APRIL MAY JUNE JULY AUGUST SEPTEMBER OCTOBER NOVEMBER DECEMBER
MONDAY TUESDAY WEDNESDAY THURSDAY FRIDAY SATURDAY SUNDAY
END DAY WEEK YEAR TIME PEOPLE WAY WORLD CITY COUNTRY STATE GOVERNMENT
""".split())

# Words that are capitalised at sentence starts but are ordinary vocabulary.
COMMON = set("""
HE SHE IT THEY WE YOU HIS HER THEIR OUR YOUR MY HIM THEM US BUT AND OR IF AS AT BY ON IN OF TO
FOR WITH AFTER BEFORE OVER UNDER AGAIN STILL ALREADY JUST ONLY EVEN ALSO MORE MOST OTHER ANOTHER
FIRST LAST NEXT FINAL EARLY LATE LONG SHORT GOOD GREAT BIG SMALL NEW OLD YOUNG JUNIOR SENIOR
""".split())

MIN_LEN, MAX_LEN = 3, 9


@dataclass
class Candidate:
    answer: str
    topic: str
    headline_hits: int = 0
    mentions: int = 0
    body_mentions: int = 0
    articles: int = 0
    headline_sentence: str = ""
    body_sentence: str = ""
    source_title: str = ""
    source_url: str = ""

    @property
    def prominence(self):
        """0..1: how visible this entity was in the day's news.

        A single headline appearance on the day already makes an entity
        prominent to a headline reader (that is how a news day actually
        reads: most entities feature in exactly one article), so headline
        presence carries the largest share; repeat mentions add the rest.
        """
        p = 0.45 * (1 if self.headline_hits else 0) \
            + 0.25 * min(self.headline_hits, 3) / 3 \
            + 0.20 * min(self.mentions, 4) / 4 \
            + 0.10 * min(self.articles, 2) / 2
        return min(1.0, p)


def _sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", (text or "").strip())
    return [p.strip() for p in parts if p.strip()]


def _mid_sentence_capitalised(text):
    """Capitalised tokens that are NOT the first token of a sentence."""
    out = []
    for sent in _sentences(text):
        toks = re.findall(r"[A-Za-z][A-Za-z'\-]+", sent)
        for i, tok in enumerate(toks):
            if i == 0:
                continue
            clean = tok.strip("'-")
            if clean and clean[0].isupper():
                out.append(clean)
    return out


def _acronyms(text):
    return [t for t in re.findall(r"\b[A-Z]{3,9}\b", text or "")]


def _clean_word(w):
    w = w.replace("'", "").rstrip("-")
    if w.endswith("s") and len(w) > 4 and not w.endswith(("SS", "US", "IS")):
        pass  # keep plural as printed; answers are matched literally
    return w.upper()


def _is_candidate(word):
    if not (MIN_LEN <= len(word) <= MAX_LEN):
        return False
    if not word.isalpha() or word in STOP or word in COMMON:
        return False
    if len(set(word)) == 1:
        return False
    return True


def _best_sentence(sentences, word):
    """Prefer a definitional/reporting sentence mentioning the word, then short."""
    cands = [s for s in sentences if re.search(rf"\b{re.escape(word)}\b", s, re.I)]
    if not cands:
        return ""
    def rank(s):
        definitional = 1 if re.search(r"\b(is|was|are|were|scored|won|beat|released|signed|named|said)\b", s, re.I) else 0
        return (-definitional, len(s))
    return min(cands, key=rank)


def extract_candidates(articles):
    by_answer = {}
    topic_votes = defaultdict(Counter)
    # Vocabulary that also occurs in lowercase somewhere in the day's copy is
    # ordinary English, not a name -- this lets us accept a capitalised
    # headline-initial token ("India clinch...") while rejecting sentence-case
    # openers ("Space drama...").
    lowercase_vocab = set()
    for art in articles:
        for tok in re.findall(r"[A-Za-z]+", f"{art.title} {art.body}"):
            if tok.islower():
                lowercase_vocab.add(tok)
    for art in articles:
        headline_words = set()
        for raw in _mid_sentence_capitalised(art.title) + _acronyms(art.title):
            headline_words.add(_clean_word(raw))
        for i, raw in enumerate(re.findall(r"[A-Z][A-Za-z]+", art.title)):
            if i == 0 and raw.lower() in lowercase_vocab:
                continue
            headline_words.add(raw.upper())
        body_words = Counter()
        for raw in _mid_sentence_capitalised(art.body) + _acronyms(art.body):
            body_words[_clean_word(raw)] += 1
        body_sents = _sentences(art.body)
        # Occurrences anywhere in the body (including sentence-initial, where
        # news copy often puts a name: "Dua Lipa released...") count as body
        # coverage for a discovered candidate.
        all_body_tokens = Counter(t.upper() for t in re.findall(r"[A-Za-z]+", art.body))
        seen_in_article = set()
        for word in headline_words | set(body_words):
            if not _is_candidate(word):
                continue
            topic_votes[word][art.topic] += 1
            c = by_answer.get(word)
            if c is None:
                c = by_answer[word] = Candidate(answer=word, topic=art.topic)
            if word in headline_words:
                c.headline_hits += 1
                if not c.headline_sentence:
                    c.headline_sentence = art.title
                    c.source_title, c.source_url = art.title, art.url
            c.mentions += 1 + body_words.get(word, 0)
            c.body_mentions += all_body_tokens.get(word, 0)
            if word not in seen_in_article:
                c.articles += 1
                seen_in_article.add(word)
            if not c.body_sentence:
                s = _best_sentence(body_sents, word)
                if s:
                    c.body_sentence = s
                    if not c.source_title:
                        c.source_title, c.source_url = art.title, art.url
            if not c.source_title:
                c.source_title, c.source_url = art.title, art.url
            if not c.headline_sentence and word in headline_words:
                c.headline_sentence = art.title
    out = []
    for word, c in by_answer.items():
        c.topic = topic_votes[word].most_common(1)[0][0]
        if c.headline_sentence and not c.body_sentence:
            c.body_sentence = c.headline_sentence
        out.append(c)
    out.sort(key=lambda c: (-c.prominence, -c.mentions, c.answer))
    return out
