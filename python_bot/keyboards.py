"""Build inline keyboards for testament, groups, books, translations, and verse actions."""

from typing import List, Tuple

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from . import hierarchy, db

# language_code -> flag emoji
FLAG_MAP = {
    "en": "🇬🇧",
    "la": "🇻🇦",
    "fr": "🇫🇷",
    "it": "🇮🇹",
    "es": "🇪🇸",
    "ro": "🇷🇴",
    "de": "🇩🇪",
    "nl": "🇳🇱",
    "sv": "🇸🇪",
    "ru": "🇷🇺",
    "uk": "🇺🇦",
    "bg": "🇧🇬",
    "sr": "🇷🇸",
    "be": "🇧🇾",
    "cs": "🇨🇿",
    "mk": "🇲🇰",
    "el": "🇬🇷",
    "fi": "🇫🇮",
}

COUNTRY_NAME_MAP = {
    "en": "English",
    "la": "Latin",
    "el": "Greek",
    "fr": "French",
    "it": "Italian",
    "es": "Spanish",
    "ro": "Romanian",
    "de": "German",
    "nl": "Dutch",
    "sv": "Swedish",
    "ru": "Russian",
    "uk": "Ukrainian",
    "bg": "Bulgarian",
    "sr": "Serbian",
    "be": "Belarusian",
    "cs": "Czech",
    "mk": "Macedonian",
    "fi": "Finnish",
}


_TR_GROUP_ORDER = {
    "en": 0,
    "la": 1,
    "el": 2,
    "fr": 3, "it": 3, "es": 3, "ro": 3,
    "de": 4, "nl": 4, "sv": 4, "fi": 4,
    "ru": 5,
    "uk": 6, "bg": 6, "sr": 6, "be": 6, "cs": 6, "mk": 6,
}


def _tr_sort_key(t: dict) -> tuple:
    lc = (t.get("language_code") or "").lower()
    g = _TR_GROUP_ORDER.get(lc, 99)
    return (g, t.get("language_name") or "", t.get("id") or "")


# Выбранные по умолчанию: KJV, латынь, русский, сербский, немецкий
DEFAULT_TRANSLATION_IDS = ["en_kjv", "la_cvul", "ru_rst", "sr_sdk", "de_lutd"]


def get_flag_for_translation_id(translation_id: str) -> str:
    """Флаг страны по id перевода (en_kjv -> en -> 🇬🇧)."""
    lc = ((translation_id or "").split("_", 1)[0] or "").lower()
    return FLAG_MAP.get(lc, "🌐")


def sort_key_verse_translation(tr: dict) -> tuple:
    """Ключ сортировки для блока перевода в сообщении: тот же порядок, что в выборе языков."""
    tid = tr.get("id") or ""
    lc = (tid.split("_", 1)[0] if "_" in tid else tid).lower()
    g = _TR_GROUP_ORDER.get(lc, 99)
    return (g, tr.get("name") or "", tid)


def kb_testaments() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(disp, callback_data=f"t:{tid}") for tid, disp in hierarchy.get_testaments()]
    ])


def kb_groups(testament_id: str) -> InlineKeyboardMarkup:
    rows = []
    for gkey, _ in hierarchy.get_groups(testament_id):
        rows.append([InlineKeyboardButton(gkey, callback_data=f"g:{testament_id}:{gkey}")])
    rows.append([InlineKeyboardButton("Level up", callback_data="act:up")])
    return InlineKeyboardMarkup(rows)


def kb_books(testament_id: str, group_key: str) -> InlineKeyboardMarkup:
    names = hierarchy.get_books_in_group(testament_id, group_key)
    buttons = []
    for n in names:
        bid = db.get_book_id(n)
        if bid is not None:
            buttons.append(InlineKeyboardButton(n, callback_data=f"b:{bid}"))
    # 2 per row to avoid huge lists
    rows = [buttons[i : i + 2] for i in range(0, len(buttons), 2)]
    rows.append([InlineKeyboardButton("Level up", callback_data="act:up")])
    return InlineKeyboardMarkup(rows)


def kb_translations(selected_ids: set, columns: int = 3) -> InlineKeyboardMarkup:
    trs = sorted(db.list_translations(), key=_tr_sort_key)
    buttons = []
    for t in trs:
        tid = t["id"]
        lc = (t.get("language_code") or "").lower()
        name = FLAG_MAP.get(lc, "🌐") + " " + COUNTRY_NAME_MAP.get(lc, "???")
        label = f"{name} ({t.get('translation_code') or tid})"
        if tid in selected_ids:
            label = "✓ " + label
        buttons.append(InlineKeyboardButton(label, callback_data=f"tr:{tid}"))
    rows = [buttons[i : i + columns] for i in range(0, len(buttons), columns)]
    rows.append([
        InlineKeyboardButton("Deselect all", callback_data="act:clear_all"),
        InlineKeyboardButton("Select all", callback_data="act:select_all"),
    ])
    rows.append([
        InlineKeyboardButton("Done", callback_data="act:done"),
        InlineKeyboardButton("Level up", callback_data="act:up"),
    ])
    return InlineKeyboardMarkup(rows)


def kb_verse_actions() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("Another language", callback_data="act:more_lang"),
            InlineKeyboardButton("Level up", callback_data="act:up"),
        ]
    ])


def kb_level_up_only() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("Level up", callback_data="act:up")]])


# ----- Onegin -----

