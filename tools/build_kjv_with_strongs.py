"""Build a copy of the app's KJV database with Strong's codes in verse text.

The app's visible verse text and formatting markers are preserved; only lexical
Strong's identifiers from the supplied MySQL dump are inserted in curly braces.
Definitions remain in the separate Strong's lexicon database.
"""

from __future__ import annotations

import argparse
import difflib
import re
import shutil
import sqlite3
import tempfile
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASE_DB = ROOT / "app" / "data" / "kjv.sqlite"
DEFAULT_LEXICON_DB = ROOT / "app" / "data" / "strongs.sqlite"
DEFAULT_OUTPUT_DB = ROOT / "app" / "data" / "kjv_with_strongs.sqlite"
INSERT_PREFIX = "INSERT INTO `bible_verses_kjv_strongs` VALUES "
TAG_RE = re.compile(r"\{([^{}]*)\}")
TAG_VALUE_RE = re.compile(r"\(?([HG])0*(\d+)\)?", re.IGNORECASE)
WORD_RE = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*", re.UNICODE)
DISPLAY_MARKERS = str.maketrans("", "", "¶‹›[]")


def parse_mysql_string(line: str, position: int) -> tuple[str, int]:
    """Read one MySQL single-quoted string without executing SQL."""
    if position >= len(line) or line[position] != "'":
        raise ValueError(f"Expected a quoted SQL value at offset {position}")

    position += 1
    value: list[str] = []
    escapes = {
        "0": "\0",
        "b": "\b",
        "n": "\n",
        "r": "\r",
        "t": "\t",
        "Z": "\x1a",
        "\\": "\\",
        "'": "'",
        '"': '"',
    }
    while position < len(line):
        character = line[position]
        if character == "\\" and position + 1 < len(line):
            position += 1
            value.append(escapes.get(line[position], line[position]))
            position += 1
            continue
        if character == "'":
            if position + 1 < len(line) and line[position + 1] == "'":
                value.append("'")
                position += 2
                continue
            return "".join(value), position + 1
        value.append(character)
        position += 1

    raise ValueError("Unterminated MySQL string literal")


def parse_insert(line: str) -> tuple[int, int, int, int, str]:
    """Parse one five-column INSERT row from the supplied SQL dump."""
    if not line.startswith(INSERT_PREFIX):
        raise ValueError("Unexpected INSERT statement")
    position = len(INSERT_PREFIX)
    if position >= len(line) or line[position] != "(":
        raise ValueError("Expected opening parenthesis before INSERT values")
    position += 1
    values: list[str] = []
    for index in range(5):
        value, position = parse_mysql_string(line, position)
        values.append(value)
        if index < 4:
            if line[position : position + 2] != ", ":
                raise ValueError(f"Expected comma after SQL field {index + 1}")
            position += 2
    if line[position:] != ");":
        raise ValueError("Unexpected trailing SQL after INSERT values")

    row_id, book, chapter, verse, text = values
    return int(row_id), int(book), int(chapter), int(verse), text


def read_dump(path: Path) -> list[tuple[int, int, int, int, str]]:
    rows = []
    malformed = []
    with path.open("r", encoding="utf-8-sig", newline=None) as source:
        for line_number, raw_line in enumerate(source, start=1):
            line = raw_line.rstrip("\r\n")
            if not line.startswith("INSERT INTO "):
                continue
            try:
                rows.append(parse_insert(line))
            except (TypeError, ValueError) as error:
                malformed.append((line_number, str(error)))

    if malformed:
        details = "; ".join(f"line {number}: {message}" for number, message in malformed[:5])
        raise ValueError(f"Could not parse {len(malformed)} SQL rows: {details}")
    if not rows:
        raise ValueError(f"No Strong's verse rows found in {path}")
    return rows


def visible_text(text: str) -> str:
    """Match the app's visible text while retaining all non-marker characters."""
    return text.translate(DISPLAY_MARKERS)


def normalized_strongs_code(raw_tag: str) -> tuple[str, bool] | None:
    match = TAG_VALUE_RE.fullmatch(raw_tag)
    if not match:
        return None
    language, digits = match.groups()
    is_morphology = raw_tag.startswith("(") or raw_tag.endswith(")")
    return f"{language.upper()}{int(digits)}", is_morphology


def load_base_verses(connection: sqlite3.Connection) -> dict[tuple[int, int, int], tuple[int, str]]:
    return {
        (int(book), int(chapter), int(verse)): (int(row_id), str(text))
        for row_id, book, chapter, verse, text in connection.execute(
            "SELECT id, book, chapter, verse, text FROM verses"
        )
    }


