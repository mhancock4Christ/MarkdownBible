"""Parsing and lookup helpers for Strong's markers in tagged KJV verse text."""

from __future__ import annotations

import re
import sqlite3
from collections import Counter, defaultdict

STRONGS_MARKER_RE = re.compile(r"\{([HG]\d+)\}")
STRONGS_WORD_RE = re.compile(
    r"[^\W\d_]+(?:['’][^\W\d_]+)*\{([HG]\d+)\}",
    re.IGNORECASE | re.UNICODE,
)
WORD_RE = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*", re.UNICODE)
DISPLAY_MARKERS = str.maketrans("", "", "¶‹›[]")
CODE_RE = re.compile(r"^([HG])(\d+)$", re.IGNORECASE)


def normalize_strongs_code(value: str) -> str | None:
    """Normalize an H/G identifier to the database's unpadded form."""
    match = CODE_RE.fullmatch(str(value or "").strip())
    if not match:
        return None
    language, digits = match.groups()
    number = int(digits)
    if number <= 0:
        return None
    return f"{language.upper()}{number}"


def parse_strongs_markers(text: str) -> tuple[str, list[dict]]:
    """Strip lexical markers and return each code's English-word index.

    Index ``-1`` represents an untranslated source token at the start of the
    verse; such a code must not be falsely attached to the first KJV word.
    Morphology markers are not present in the generated DB and are not parsed.
    """
    source = str(text or "")
    output: list[str] = []
    annotations: dict[int, list[str]] = defaultdict(list)
    position = 0

    for marker in STRONGS_MARKER_RE.finditer(source):
        output.append(source[position : marker.start()])
        code = normalize_strongs_code(marker.group(1))
        if code:
            prefix = "".join(output).translate(DISPLAY_MARKERS)
            word_index = len(WORD_RE.findall(prefix)) - 1
            if code not in annotations[word_index]:
                annotations[word_index].append(code)
        position = marker.end()

    output.append(source[position:])
    plain = "".join(output)
    return plain, [
        {"word_index": word_index, "codes": codes}
        for word_index, codes in sorted(annotations.items())
    ]


def strong_spans_for_text(annotations: list[dict], visible_text: str) -> list[dict]:
    """Translate word-index annotations into offsets in the supplied text."""
    words = list(WORD_RE.finditer(str(visible_text or "")))
    spans = []
    for annotation in annotations:
        word_index = int(annotation.get("word_index", -1))
        if word_index < 0:
            start = end = 0
        elif word_index >= len(words):
            continue
        else:
            start = words[word_index].start()
            end = words[word_index].end()
        spans.append({"start": start, "end": end, "codes": list(annotation.get("codes", []))})
    return spans


def lexicon_entries(connection: sqlite3.Connection, codes: list[str]) -> dict[str, dict]:
    """Resolve requested identifiers, preferring populated rows for duplicates."""
    normalized = list(dict.fromkeys(code for value in codes if (code := normalize_strongs_code(value))))
    if not normalized:
        return {}
    placeholders = ",".join("?" for _ in normalized)
    rows = connection.execute(
        f"""
        WITH ranked AS (
            SELECT number, lemma, xlit, pronounce, description,
                   ROW_NUMBER() OVER (
                       PARTITION BY number
                       ORDER BY CASE WHEN COALESCE(lemma, '') <> '' THEN 1 ELSE 0 END DESC
                   ) AS row_rank
            FROM lexicon.strongs
            WHERE number IN ({placeholders})
        )
        SELECT number, lemma, xlit, pronounce, description
        FROM ranked
        WHERE row_rank = 1
        """,
        normalized,
    ).fetchall()
    return {str(row["number"]): dict(row) for row in rows}


def strongs_usages(connection: sqlite3.Connection, code: str, book_names: dict[int, str]) -> dict | None:
    """Return a Strong's entry, all tagged verse uses, and translation counts."""
    number = normalize_strongs_code(code)
    if not number:
        return None
    entry = lexicon_entries(connection, [number]).get(number)
    if entry is None:
        return None

    marker = "{" + number + "}"
    rows = connection.execute(
        """
        SELECT id, book, chapter, verse, text
        FROM verses
        WHERE instr(text, ?) > 0
        ORDER BY id
        """,
        (marker,),
    ).fetchall()

    usages = []
    translated_words: Counter[str] = Counter()
    total_occurrences = 0
    for row in rows:
        plain, annotations = parse_strongs_markers(row["text"])
        words = [match.group() for match in WORD_RE.finditer(plain.translate(DISPLAY_MARKERS))]
        matched_words = []
        for annotation in annotations:
            if number not in annotation["codes"]:
                continue
            total_occurrences += 1
            word_index = int(annotation["word_index"])
            surface = words[word_index] if 0 <= word_index < len(words) else ""
            if surface:
                matched_words.append(surface)
                translated_words[surface] += 1

        reference = f"{book_names.get(int(row['book']), row['book'])} {int(row['chapter'])}:{int(row['verse'])}"
        usages.append({
            "reference": reference,
            "book": int(row["book"]),
            "chapter": int(row["chapter"]),
            "verse": int(row["verse"]),
            "words": matched_words,
            "count": len(matched_words),
            "text": plain.translate(DISPLAY_MARKERS),
            "raw_text": str(row["text"] or ""),
        })

    return {
        **entry,
        "number": number,
        "usage_count": total_occurrences,
        "translated_word_count": sum(translated_words.values()),
        "unique_translations": len(translated_words),
        "translated_words": [
            {"word": word, "count": count}
            for word, count in sorted(translated_words.items(), key=lambda item: (-item[1], item[0].casefold()))
        ],
        "usages": usages,
    }