# Onegin column id -> flag (reuse FLAG_MAP by language_code; easy to add more columns later)
def get_flag_for_onegin_column(column_id: str) -> str:
    """Flag for Onegin column (text_orig -> RU, text_en_* -> EN)."""
    if column_id == "text_orig":
        return FLAG_MAP.get("ru", "🇷🇺")
    if column_id.startswith("text_en_"):
        return FLAG_MAP.get("en", "🇬🇧")
    # Future: text_de_* -> de, etc.
    lc = (column_id.replace("text_", "").split("_", 1)[0] if "_" in column_id else "").lower()
    return FLAG_MAP.get(lc, "🌐")


def kb_onegin_chapters() -> InlineKeyboardMarkup:
    """2×5 Ch.0..Ch.8 + Back to commands."""
    ch_list = db.onegin_list_chapters()
    rows = []
    for i in range(0, len(ch_list), 5):
        row = [InlineKeyboardButton(label, callback_data=f"o_ch:{vo}") for vo, label in ch_list[i : i + 5]]
        rows.append(row)
    rows.append([InlineKeyboardButton("Back to commands", callback_data="o_act:back_cmd")])
    return InlineKeyboardMarkup(rows)


def kb_onegin_verses(chapter: int, page: int, total_verses: int, per_page: int = 10) -> InlineKeyboardMarkup:
    """2×5 verse buttons + Prev 10 / Next 10 + Back to chapters."""
    verses, total = db.onegin_list_verses(chapter, page, per_page)
    total_pages = (total + per_page - 1) // per_page if total else 1
    rows = []
    for i in range(0, len(verses), 5):
        row = []
        for vo, name in verses[i : i + 5]:
            label = name if len(name) <= 12 else (name[:10] + "…")
            row.append(InlineKeyboardButton(label, callback_data=f"o_v:{vo}"))
        if row:
            rows.append(row)
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("Prev 10 verses", callback_data=f"o_act:prev_v:{page - 1}"))
    if page < total_pages - 1:
        nav.append(InlineKeyboardButton("Next 10 verses", callback_data=f"o_act:next_v:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton("Back to chapters", callback_data="o_act:back_ch")])
    return InlineKeyboardMarkup(rows)


def _onegin_line_ranges(total_lines: int) -> List[Tuple[int, int]]:
    """Typical 14-line: (0,4),(4,8),(8,12),(12,14). Long: 4-line chunks."""
    if total_lines <= 0:
        return []
    if total_lines == 14:
        return [(0, 4), (4, 8), (8, 12), (12, 14)]
    ranges = []
    for start in range(0, total_lines, 4):
        end = min(start + 4, total_lines)
        ranges.append((start, end))
    return ranges


def kb_onegin_lines(
    total_lines: int, is_epigraph: bool, line_page: int = 0, per_page: int = 10
) -> InlineKeyboardMarkup:
    """Epigraph: no keyboard (caller goes to lang). Else: 2×2 fragments (1-4,5-8,9-12,13-14) + Whole verse + Back to verses; long verses paginated."""
    if is_epigraph:
        return InlineKeyboardMarkup([])
    ranges = _onegin_line_ranges(total_lines)
    if not ranges:
        return InlineKeyboardMarkup([[InlineKeyboardButton("Back to verses", callback_data="o_act:back_verses")]])
    start_idx = line_page * per_page
    chunk = ranges[start_idx : start_idx + per_page]
    rows = []
    for i in range(0, len(chunk), 2):
        row = []
        for s, e in chunk[i : i + 2]:
            row.append(InlineKeyboardButton(f"{s+1}-{e}", callback_data=f"o_ln:{s}:{e}"))
        if row:
            rows.append(row)
    if len(ranges) > 1:
        rows.append([InlineKeyboardButton("Whole verse", callback_data="o_ln:whole")])
    total_pages = (len(ranges) + per_page - 1) // per_page
    nav = []
    if line_page > 0:
        nav.append(InlineKeyboardButton("Prev 10", callback_data=f"o_act:prev_ln:{line_page - 1}"))
    if line_page < total_pages - 1:
        nav.append(InlineKeyboardButton("Next 10", callback_data=f"o_act:next_ln:{line_page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton("Back to verses", callback_data="o_act:back_verses")])
    return InlineKeyboardMarkup(rows)


def kb_onegin_lang(selected_ids: set) -> InlineKeyboardMarkup:
    """3 languages (orig, spalding, nabokov) + Done + Back to lines."""
    cols = db.onegin_column_list()
    row = []
    for c in cols:
        cid = c["id"]
        flag = get_flag_for_onegin_column(cid)
        label = f"{flag} {c['label']}"
        if cid in selected_ids:
            label = "✓ " + label
        row.append(InlineKeyboardButton(label, callback_data=f"o_lang:{cid}"))
    rows = [row] if row else []
    rows.append([
        InlineKeyboardButton("Done", callback_data="o_act:done_lang"),
        InlineKeyboardButton("Back to lines", callback_data="o_act:back_lines"),
    ])
    return InlineKeyboardMarkup(rows)


def kb_onegin_show_actions(has_prev: bool, has_next: bool) -> InlineKeyboardMarkup:
    """Prev fragment / Next fragment (if exist) + Back to verse."""
    row = []
    if has_prev:
        row.append(InlineKeyboardButton("Prev fragment", callback_data="o_act:prev_frag"))
    if has_next:
        row.append(InlineKeyboardButton("Next fragment", callback_data="o_act:next_frag"))
    if row:
        rows = [row]
    else:
        rows = []
    rows.append([InlineKeyboardButton("Back to verse", callback_data="o_act:back_verse")])
    return InlineKeyboardMarkup(rows)
