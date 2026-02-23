"""DB access: verse, limits, translations, book id/name; Onegin verses and fragments."""

import os
import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

_ROOT = Path(__file__).resolve().parent.parent


def _db_path() -> Path:
    return Path(os.getenv("DB_PATH") or str(_ROOT / "sources" / "bible.db"))


def _onegin_db_path() -> Path:
    return Path(os.getenv("ONEGIN_DB_PATH") or str(_ROOT / "sources" / "onegin.db"))


def get_verse(book_name: str, chapter: int, verse: int, translation_ids: List[str]) -> Optional[Dict[str, Any]]:
    conn = sqlite3.connect(_db_path())
    cur = conn.cursor()
    ph = ",".join("?" * len(translation_ids))
    cur.execute(f"""
        SELECT vt.translation_id, t.translation_full_name, vt.text
        FROM verses v
        JOIN books b ON v.book_id = b.id
        JOIN verse_texts vt ON v.id = vt.verse_id
        JOIN translations t ON vt.translation_id = t.id
        WHERE b.name = ? AND v.chapter = ? AND v.verse = ? AND vt.translation_id IN ({ph})
        ORDER BY vt.translation_id
    """, [book_name, chapter, verse] + translation_ids)
    rows = cur.fetchall()
    conn.close()
    if not rows:
        return None
    return {
        "reference": f"{book_name} {chapter}:{verse}",
        "translations": [{"id": r[0], "name": r[1], "text": r[2]} for r in rows],
    }


def get_max_chapter(book_name: str) -> Optional[int]:
    conn = sqlite3.connect(_db_path())
    cur = conn.execute(
        "SELECT MAX(v.chapter) FROM verses v JOIN books b ON v.book_id = b.id WHERE b.name = ?",
        (book_name,),
    )
    r = cur.fetchone()
    conn.close()
    return r[0] if r and r[0] is not None else None


def get_max_verse(book_name: str, chapter: int) -> Optional[int]:
    conn = sqlite3.connect(_db_path())
    cur = conn.execute(
        "SELECT MAX(v.verse) FROM verses v JOIN books b ON v.book_id = b.id WHERE b.name = ? AND v.chapter = ?",
        (book_name, chapter),
    )
    r = cur.fetchone()
    conn.close()
    return r[0] if r and r[0] is not None else None


def list_translations() -> List[Dict[str, str]]:
    conn = sqlite3.connect(_db_path())
    cur = conn.execute(
        "SELECT id, language_code, language_name, translation_code FROM translations"
    )
    rows = cur.fetchall()
    conn.close()
    return [
        {
            "id": r[0],
            "language_code": (r[1] or (r[0].split("_", 1)[0] if r[0] and "_" in r[0] else "")),
            "language_name": r[2],
            "translation_code": r[3] or r[0],
        }
        for r in rows
    ]


def get_book_id(book_name: str) -> Optional[int]:
    conn = sqlite3.connect(_db_path())
    cur = conn.execute("SELECT id FROM books WHERE name = ?", (book_name,))
    r = cur.fetchone()
    conn.close()
    return r[0] if r else None


def get_book_name(book_id: int) -> Optional[str]:
    conn = sqlite3.connect(_db_path())
    cur = conn.execute("SELECT name FROM books WHERE id = ?", (book_id,))
    r = cur.fetchone()
    conn.close()
    return r[0] if r else None


# ----- Onegin -----

ONEGIN_BOOK_ID = 1
ONEGIN_COLUMNS = ["text_orig", "text_en_spalding", "text_en_nabokov"]


def onegin_list_chapters() -> List[Tuple[int, str]]:
    """Chapters 0–8; label Ch.0 … Ch.8."""
    return [(i, f"Ch.{i}") for i in range(9)]


def onegin_list_verses(
    chapter: int, page: int = 0, per_page: int = 10
) -> Tuple[List[Tuple[int, str]], int]:
    """(chapter, page, per_page) -> ([(verse_order, verse_name), ...], total_count)."""
    path = _onegin_db_path()
    if not path.exists():
        return [], 0
    conn = sqlite3.connect(path)
    cur = conn.execute(
        "SELECT COUNT(*) FROM verses WHERE book_id = ? AND chapter = ?",
        (ONEGIN_BOOK_ID, chapter),
    )
    total = cur.fetchone()[0] or 0
    cur.execute(
        """
        SELECT verse_order, verse FROM verses
        WHERE book_id = ? AND chapter = ?
        ORDER BY verse_order
        LIMIT ? OFFSET ?
        """,
        (ONEGIN_BOOK_ID, chapter, per_page, page * per_page),
    )
    rows = cur.fetchall()
    conn.close()
    return [(r[0], r[1]) for r in rows], total


def onegin_get_verse(chapter: int, verse_order: int) -> Optional[Dict[str, Any]]:
    """verse_id, verse_name, total_lines, is_epigraph."""
    path = _onegin_db_path()
    if not path.exists():
        return None
    conn = sqlite3.connect(path)
    cur = conn.execute(
        """
        SELECT v.id, v.verse,
               (SELECT COUNT(*) FROM verse_texts WHERE verse_id = v.id)
        FROM verses v
        WHERE v.book_id = ? AND v.chapter = ? AND v.verse_order = ?
        """,
        (ONEGIN_BOOK_ID, chapter, verse_order),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    verse_id, verse_name, total_lines = row[0], row[1], row[2] or 0
    return {
        "verse_id": verse_id,
        "verse_name": verse_name,
        "total_lines": total_lines,
        "is_epigraph": verse_name == "epigraph",
    }


def onegin_get_fragment(
    verse_id: int, line_start: int, line_end: int, columns: List[str]
) -> Dict[str, List[str]]:
    """Lines [line_start, line_end) for each column. 0-based line_index."""
    path = _onegin_db_path()
    if not path.exists():
        return {c: [] for c in columns}
    placeholders = ",".join("?" * len(columns))
    conn = sqlite3.connect(path)
    cur = conn.execute(
        f"""
        SELECT line_index, {', '.join(columns)}
        FROM verse_texts
        WHERE verse_id = ? AND line_index >= ? AND line_index < ?
        ORDER BY line_index
        """,
        (verse_id, line_start, line_end),
    )
    rows = cur.fetchall()
    conn.close()
    col_lists: Dict[str, List[str]] = {c: [] for c in columns}
    for r in rows:
        for i, c in enumerate(columns):
            val = r[i + 1] if (i + 1) < len(r) else None
            col_lists[c].append((val or "").strip())
    return col_lists


def onegin_column_list() -> List[Dict[str, str]]:
    """List of {id, language_code, label} for Onegin columns (for keyboards)."""
    return [
        {"id": "text_orig", "language_code": "ru", "label": "Original (RU)"},
        {"id": "text_en_spalding", "language_code": "en", "label": "Spalding"},
        {"id": "text_en_nabokov", "language_code": "en", "label": "Nabokov"},
    ]
