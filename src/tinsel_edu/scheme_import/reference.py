"""Check and fill in classes by comparing topics with Tinsel's own curriculum.

Tinsel's NERDC-aligned bundles (``curricula/nerdc``) say which topics are
taught in which class. When a scheme leaves a class out, its topics are
compared with each class's topics (TF-IDF cosine similarity over topic and
concept names and descriptions), and the class is filled in only when one
class is clearly ahead; the admin is told it was a guess. A labelled section
whose topics look much more like another class's is flagged for checking.
Subjects Tinsel has no reference for are left for the admin to choose.

The same similarity finds, for each scheme topic, the closest topic Tinsel
already has content for (``match_topics``), so that content can be reused
instead of generated.
"""

from __future__ import annotations

import math
import re
import tomllib
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from ..class_levels import CLASS_LABELS, infer_class_level
from .labels import subject_key
from .split import (
    CHECK,
    MUST_FIX,
    Issue,
    SchemeSection,
    SchemeSplit,
    check_duplicates,
    section_issues,
)

# A guess is made only when the best class scores at least this much and
# this many times the next best class.
MIN_SCORE = 0.12
MIN_LEAD = 1.25
# A labelled class is questioned when another class scores this many times
# more, and at least MIN_SCORE.
MISMATCH_LEAD = 2.0
MIN_TOPIC_MATCH = 0.30
# Fewer topics than this is too little to guess a class from.
MIN_TOPICS_TO_GUESS = 3

_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "the",
        "and",
        "or",
        "of",
        "to",
        "in",
        "on",
        "for",
        "with",
        "by",
        "from",
        "as",
        "at",
        "is",
        "are",
        "be",
        "it",
        "its",
        "this",
        "that",
        "these",
        "those",
        "their",
        "them",
        "they",
        "into",
        "using",
        "use",
        "how",
        "what",
        "when",
        "which",
        "who",
        "why",
        "simple",
        "basic",
        "introduction",
        "meaning",
        "more",
        "further",
        "other",
        "some",
        "such",
        "than",
        "then",
        "there",
        "two",
        "one",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
        "ten",
        "first",
        "second",
        "third",
        "term",
        "week",
        "weeks",
        "example",
        "examples",
        "problems",
        "problem",
        "including",
        "include",
        "types",
        "type",
        "kinds",
        "kind",
        "work",
        "working",
        "find",
        "finding",
        "solving",
        "solve",
        "revision",
        "word",
        "words",
    }
)


def _stem(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith("es") and word[-3] in "sxz":
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


# Short forms schemes use, written out as Tinsel's topics write them.
_ABBREVIATIONS = {
    "hcf": "hcf highest common factor",
    "gcf": "hcf highest common factor",
    "lcm": "lcm lowest common multiple",
    "bodmas": "bodmas order of operations",
    "sd": "standard deviation",
}


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z]+", text.lower())
    words = " ".join(_ABBREVIATIONS.get(word, word) for word in words).split()
    return [_stem(word) for word in words if len(word) > 2 and word not in _STOPWORDS]


@dataclass(frozen=True)
class ReferenceTopic:
    topic_id: str
    name: str
    class_level: str
    subject_key: str
    text: str