def strongs_for_english_words(connection: sqlite3.Connection, words: list[str]) -> dict[str, list[dict]]:
    """Find exact KJV surface-word translations for the requested headwords."""
    wanted = {str(word).strip().casefold() for word in words if str(word).strip()}
    result: dict[str, Counter[str]] = {word: Counter() for word in wanted}
    if not wanted:
        return {}

    for (text,) in connection.execute("SELECT text FROM verses"):
        for match in STRONGS_WORD_RE.finditer(str(text or "")):
            surface = match.group(0).rsplit("{", 1)[0].casefold()
            if surface in wanted:
                code = normalize_strongs_code(match.group(1))
                if code:
                    result[surface][code] += 1

    return {
        word: [
            {"number": code, "count": count}
            for code, count in sorted(counts.items(), key=lambda item: item[0])
        ]
        for word, counts in result.items()
        if counts
    }


def strongs_details_for_english_words(
    connection: sqlite3.Connection,
    words: list[str],
    dictionary_path,
    book_names: dict[int, str],
    limit: int = 20,
    offset: int = 0,
) -> dict[str, dict]:
    """Return lazy Strong's details, inflected forms, and verse usages for headwords."""
    if not 1 <= limit <= 100:
        raise ValueError("Page size must be between 1 and 100.")
    if offset < 0:
        raise ValueError("Result offset cannot be negative.")

    wanted = {str(word).strip().casefold() for word in words if str(word).strip()}
    if not wanted:
        return {}

    forms_by_word: dict[str, set[str]] = {word: {word} for word in wanted}
    dictionary_file = __import__("pathlib").Path(dictionary_path)
    if dictionary_file.is_file():
        with sqlite3.connect(dictionary_file) as dictionary_connection:
            for word in wanted:
                rows = dictionary_connection.execute(
                    "SELECT form FROM lemmas WHERE root = ? COLLATE NOCASE",
                    (word,),
                ).fetchall()
                for (form,) in rows:
                    if form:
                        forms_by_word[word].add(str(form).casefold())

    result: dict[str, dict] = {}
    for word in sorted(wanted):
        forms = forms_by_word[word]
        strong_counts: Counter[str] = Counter()
        usages: list[dict] = []

        rows = connection.execute(
            "SELECT id, book, chapter, verse, text FROM verses ORDER BY id"
        ).fetchall()
        for row in rows:
            plain, annotations = parse_strongs_markers(row["text"])
            words_in_verse = [match.group() for match in WORD_RE.finditer(plain.translate(DISPLAY_MARKERS))]
            matched_words: list[str] = []
            matched_codes: list[str] = []

            for annotation in annotations:
                word_index = int(annotation["word_index"])
                surface = words_in_verse[word_index] if 0 <= word_index < len(words_in_verse) else ""
                normalized_surface = surface.casefold()
                if normalized_surface not in forms:
                    continue
                matched_words.append(surface)
                for code in annotation["codes"]:
                    normalized_code = normalize_strongs_code(code)
                    if normalized_code:
                        matched_codes.append(normalized_code)
                        strong_counts[normalized_code] += 1

            if matched_words:
                reference = f"{book_names.get(int(row['book']), row['book'])} {int(row['chapter'])}:{int(row['verse'])}"
                usages.append({
                    "reference": reference,
                    "book": int(row["book"]),
                    "chapter": int(row["chapter"]),
                    "verse": int(row["verse"]),
                    "words": list(dict.fromkeys(matched_words)),
                    "codes": list(dict.fromkeys(matched_codes)),
                    "text": plain.translate(DISPLAY_MARKERS),
                    "raw_text": str(row["text"] or ""),
                })

        entries = lexicon_entries(connection, list(strong_counts))
        strongs = []
        for code, count in sorted(strong_counts.items(), key=lambda item: item[0]):
            entry = entries.get(code, {})
            strongs.append({
                "number": code,
                "count": count,
                "lemma": entry.get("lemma") or "",
                "xlit": entry.get("xlit") or "",
                "pronounce": entry.get("pronounce") or "",
                "description": entry.get("description") or "",
            })

        result[word] = {
            "headword": word,
            "forms": sorted(forms, key=lambda value: (value != word, value.casefold())),
            "strongs": strongs,
            "verse_count": len(usages),
            "verses": usages[offset:offset + limit],
        }

    return result
