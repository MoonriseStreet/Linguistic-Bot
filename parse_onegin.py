#!/usr/bin/env python3
"""
Parse Eugene Onegin: onegin.txt (Russian) and onegin_en.txt (English Spalding).
Build onegin.db with columns text_orig (Russian) and text_en_spalding (English).
Chapter 0 = intro epigraph (Russian only in DB; English has no equivalent).
"""

import json
import re
import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any

# Paths
ROOT = Path(__file__).resolve().parent
SOURCES_RAW = ROOT / "sources_raw"
SOURCES = ROOT / "sources"
ONEGIN_TXT = SOURCES_RAW / "onegin.txt"
ONEGIN_EN_TXT = SOURCES_RAW / "onegin_en.txt"
ONEGIN_NABOKOV_TXT = SOURCES_RAW / "onegin_nabokov.txt"
ONEGIN_DB = SOURCES / "onegin.db"
ONEGIN_METADATA_JSON = SOURCES / "onegin_metadata.json"
ONEGIN_MISMATCHES_JSON = SOURCES / "onegin_mismatches.json"

# Chapter header: ГЛАВА ПЕРВАЯ, ГЛАВА ВТОРАЯ, ...
# Match "ГЛАВА ПЕРВАЯ" etc. (ПЯТАЯ = fifth, not ПЯТЬЯ)
CHAPTER_PATTERN = re.compile(r"^ГЛАВА\s+(ПЕРВАЯ|ВТОРАЯ|ТРЕТЬЯ|ЧЕТВЕРТАЯ|ПЯТАЯ|ШЕСТАЯ|СЕДЬМАЯ|ВОСЬМАЯ)\s*$", re.I)
CHAPTER_ORDER = {"ПЕРВАЯ": 1, "ВТОРАЯ": 2, "ТРЕТЬЯ": 3, "ЧЕТВЕРТАЯ": 4, "ПЯТАЯ": 5, "ШЕСТАЯ": 6, "СЕДЬМАЯ": 7, "ВОСЬМАЯ": 8}

# Verse: Latin numerals (and Cyrillic Х), e.g. I, II, XIII. XIV, XXXVIII. XXXIX, I. II. III. IV. V. VI.
# Allow optional trailing period (e.g. "I. II. III. IV. V. VI.")
ROMAN_LINE = re.compile(r"^[IVXLCDMХ]+(\s*\.\s*[IVXLCDMХ]+)*\.?\s*$")

# Lines that are only dots (skip)
DOTS_ONLY = re.compile(r"^[\s\.]+$")

# Original (Russian) inline notes like {1}, {9} — remove from stored text
ORIG_INLINE_NOTE = re.compile(r"\s*\{\d+\}\s*")

# Special verses (Russian -> English display name)
SPECIAL_VERSE_NAMES = {
    "Письмо Татьяны к Онегину": "Tatyana's Letter to Onegin",
    "Песня девушек": "Song of the Maidens",
    "Письмо Онегина к Татьяне": "Onegin's Letter to Tatyana",
}


def is_dots_only(line: str) -> bool:
    """True if line is only dots and spaces (e.g. '. . . . . . . .')."""
    s = line.strip()
    if not s:
        return True
    return bool(DOTS_ONLY.match(s)) or all(c in ". \t" for c in s)


def is_verse_header(line: str) -> Optional[str]:
    """
    If line is a verse header, return the verse name (string) to store.
    Otherwise return None.
    """
    s = line.strip()
    if not s:
        return None
    if s in SPECIAL_VERSE_NAMES:
        return SPECIAL_VERSE_NAMES[s]
    if ROMAN_LINE.match(s):
        return s  # keep as-is: I, XIII. XIV, XXXVIII. XXXIX
    return None


def is_chapter_header(line: str) -> Optional[int]:
    """If line is ГЛАВА ..., return chapter number 1-8. Else None."""
    m = CHAPTER_PATTERN.match(line.strip())
    if not m:
        return None
    name = m.group(1).upper()
    return CHAPTER_ORDER.get(name)