def load_lexicon(connection: sqlite3.Connection) -> tuple[dict[str, tuple], int]:
    rows = connection.execute(
        "SELECT number, lemma, xlit, pronounce, description FROM strongs"
    ).fetchall()
    by_number: dict[str, tuple] = {}
    duplicates = 0
    for row in rows:
        number = str(row[0]).strip().upper()
        if not number:
            continue
        # Prefer the populated G29 entry over the duplicate blank source row.
        existing = by_number.get(number)
        if existing is None:
            by_number[number] = (number, *row[1:])
            continue
        duplicates += 1
        existing_score = sum(value not in (None, "") for value in existing[1:])
        candidate = (number, *row[1:])
        candidate_score = sum(value not in (None, "") for value in candidate[1:])
        if candidate_score > existing_score:
            by_number[number] = candidate
    return by_number, duplicates


def map_source_words_to_base(source_text: str, base_text: str) -> tuple[list[int | None], list[re.Match], list[re.Match]]:
    source_visible = visible_text(source_text)
    base_visible = visible_text(base_text)
    source_words = list(WORD_RE.finditer(source_visible))
    base_words = list(WORD_RE.finditer(base_visible))
    source_keys = [match.group().casefold() for match in source_words]
    base_keys = [match.group().casefold() for match in base_words]
    mapping: list[int | None] = [None] * len(source_words)

    matcher = difflib.SequenceMatcher(a=source_keys, b=base_keys, autojunk=False)
    for source_start, base_start, length in matcher.get_matching_blocks():
        for offset in range(length):
            mapping[source_start + offset] = base_start + offset
    return mapping, source_words, base_words


def raw_offset_for_visible_end(text: str, visible_offset: int) -> int:
    """Map a visible-text boundary back into raw KJV text, past closing styles."""
    visible_position = 0
    raw_position = 0
    while raw_position < len(text):
        character = text[raw_position]
        if character in "]›":
            raw_position += 1
            continue
        if visible_position == visible_offset:
            return raw_position
        if character in "¶‹[":
            raw_position += 1
            continue
        visible_position += 1
        raw_position += 1
    return raw_position