class ClassReference:
    """Topics Tinsel already has, by subject and class."""

    def __init__(self, topics: Iterable[ReferenceTopic]) -> None:
        self.topics = list(topics)
        by_subject_class: dict[tuple[str, str], Counter[str]] = {}
        document_frequency: Counter[str] = Counter()
        topic_counts = []

        for topic in self.topics:
            counts = Counter(tokens(topic.text))
            topic_counts.append(counts)
            key = (topic.subject_key, topic.class_level)
            by_subject_class.setdefault(key, Counter()).update(counts)

        # IDF over topics, so words every class uses ("number") count less
        # than words only one class uses ("logarithm").
        for counts in topic_counts:
            document_frequency.update(counts.keys())

        total = max(len(topic_counts), 1)
        self._idf = {
            word: math.log((1 + total) / (1 + frequency)) + 1
            for word, frequency in document_frequency.items()
        }
        self._class_vectors = {
            key: self._vector(counts) for key, counts in by_subject_class.items()
        }
        self._topic_vectors = [self._vector(counts) for counts in topic_counts]

    @property
    def subjects(self) -> set[str]:
        return {topic.subject_key for topic in self.topics}

    def _vector(self, counts: Counter[str]) -> dict[str, float]:
        vector = {
            word: (1 + math.log(count)) * self._idf.get(word, 0.0)
            for word, count in counts.items()
            if word in self._idf
        }
        norm = math.sqrt(sum(value * value for value in vector.values()))
        return {word: value / norm for word, value in vector.items()} if norm else {}

    @staticmethod
    def _cosine(left: dict[str, float], right: dict[str, float]) -> float:
        if len(left) > len(right):
            left, right = right, left
        return sum(value * right.get(word, 0.0) for word, value in left.items())

    def class_scores(self, subject_key: str, text: str) -> dict[str, float]:
        vector = self._vector(Counter(tokens(text)))
        return {
            level: self._cosine(vector, self._class_vectors[(subject_key, level)])
            for level in CLASS_LABELS
            if (subject_key, level) in self._class_vectors
        }

    def best_topic(
        self, subject_key: str, class_level: str, text: str
    ) -> tuple[ReferenceTopic, float] | None:
        vector = self._vector(Counter(tokens(text)))
        best: tuple[ReferenceTopic, float] | None = None

        for topic, topic_vector in zip(self.topics, self._topic_vectors, strict=True):
            if topic.subject_key != subject_key or topic.class_level != class_level:
                continue

            score = self._cosine(vector, topic_vector)

            if best is None or score > best[1]:
                best = (topic, score)

        return best


def load_reference(curricula_root: Path) -> ClassReference:
    """Read topic names and descriptions from every bundle under a folder.

    Only names and descriptions are read (not questions), so this is fast.
    """

    topics: list[ReferenceTopic] = []

    for bundle_file in sorted(curricula_root.glob("**/curriculum.toml")):
        bundle = tomllib.loads(bundle_file.read_text(encoding="utf-8"))
        subjects = {}

        for subject in bundle.get("subjects", []):
            level = subject.get("class_level") or infer_class_level(subject["id"])
            subjects[subject["id"]] = (subject.get("field", ""), level)

        for topic_file in sorted((bundle_file.parent / "topics").glob("*.toml")):
            data = tomllib.loads(topic_file.read_text(encoding="utf-8"))
            topic = data.get("topic", {})
            field, level = subjects.get(topic.get("subject", ""), ("", ""))

            if not field or level not in CLASS_LABELS:
                continue

            parts = [topic.get("name", ""), topic.get("description", "")]

            for concept in data.get("concepts", []):
                parts += [concept.get("name", ""), concept.get("description", "")]

            topics.append(
                ReferenceTopic(
                    topic_id=topic.get("id", topic_file.stem),
                    name=topic.get("name", ""),
                    class_level=level,
                    subject_key=field,
                    text=" ".join(parts),
                )
            )

    return ClassReference(topics)


def _section_text(sections: Iterable[SchemeSection]) -> str:
    return " ".join(
        " ".join([topic.title, *topic.details])
        for section in sections
        for topic in section.topics
    )


def _subject_key(section: SchemeSection) -> str:
    return subject_key(section.subject) if section.subject else ""


def _guess(
    reference: ClassReference, subject_key: str, text: str
) -> tuple[str, float, float] | None:
    scores = reference.class_scores(subject_key, text)

    if not scores:
        return None

    ranked = sorted(scores.items(), key=lambda item: -item[1])
    best_level, best = ranked[0]
    second = ranked[1][1] if len(ranked) > 1 else 0.0

    if best < MIN_SCORE or best < MIN_LEAD * second:
        return None

    return best_level, best, second