def parse_onegin(path: Path) -> List[Tuple[int, str, int, List[str]]]:
    """
    Parse onegin.txt. Returns list of (chapter, verse_name, verse_order, lines).
    """
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()

    result: List[Tuple[int, str, int, List[str]]] = []
    chapter = 0
    verse_order = 0
    current_verse_name: Optional[str] = None
    current_lines: List[str] = []

    def flush_verse():
        nonlocal current_verse_name, current_lines, verse_order
        if current_verse_name is not None and (current_lines or result):
            # Allow empty verses (e.g. skipped stanzas) but we still record them
            result.append((chapter, current_verse_name, verse_order, list(current_lines)))
            verse_order += 1
        current_verse_name = None
        current_lines = []

    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()

        # Chapter header
        ch = is_chapter_header(raw)
        if ch is not None:
            flush_verse()
            chapter = ch
            i += 1
            continue

        # Verse header (Roman or special)
        vh = is_verse_header(raw)
        if vh is not None:
            flush_verse()
            current_verse_name = vh
            i += 1
            continue

        # Empty line: skip (do not store in DB; verses are content lines only)
        if not line:
            i += 1
            continue

        # Skip lines of dots
        if is_dots_only(raw):
            i += 1
            continue

        # Content line: strip orig inline notes {1}, {9}, etc.; skip if empty after
        cleaned = ORIG_INLINE_NOTE.sub("", raw).strip()
        if not cleaned:
            i += 1
            continue
        if current_verse_name is None:
            # No verse started yet: we're in epigraph (chapter 0 or chapter N intro)
            if not result and chapter == 0:
                current_verse_name = "epigraph"
                current_lines.append(cleaned)
            elif result and chapter >= 1:
                current_verse_name = "epigraph"
                current_lines.append(cleaned)
            else:
                current_lines.append(cleaned)
        else:
            current_lines.append(cleaned)
        i += 1

    flush_verse()
    return result


# --- English (Spalding) ---
# Main chapter start only (all-caps CANTO); "Canto the First" subheader is not a new chapter
ONEGIN_EN_CHAPTER = re.compile(r"^CANTO\s+THE\s+(FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH|SEVENTH|EIGHTH)\s*$")
ONEGIN_EN_END_CANTO = re.compile(
    r"^End\s+of\s+Canto\s+(?:the\s+)?(FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH|SEVENTH|EIGHTH)\s*\.?\s*$",
    re.I,
)
EN_CHAPTER_ORDER = {"FIRST": 1, "SECOND": 2, "THIRD": 3, "FOURTH": 4, "FIFTH": 5, "SIXTH": 6, "SEVENTH": 7, "EIGHTH": 8}
# Roman numerals (Latin only) for English verse headers
ROMAN_LINE_EN = re.compile(r"^[IVXLCDM]+(\s*\.\s*[IVXLCDM]+)*\.?\s*$")
# Inline note (1), (2), ... remove from lines
INLINE_NOTE = re.compile(r"\s*\(\d+\)\s*$")
# [Note N: ...] block - match start
NOTE_BLOCK_START = re.compile(r"^\s*\[Note\s+\d+:\s*")

# English special verse titles -> canonical (same as Russian DB)
EN_SPECIAL_TO_CANONICAL = {
    "Tattiana's Letter to Onéguine": "Tatyana's Letter to Onegin",
    "The Maidens' Song": "Song of the Maidens",
    "Onéguine's Letter to Tattiana": "Onegin's Letter to Tatyana",
}


def strip_inline_note(line: str) -> str:
    """Remove trailing (1), (2), etc. from line."""
    return INLINE_NOTE.sub("", line).rstrip()


def is_note_block_start(line: str) -> bool:
    return bool(NOTE_BLOCK_START.search(line.strip()))