def build_database(dump_path: Path, base_db: Path, lexicon_db: Path, output_db: Path) -> dict[str, int | str]:
    if output_db.resolve() in (base_db.resolve(), lexicon_db.resolve()):
        raise ValueError("Output database must be separate; source databases are never overwritten")
    for source in (dump_path, base_db, lexicon_db):
        if not source.is_file():
            raise FileNotFoundError(source)
    output_db.parent.mkdir(parents=True, exist_ok=True)
    rows = read_dump(dump_path)

    with sqlite3.connect(base_db) as source_connection:
        base_verses = load_base_verses(source_connection)
    with sqlite3.connect(lexicon_db) as lexicon_connection:
        lexicon, _ = load_lexicon(lexicon_connection)
    lexicon_codes = set(lexicon)

    seen_refs: set[tuple[int, int, int]] = set()
    for row_id, book, chapter, verse, _ in rows:
        reference = (book, chapter, verse)
        if reference in seen_refs:
            raise ValueError(f"Duplicate tagged verse coordinate: {reference}")
        seen_refs.add(reference)
        base_row = base_verses.get(reference)
        if base_row is None:
            raise ValueError(f"Tagged verse {reference} is missing from the app's KJV database")
        if row_id != base_row[0]:
            raise ValueError(
                f"Verse ID mismatch at {reference}: dump={row_id}, app database={base_row[0]}"
            )
    if len(seen_refs) != len(base_verses):
        raise ValueError(
            f"Dump has {len(seen_refs)} references; app database has {len(base_verses)}"
        )

    temporary_name = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix=f"{output_db.stem}-", suffix=".sqlite.tmp", dir=output_db.parent, delete=False
        ) as temporary:
            temporary_name = Path(temporary.name)
        shutil.copy2(base_db, temporary_name)

        connection = sqlite3.connect(temporary_name)
        try:
            stats = Counter()
            unresolved: Counter[str] = Counter()
            updates: list[tuple[str, int]] = []

            for _, book, chapter, verse, tagged_text in rows:
                reference = (book, chapter, verse)
                verse_id, base_text = base_verses[reference]
                source_parts: list[str] = []
                annotations: list[tuple[int, str]] = []
                position = 0
                for tag_match in TAG_RE.finditer(tagged_text):
                    source_parts.append(tagged_text[position : tag_match.start()])
                    source_plain_prefix = "".join(source_parts)
                    parsed = normalized_strongs_code(tag_match.group(1))
                    if parsed is None:
                        stats["malformed_tags"] += 1
                    else:
                        code, is_morphology = parsed
                        if is_morphology:
                            stats["morphology_tags_ignored"] += 1
                        elif code not in lexicon_codes:
                            unresolved[code] += 1
                        else:
                            source_word_index = len(
                                WORD_RE.findall(visible_text(source_plain_prefix))
                            ) - 1
                            annotations.append((source_word_index, code))
                    position = tag_match.end()
                source_parts.append(tagged_text[position:])
                source_plain = "".join(source_parts)
                mapping, _, base_words = map_source_words_to_base(source_plain, base_text)
                visible_base = visible_text(base_text)
                insertions: dict[int, list[str]] = {}

                for source_word_index, code in annotations:
                    if source_word_index < 0:
                        # The source has a Strong's token with no English surface
                        # word. Keep it at the start; never mislabel the next word.
                        insertion_offset = 0
                        stats["untranslated_source_tokens"] += 1
                    elif source_word_index >= len(mapping):
                        stats["tags_out_of_range"] += 1
                        continue
                    else:
                        base_word_index = mapping[source_word_index]
                        if base_word_index is None:
                            stats["tags_on_source_only_words_skipped"] += 1
                            continue
                        insertion_offset = raw_offset_for_visible_end(
                            base_text, base_words[base_word_index].end()
                        )
                    insertions.setdefault(insertion_offset, []).append(f"{{{code}}}")
                    stats["strongs_tags_imported"] += 1

                updated_text = base_text
                for insertion_offset in sorted(insertions, reverse=True):
                    updated_text = (
                        updated_text[:insertion_offset]
                        + "".join(insertions[insertion_offset])
                        + updated_text[insertion_offset:]
                    )

                if visible_text(TAG_RE.sub("", updated_text)) != visible_base:
                    raise ValueError(f"Text or existing formatting changed for verse {reference}")
                if any(
                    base_text.count(marker) != updated_text.count(marker)
                    for marker in ("¶", "‹", "›", "[", "]")
                ):
                    raise ValueError(f"Existing formatting markers changed for verse {reference}")
                if updated_text != base_text:
                    updates.append((updated_text, verse_id))

            if unresolved:
                raise ValueError(f"Strong's codes missing from lexicon: {unresolved.most_common(10)}")
            if stats["malformed_tags"] or stats["tags_out_of_range"]:
                raise ValueError(f"Malformed Strong's annotation tags: {dict(stats)}")

            connection.executemany("UPDATE verses SET text = ? WHERE id = ?", updates)
            connection.execute("DROP TABLE IF EXISTS verses_fts")
            connection.execute("CREATE VIRTUAL TABLE verses_fts USING fts5(text)")
            clean_fts_rows = sorted(
                ((row_id, text) for row_id, text in base_verses.values()),
                key=lambda item: item[0],
            )
            connection.executemany(
                "INSERT INTO verses_fts(rowid, text) VALUES (?, ?)",
                clean_fts_rows,
            )
            connection.commit()

            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            if integrity != "ok":
                raise RuntimeError(f"Database validation failed: integrity={integrity}")
            if connection.execute("SELECT COUNT(*) FROM verses").fetchone()[0] != len(base_verses):
                raise RuntimeError("The copied verses table does not match the base database row count")
            if connection.execute("SELECT COUNT(*) FROM verses_fts").fetchone()[0] != len(base_verses):
                raise RuntimeError("The rebuilt FTS index does not match the copied verse count")
            connection.commit()
        finally:
            connection.close()

        temporary_name.replace(output_db)
        return {
            "output": str(output_db.resolve()),
            "verse_rows_preserved": len(base_verses),
            "tagged_source_rows": len(rows),
            "strongs_tags_imported": stats["strongs_tags_imported"],
            "untranslated_source_tokens": stats["untranslated_source_tokens"],
            "source_only_word_tags_skipped": stats["tags_on_source_only_words_skipped"],
            "morphology_tags_ignored": stats["morphology_tags_ignored"],
            "verse_rows_updated": len(updates),
            "definitions_copied": 0,
            "integrity_check": "ok",
        }
    except Exception:
        if temporary_name is not None:
            temporary_name.unlink(missing_ok=True)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dump", type=Path, help="Path to kjv_strongs.sql")
    parser.add_argument("--base-db", type=Path, default=DEFAULT_BASE_DB)
    parser.add_argument("--lexicon-db", type=Path, default=DEFAULT_LEXICON_DB)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_DB)
    args = parser.parse_args()
    result = build_database(args.dump, args.base_db, args.lexicon_db, args.output)
    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