def check_classes(split: SchemeSplit, reference: ClassReference | None) -> SchemeSplit:
    """Fill in missing classes where the reference makes it clear, then work
    out every section's issues (``review``). Changes ``split`` in place and
    returns it."""

    sections = split.sections
    groups: dict[tuple[int, str], list[int]] = {}

    for index, section in enumerate(sections):
        if not section.class_level:
            groups.setdefault((section.block, section.subject), []).append(index)

    for (_, subject), indexes in groups.items():
        members = [sections[index] for index in indexes]
        key = _subject_key(members[0])
        guess = None

        topic_count = sum(len(section.topics) for section in members)

        if (
            reference is not None
            and key in reference.subjects
            and topic_count >= MIN_TOPICS_TO_GUESS
        ):
            guess = _guess(reference, key, _section_text(members))

        if guess is not None:
            level = guess[0]
            note = (
                f"The scheme doesn't say which class this is. Its topics "
                f"match Tinsel's {CLASS_LABELS[level]} {subject or 'work'} "
                "best, so Tinsel guessed that."
            )

            for section in members:
                section.class_level = level
                section.class_source = "guessed"
                section.class_note = note
        else:
            reason = (
                "Tinsel has no reference for this subject yet"
                if reference is None or key not in reference.subjects
                else "it has too few topics to tell"
                if topic_count < MIN_TOPICS_TO_GUESS
                else "its topics don't clearly match one class"
            )

            for section in members:
                section.class_source = "missing"
                section.class_note = (
                    f"The scheme doesn't say which class this is, and {reason}."
                )

    return review(split, reference)


def review(split: SchemeSplit, reference: ClassReference | None) -> SchemeSplit:
    """Recompute the issues of every section from its current state.

    Issues about the whole document (``section`` is None) are kept. Run after
    any change, such as a school admin's corrections.
    """

    sections = split.sections
    issues = [issue for issue in split.issues if issue.section is None]
    unsure: dict[tuple[int, str, str], list[int]] = {}

    for index, section in enumerate(sections):
        if section.class_source in ("missing", "guessed") or not section.class_level:
            source = section.class_source if section.class_level else "missing"
            key = (section.block, section.subject, source)
            unsure.setdefault(key, []).append(index)

    for (_, subject, source), indexes in unsure.items():
        first = sections[indexes[0]]
        note = first.class_note or "The scheme doesn't say which class this is."

        if source == "guessed":
            issues.append(
                Issue(
                    CHECK,
                    "class_guessed",
                    f"{first.label} (from line {first.line}): {note} Check it.",
                    indexes[0],
                    first.line,
                )
            )
        else:
            issues.append(
                Issue(
                    MUST_FIX,
                    "no_class",
                    f"{subject or 'The topics'} from line {first.line}: {note} "
                    "Choose the class.",
                    indexes[0],
                    first.line,
                )
            )

    if reference is not None:
        issues.extend(_question_labels(sections, reference))

    issues.extend(section_issues(sections))
    issues.extend(check_duplicates(sections))
    split.issues = issues
    return split


def _question_labels(
    sections: list[SchemeSection], reference: ClassReference
) -> list[Issue]:
    """Labelled classes whose topics look much more like another class."""

    issues: list[Issue] = []
    groups: dict[tuple[str, str], list[int]] = {}

    for index, section in enumerate(sections):
        if section.class_source == "label":
            key = (section.class_level, section.subject)
            groups.setdefault(key, []).append(index)

    for (level, subject), indexes in groups.items():
        members = [sections[index] for index in indexes]
        key = _subject_key(members[0])

        if key not in reference.subjects:
            continue

        scores = reference.class_scores(key, _section_text(members))

        if not scores:
            continue

        best_level = max(scores, key=lambda item: scores[item])
        best = scores[best_level]

        if (
            best_level != level
            and best >= MIN_SCORE
            and best >= MISMATCH_LEAD * scores.get(level, 0.0)
        ):
            issues.append(
                Issue(
                    CHECK,
                    "class_mismatch",
                    f"{CLASS_LABELS[level]} {subject}: these topics look more "
                    f"like Tinsel's {CLASS_LABELS[best_level]} work. Check the "
                    "class label is right.",
                    indexes[0],
                    members[0].line,
                )
            )

    return issues


@dataclass(frozen=True)
class TopicMatch:
    section: int
    topic: int
    reference: ReferenceTopic
    score: float


def match_topics(split: SchemeSplit, reference: ClassReference) -> list[TopicMatch]:
    """For each scheme topic, Tinsel's closest topic in the same class and
    subject, when the match is strong enough to reuse its content."""

    matches = []

    for section_index, section in enumerate(split.sections):
        key = _subject_key(section)

        if not section.class_level or key not in reference.subjects:
            continue

        for topic_index, topic in enumerate(section.topics):
            text = " ".join([topic.title, *topic.details])
            best = reference.best_topic(key, section.class_level, text)

            if best is not None and best[1] >= MIN_TOPIC_MATCH:
                matches.append(TopicMatch(section_index, topic_index, *best))

    return matches