def en_is_chapter(line: str) -> Optional[int]:
    m = ONEGIN_EN_CHAPTER.match(line.strip())
    if not m:
        return None
    return EN_CHAPTER_ORDER.get(m.group(1).upper())


def en_is_end_canto(line: str) -> bool:
    return bool(ONEGIN_EN_END_CANTO.match(line.strip()))


def en_verse_header_to_canonical(line: str) -> Optional[str]:
    """If line is a verse header, return canonical verse name; else None."""
    s = line.strip()
    if not s:
        return None
    if s in EN_SPECIAL_TO_CANONICAL:
        return EN_SPECIAL_TO_CANONICAL[s]
    if ROMAN_LINE_EN.match(s):
        return s
    return None


def parse_onegin_en(path: Path) -> List[Tuple[int, str, List[str]]]:
    """
    Parse onegin_en.txt (Spalding). Returns list of (chapter, verse_name_canonical, lines).
    No chapter 0 (English has no intro before first canto). Strips (N) and [Note N: ...].
    """
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()

    result: List[Tuple[int, str, List[str]]] = []
    chapter = 0
    current_verse: Optional[str] = None
    current_lines: List[str] = []

    def flush_verse():
        nonlocal current_verse, current_lines
        if current_verse is not None and (current_lines or result):
            result.append((chapter, current_verse, list(current_lines)))
        current_verse = None
        current_lines = []

    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()

        # [Note N: ...] block: consume until line ending with ]
        if is_note_block_start(raw):
            while i < len(lines) and "]" not in lines[i]:
                i += 1
            if i < len(lines):
                i += 1
            continue

        # CANTO THE FIRST etc.
        ch = en_is_chapter(raw)
        if ch is not None:
            flush_verse()
            chapter = ch
            i += 1
            continue

        # END OF CANTO THE ...
        if en_is_end_canto(raw):
            flush_verse()
            i += 1
            continue

        # Verse header (Roman or special)
        vh = en_verse_header_to_canonical(raw)
        if vh is not None:
            flush_verse()
            current_verse = vh
            i += 1
            continue

        # Empty line: skip (do not store)
        if not line:
            i += 1
            continue

        # Content line (strip inline (N)); skip if empty after strip
        clean = strip_inline_note(raw)
        if not clean.strip():
            i += 1
            continue
        if current_verse is None:
            # First content after chapter: chapter epigraph
            if chapter >= 1:
                current_verse = "epigraph"
                current_lines.append(clean)
        else:
            current_lines.append(clean)
        i += 1

    flush_verse()
    return result


# --- Nabokov ---
NABOKOV_CHAPTER = re.compile(r"^CHAPTER\s+(ONE|TWO|THREE|FOUR|FIVE|SIX|SEVEN|EIGHT)\s*$", re.I)
NABOKOV_CHAPTER_ORDER = {"ONE": 1, "TWO": 2, "THREE": 3, "FOUR": 4, "FIVE": 5, "SIX": 6, "SEVEN": 7, "EIGHT": 8}
# Leading line index: "4 that would be" -> "that would be" (no line of text starts with a number)
NABOKOV_LEADING_NUMBER = re.compile(r"^\s*\d+\s*")
# Nabokov special verse titles -> canonical
NABOKOV_SPECIAL_TO_CANONICAL = {
    "Tatiana's Letter To Onegin": "Tatyana's Letter to Onegin",
    "The Song Of The Girls": "Song of the Maidens",
    "Onegin'S Letter To Tatiana": "Onegin's Letter to Tatyana",
}


def strip_nabokov_leading_number(line: str) -> str:
    """Remove leading digits (line index) from Nabokov lines."""
    return NABOKOV_LEADING_NUMBER.sub("", line).strip()


def nabokov_is_chapter(line: str) -> Optional[int]:
    m = NABOKOV_CHAPTER.match(line.strip())
    if not m:
        return None
    return NABOKOV_CHAPTER_ORDER.get(m.group(1).upper())


