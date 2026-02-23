#!/usr/bin/env python3
"""
Fast viewer for Onegin DB: show a verse (stanza) by chapter and verse name.
Usage: python onegin_verse_display.py [chapter] [verse]
Examples:
  python onegin_verse_display.py 0 epigraph
  python onegin_verse_display.py 1 I
  python onegin_verse_display.py 3 "Tatyana's Letter to Onegin"
  python onegin_verse_display.py 4 "I. II. III. IV. V. VI."
"""

import sqlite3
import sys
from pathlib import Path


def get_db_path() -> Path:
    return Path(__file__).resolve().parent / "sources" / "onegin.db"


def get_verse_data(chapter: int, verse: str):
    """Get verse lines (text_orig, text_en_spalding, text_en_nabokov) by chapter and verse name."""
    db_path = get_db_path()
    if not db_path.exists():
        return None, None

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    c.execute(
        """
        SELECT v.id, v.chapter, v.verse, v.verse_order,
               t.line_index, t.text_orig, t.text_en_spalding, t.text_en_nabokov
        FROM verses v
        JOIN verse_texts t ON v.id = t.verse_id
        WHERE v.book_id = 1 AND v.chapter = ? AND v.verse = ?
        ORDER BY t.line_index
        """,
        (chapter, verse),
    )
    rows = c.fetchall()
    conn.close()

    if not rows:
        return None, None
    return rows, rows[0]["verse_order"]


def display_verse(chapter: int, verse: str):
    """Print verse with Russian and English columns."""
    rows, verse_order = get_verse_data(chapter, verse)
    if not rows:
        print(f"Verse not found: chapter={chapter} verse={verse!r}")
        print("Hint: verse names are case-sensitive, e.g. 'I', 'epigraph', \"Tatyana's Letter to Onegin\"")
        return

    ref = f"Ch.{chapter} · {verse} (order {verse_order})"
    print(f"# Eugene Onegin — {ref}")
    print()

    # Collect lines per translation
    lines_orig = []
    lines_spalding = []
    lines_nabokov = []
    for r in rows:
        lines_orig.append(r["text_orig"] or "")
        lines_spalding.append(r["text_en_spalding"] or "")
        lines_nabokov.append(r["text_en_nabokov"] or "")

    n = max(len(lines_orig), len(lines_spalding), len(lines_nabokov))
    has_spalding = any(lines_spalding)
    has_nabokov = any(lines_nabokov)

    # Russian (original)
    print("## RU — Original")
    for i, t in enumerate(lines_orig):
        print(f"  {i+1:2}. {t}")
    print()

    if has_spalding:
        print("## EN — Spalding")
        for i, t in enumerate(lines_spalding):
            print(f"  {i+1:2}. {t}")
        print()

    if has_nabokov:
        print("## EN — Nabokov")
        for i, t in enumerate(lines_nabokov):
            print(f"  {i+1:2}. {t}")
        print()

    if not has_spalding and not has_nabokov and chapter == 0:
        print("*(No English for chapter 0 epigraph in this DB.)*")


def list_chapters(db_path: Path) -> None:
    """Print chapter and verse counts for navigation."""
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute(
        """
        SELECT chapter, COUNT(*) as cnt
        FROM verses WHERE book_id = 1
        GROUP BY chapter ORDER BY chapter
        """
    )
    for ch, cnt in c.fetchall():
        label = "intro epigraph" if ch == 0 else f"Chapter {ch}"
        print(f"  Chapter {ch}: {cnt} verses ({label})")
    conn.close()


def main():
    db_path = get_db_path()
    if not db_path.exists():
        print("Onegin DB not found:", db_path)
        print("Run: python parse_onegin.py")
        return

    if len(sys.argv) >= 3:
        try:
            chapter = int(sys.argv[1])
        except ValueError:
            print("Usage: python onegin_verse_display.py <chapter> <verse>")
            print("  chapter: 0–8 (0 = intro epigraph)")
            print("  verse: e.g. I, II, epigraph, \"Tatyana's Letter to Onegin\"")
            return
        verse = sys.argv[2]
        display_verse(chapter, verse)
    else:
        print("Onegin DB — quick viewer")
        print("Usage: python onegin_verse_display.py <chapter> <verse>")
        print()
        print("Chapters:")
        list_chapters(db_path)
        print()
        print("Examples:")
        print("  python onegin_verse_display.py 0 epigraph")
        print("  python onegin_verse_display.py 1 I")
        print("  python onegin_verse_display.py 3 \"Tatyana's Letter to Onegin\"")


if __name__ == "__main__":
    main()