def nabokov_verse_header_to_canonical(line: str) -> Optional[str]:
    s = line.strip()
    if not s:
        return None
    if s in NABOKOV_SPECIAL_TO_CANONICAL:
        return NABOKOV_SPECIAL_TO_CANONICAL[s]
    # Roman numerals, optional trailing period (e.g. IX.)
    s_noperiod = s.rstrip(".")
    if ROMAN_LINE_EN.match(s_noperiod):
        return s_noperiod
    return None


def parse_onegin_nabokov(path: Path) -> List[Tuple[int, str, List[str]]]:
    """
    Parse onegin_nabokov.txt. Returns list of (chapter, verse_name_canonical, lines).
    Strips leading line numbers; chapters = CHAPTER ONE, CHAPTER TWO, ...
    """
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()

    result: List[Tuple[int, str, List[str]]] = []
    chapter = 0
    current_verse: Optional[str] = None
    current_lines: List[str] = []

    def flush_verse():
        nonlocal current_verse, current_lines
        if current_verse is not None and (current_lines or result):
            result.append((chapter, current_verse, list(current_lines)))
        current_verse = None
        current_lines = []

    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()

        if nabokov_is_chapter(raw) is not None:
            ch = nabokov_is_chapter(raw)
            flush_verse()
            chapter = ch
            i += 1
            continue

        vh = nabokov_verse_header_to_canonical(raw)
        if vh is not None:
            flush_verse()
            current_verse = vh
            i += 1
            continue

        if not line:
            i += 1
            continue

        if is_dots_only(raw):
            i += 1
            continue

        clean = strip_nabokov_leading_number(raw)
        if not clean:
            i += 1
            continue
        if current_verse is None:
            if not result and chapter == 0:
                current_verse = "epigraph"
                current_lines.append(clean)
            elif result and chapter >= 1:
                current_verse = "epigraph"
                current_lines.append(clean)
            else:
                current_lines.append(clean)
        else:
            current_lines.append(clean)
        i += 1

    flush_verse()
    return result


def merge_english_into_db(
    parsed_en: List[Tuple[int, str, List[str]]],
    db_path: Path,
    column: str,
    translation_label: str,
) -> Tuple[int, List[Dict[str, Any]]]:
    """
    Merge parsed English into onegin.db (fill given column).
    Returns (updated_count, list of mismatch dicts for JSON).
    """
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT id, chapter, verse, verse_order FROM verses WHERE book_id = 1 ORDER BY verse_order")
    verses = [(row[0], row[1], row[2], row[3]) for row in c.fetchall()]
    verse_by_ch_verse: Dict[Tuple[int, str], int] = {}
    verse_line_counts: Dict[int, int] = {}
    for vid, ch, v, _ in verses:
        verse_by_ch_verse[(ch, v)] = vid
    c.execute("SELECT verse_id, MAX(line_index) FROM verse_texts GROUP BY verse_id")
    for vid, max_li in c.fetchall():
        verse_line_counts[vid] = (max_li or -1) + 1

    mismatches: List[Dict[str, Any]] = []
    updated = 0
    for chapter, verse_name, en_lines in parsed_en:
        key = (chapter, verse_name)
        if key not in verse_by_ch_verse:
            mismatches.append({
                "translation": translation_label,
                "chapter": chapter,
                "verse": verse_name,
                "issue": "extra_verse",
                "message": f"Verse not in original (DB); EN has {len(en_lines)} lines",
                "db_lines": None,
                "en_lines": len(en_lines),
            })
            continue
        verse_id = verse_by_ch_verse[key]
        expected_lines = verse_line_counts.get(verse_id, 0)
        if len(en_lines) != expected_lines:
            mismatches.append({
                "translation": translation_label,
                "chapter": chapter,
                "verse": verse_name,
                "verse_order": next((vo for _id, c, v, vo in verses if _id == verse_id), None),
                "issue": "line_count_mismatch",
                "message": f"DB has {expected_lines} lines, {translation_label} has {len(en_lines)}",
                "db_lines": expected_lines,
                "en_lines": len(en_lines),
            })
        for line_index, text in enumerate(en_lines):
            if line_index >= expected_lines:
                break
            c.execute(
                f"UPDATE verse_texts SET {column} = ? WHERE verse_id = ? AND line_index = ?",
                (text, verse_id, line_index),
            )
            updated += 1
    conn.commit()
    conn.close()
    return updated, mismatches


def create_schema(conn: sqlite3.Connection) -> None:
    """Create onegin.db schema: verses + verse_texts with text_orig, text_en_spalding."""
    c = conn.cursor()
    c.executescript("""
        DROP TABLE IF EXISTS verse_texts;
        DROP TABLE IF EXISTS verses;
        DROP TABLE IF EXISTS books;

        CREATE TABLE books (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            book_order INTEGER NOT NULL
        );

        CREATE TABLE verses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            chapter INTEGER NOT NULL,
            verse TEXT NOT NULL,
            verse_order INTEGER NOT NULL,
            FOREIGN KEY (book_id) REFERENCES books (id),
            UNIQUE(book_id, chapter, verse_order)
        );

        CREATE TABLE verse_texts (
            verse_id INTEGER NOT NULL,
            line_index INTEGER NOT NULL,
            text_orig TEXT,
            text_en_spalding TEXT,
            text_en_nabokov TEXT,
            FOREIGN KEY (verse_id) REFERENCES verses (id),
            PRIMARY KEY (verse_id, line_index)
        );

        CREATE INDEX idx_verses_book_chapter ON verses (book_id, chapter);
        CREATE INDEX idx_verses_order ON verses (book_id, chapter, verse_order);
        CREATE INDEX idx_verse_texts_verse ON verse_texts (verse_id);
    """)
    conn.commit()


def build_db(parsed: List[Tuple[int, str, int, List[str]]], db_path: Path) -> None:
    """Create onegin.db and fill it from Russian parsed data (text_orig; text_en_spalding NULL)."""
    SOURCES.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    create_schema(conn)
    c = conn.cursor()

    c.execute(
        "INSERT INTO books (id, name, book_order) VALUES (1, 'Eugene Onegin', 1)"
    )
    book_id = 1

    for chapter, verse_name, verse_order, verse_lines in parsed:
        c.execute(
            "INSERT INTO verses (book_id, chapter, verse, verse_order) VALUES (?, ?, ?, ?)",
            (book_id, chapter, verse_name, verse_order),
        )
        verse_id = c.lastrowid
        for line_index, text in enumerate(verse_lines):
            c.execute(
                "INSERT INTO verse_texts (verse_id, line_index, text_orig, text_en_spalding, text_en_nabokov) VALUES (?, ?, ?, NULL, NULL)",
                (verse_id, line_index, text),
            )

    conn.commit()
    conn.close()


def write_onegin_metadata(
    ru_verses_count: int,
    en_spalding_verses: int,
    en_nabokov_verses: int,
    en_spalding_lines: int,
    en_nabokov_lines: int,
    path: Path = ONEGIN_METADATA_JSON,
) -> None:
    """Write sources/onegin_metadata.json (translations metadata, like sources/metadata.json)."""
    meta: Dict[str, Any] = {
        "columns": {
            "text_orig": {
                "language": "ru",
                "language_name": "Russian",
                "translation": "original",
                "translation_full_name": "Russian original (Pushkin)",
                "description": "Russian original text of Eugene Onegin by Alexander Pushkin",
                "source": "sources_raw/onegin.txt",
                "verses_count": ru_verses_count,
                "notes": "Chapter 0 = intro epigraph; chapters 1–8 = cantos.",
            },
            "text_en_spalding": {
                "language": "en",
                "language_name": "English",
                "translation": "Spalding",
                "translation_full_name": "Henry Spalding translation",
                "description": "English translation of Eugene Onegin by Henry Spalding (1881)",
                "year": 1881,
                "source": "sources_raw/onegin_en.txt",
                "verses_count": en_spalding_verses,
                "notes": "No verse before first canto (chapter 0 epigraph has NULL). Notes (N) and [Note N: ...] stripped.",
            },
            "text_en_nabokov": {
                "language": "en",
                "language_name": "English",
                "translation": "Nabokov",
                "translation_full_name": "Vladimir Nabokov translation",
                "description": "English translation of Eugene Onegin by Vladimir Nabokov",
                "source": "sources_raw/onegin_nabokov.txt",
                "verses_count": en_nabokov_verses,
                "notes": "Chapters = CHAPTER ONE, ...; leading line numbers stripped.",
            },
        },
        "_stats": {
            "en_spalding_lines_updated": en_spalding_lines,
            "en_nabokov_lines_updated": en_nabokov_lines,
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    if not ONEGIN_TXT.exists():
        raise SystemExit(f"Source not found: {ONEGIN_TXT}")
    parsed = parse_onegin(ONEGIN_TXT)
    if not parsed or parsed[0][0] != 0:
        raise SystemExit("Expected first block to be chapter 0 (epigraph)")
    build_db(parsed, ONEGIN_DB)
    print(f"✅ Created {ONEGIN_DB} with {len(parsed)} verses (text_orig)")

    all_mismatches: List[Dict[str, Any]] = []
    spalding_verses, spalding_lines = 0, 0
    nabokov_verses, nabokov_lines = 0, 0

    if ONEGIN_EN_TXT.exists():
        parsed_en = parse_onegin_en(ONEGIN_EN_TXT)
        spalding_lines, mismatches = merge_english_into_db(
            parsed_en, ONEGIN_DB, "text_en_spalding", "spalding"
        )
        spalding_verses = len(parsed_en)
        all_mismatches.extend(mismatches)
        print(f"✅ Merged English (Spalding): {spalding_verses} verses, {spalding_lines} lines → text_en_spalding")
    else:
        print("   (onegin_en.txt not found; text_en_spalding left NULL)")

    if ONEGIN_NABOKOV_TXT.exists():
        parsed_nab = parse_onegin_nabokov(ONEGIN_NABOKOV_TXT)
        nabokov_lines, mismatches = merge_english_into_db(
            parsed_nab, ONEGIN_DB, "text_en_nabokov", "nabokov"
        )
        nabokov_verses = len(parsed_nab)
        all_mismatches.extend(mismatches)
        print(f"✅ Merged English (Nabokov): {nabokov_verses} verses, {nabokov_lines} lines → text_en_nabokov")
    else:
        print("   (onegin_nabokov.txt not found; text_en_nabokov left NULL)")

    SOURCES.mkdir(parents=True, exist_ok=True)
    # Summary by translation and issue type for quick review
    summary: Dict[str, Any] = {"total": len(all_mismatches)}
    by_translation: Dict[str, int] = {}
    by_issue: Dict[str, int] = {}
    for m in all_mismatches:
        by_translation[m["translation"]] = by_translation.get(m["translation"], 0) + 1
        by_issue[m["issue"]] = by_issue.get(m["issue"], 0) + 1
    summary["by_translation"] = by_translation
    summary["by_issue"] = by_issue
    ONEGIN_MISMATCHES_JSON.write_text(
        json.dumps(
            {"summary": summary, "mismatches": all_mismatches, "count": len(all_mismatches)},
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"✅ Wrote {ONEGIN_MISMATCHES_JSON} ({len(all_mismatches)} mismatches)")

    write_onegin_metadata(
        len(parsed), spalding_verses, nabokov_verses, spalding_lines, nabokov_lines
    )
    print(f"✅ Wrote {ONEGIN_METADATA_JSON}")


if __name__ == "__main__":
    main()
