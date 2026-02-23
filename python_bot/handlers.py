"""Verse flow: testament -> group -> book -> chapter -> verse -> translation(s) -> show. Level up / Another language."""

from telegram import Update, BotCommand
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from . import db
from .keyboards import (
    kb_testaments,
    kb_groups,
    kb_books,
    kb_translations,
    kb_verse_actions,
    kb_level_up_only,
    kb_onegin_chapters,
    kb_onegin_verses,
    kb_onegin_lines,
    kb_onegin_lang,
    kb_onegin_show_actions,
    get_flag_for_onegin_column,
    _onegin_line_ranges,
    DEFAULT_TRANSLATION_IDS,
    get_flag_for_translation_id,
    sort_key_verse_translation,
)

def _esc(s: str) -> str:
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _ctx(ud: dict) -> dict:
    return ud.setdefault("verse_ctx", {})


def _step(ud: dict) -> str:
    return ud.get("step", "")


# ----- /start, /bible_verse, /onegin_verse -----


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.effective_message
    if not msg:
        return
    # Set command menu so /start, /bible_verse, /onegin_verse show in Telegram
    try:
        await context.bot.set_my_commands([
            BotCommand("start", "Open menu"),
            BotCommand("bible_verse", "Get a Bible verse"),
            BotCommand("onegin_verse", "Get a Eugene Onegin fragment"),
        ])
    except Exception:
        pass
    await msg.reply_text(
        "Use /bible_verse to get a Bible verse.\nUse /onegin_verse to get a Eugene Onegin fragment."
    )


async def bible_verse_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data["step"] = "testament"
    context.user_data["verse_ctx"] = {}
    await update.message.reply_text("Select testament.", reply_markup=kb_testaments())


async def onegin_verse_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data["step"] = "onegin_chapter"
    context.user_data["onegin_ctx"] = {}
    await update.message.reply_text(
        "Eugene Onegin — select chapter.",
        reply_markup=kb_onegin_chapters(),
    )


# ----- callbacks: Bible (t: g: b: tr: act:) + Onegin (o_*) -----


async def callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    await q.answer()
    data = (q.data or "").strip()
    ud = context.user_data
    step = _step(ud)

    if data.startswith("o_"):
        await _onegin_callback(update, context, data, ud, step)
        return

    ctx = _ctx(ud)
    if data == "act:up":
        await _level_up(update, context, ud, ctx, step)
        return
    if data == "act:done":
        await _act_done(update, context, ud, ctx, step)
        return
    if data == "act:more_lang":
        await _act_more_lang(update, context, ud, ctx, step)
        return
    if data == "act:clear_all" and step == "translation":
        ctx["translation_ids"] = []
        await q.edit_message_reply_markup(reply_markup=kb_translations(set()))
        return
    if data == "act:select_all" and step == "translation":
        all_ids = [t["id"] for t in db.list_translations()]
        ctx["translation_ids"] = all_ids
        await q.edit_message_reply_markup(reply_markup=kb_translations(set(all_ids)))
        return

    parts = data.split(":", 2)
    if parts[0] == "t" and len(parts) >= 2:
        tid = parts[1]
        ctx["testament"] = tid
        for k in ("group", "book_name", "book_id", "chapter", "verse", "translation_ids"):
            ctx.pop(k, None)
        ud["step"] = "group"
        await q.edit_message_text("Select group.", reply_markup=kb_groups(tid))
        return

    if parts[0] == "g" and len(parts) >= 3:
        tid, gkey = parts[1], parts[2]
        ctx["testament"] = tid
        ctx["group"] = gkey
        for k in ("book_name", "book_id", "chapter", "verse", "translation_ids"):
            ctx.pop(k, None)
        ud["step"] = "book"
        await q.edit_message_text("Select book.", reply_markup=kb_books(tid, gkey))
        return

    if parts[0] == "b" and len(parts) >= 2:
        try:
            bid = int(parts[1])
        except ValueError:
            return
        name = db.get_book_name(bid)
        if not name:
            return
        ctx["book_id"] = bid
        ctx["book_name"] = name
        for k in ("chapter", "verse", "translation_ids"):
            ctx.pop(k, None)
        ud["step"] = "chapter"
        max_c = db.get_max_chapter(name)
        cap = max_c or "?"
        await q.edit_message_text(
            f"Enter chapter (1–{cap} for {name}).",
            reply_markup=kb_level_up_only(),
        )
        return

    if parts[0] == "tr" and len(parts) >= 2:
        tid = parts[1]
        ids = ctx.get("translation_ids") or []
        if tid in ids:
            ids = [x for x in ids if x != tid]
        else:
            ids = ids + [tid]
        ctx["translation_ids"] = ids
        await q.edit_message_reply_markup(reply_markup=kb_translations(set(ids)))
        return


async def _level_up(update: Update, context: ContextTypes.DEFAULT_TYPE, ud: dict, ctx: dict, step: str) -> None:
    q = update.callback_query
    if step == "show":
        ud["step"] = "translation"
        ctx["translation_ids"] = ctx.get("translation_ids") or []
        await q.edit_message_text("Select translation(s).", reply_markup=kb_translations(set(ctx["translation_ids"])))
        return
    if step == "translation":
        ctx.pop("translation_ids", None)
        ctx.pop("verse", None)
        ud["step"] = "verse"
        name, ch = ctx.get("book_name"), ctx.get("chapter")
        max_v = db.get_max_verse(name, ch) if name and ch is not None else None
        cap = max_v or "?"
        await q.edit_message_text(
            f"Enter verse (1–{cap} for {name} {ch}).",
            reply_markup=kb_level_up_only(),
        )
        return
    if step == "verse":
        ctx.pop("verse", None)
        ctx.pop("translation_ids", None)
        ctx.pop("chapter", None)
        ud["step"] = "chapter"
        name = ctx.get("book_name")
        max_c = db.get_max_chapter(name) if name else None
        cap = max_c or "?"
        await q.edit_message_text(
            f"Enter chapter (1–{cap} for {name}).",
            reply_markup=kb_level_up_only(),
        )
        return
    if step == "chapter":
        ctx.pop("chapter", None)
        ctx.pop("verse", None)
        ud["step"] = "book"
        tid, gkey = ctx.get("testament"), ctx.get("group")
        await q.edit_message_text("Select book.", reply_markup=kb_books(tid, gkey))
        return
    if step == "book":
        ctx.pop("book_id", None)
        ctx.pop("book_name", None)
        ud["step"] = "group"
        tid = ctx.get("testament")
        await q.edit_message_text("Select group.", reply_markup=kb_groups(tid))
        return
    if step == "group":
        ctx.pop("group", None)
        ud["step"] = "testament"
        await q.edit_message_text("Select testament.", reply_markup=kb_testaments())
        return
    if step == "testament":
        await q.edit_message_text("Select testament.", reply_markup=kb_testaments())
        return


async def _act_done(update: Update, context: ContextTypes.DEFAULT_TYPE, ud: dict, ctx: dict, step: str) -> None:
    q = update.callback_query
    if step != "translation":
        return
    ids = ctx.get("translation_ids") or []
    if len(ids) < 1:
        await q.answer("Pick at least one translation.", show_alert=True)
        return
    name, ch, v = ctx.get("book_name"), ctx.get("chapter"), ctx.get("verse")
    if name is None or ch is None or v is None:
        await q.answer("Error: missing book/chapter/verse.", show_alert=True)
        return
    row = db.get_verse(name, ch, v, ids)
    if not row:
        await q.answer("Verse not found.", show_alert=True)
        return
    blocks = [f"<b>{_esc(row['reference'])}</b>\n\n"]
    for tr in sorted(row["translations"], key=sort_key_verse_translation):
        flag = get_flag_for_translation_id(tr.get("id") or "")
        blocks.append(f"<b>{flag} {_esc(tr['name'])}</b>\n{_esc(tr['text'])}\n\n")
    ud["step"] = "show"
    await q.edit_message_text("".join(blocks), parse_mode=ParseMode.HTML, reply_markup=kb_verse_actions())


async def _act_more_lang(update: Update, context: ContextTypes.DEFAULT_TYPE, ud: dict, ctx: dict, step: str) -> None:
    if step != "show":
        return
    q = update.callback_query
    ud["step"] = "translation"
    ids = ctx.get("translation_ids") or []
    await q.edit_message_text("Select translation(s).", reply_markup=kb_translations(set(ids)))


# ----- Onegin callback flow -----


def _onegin_ctx(ud: dict) -> dict:
    return ud.setdefault("onegin_ctx", {})


async def _onegin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE, data: str, ud: dict, step: str) -> None:
    q = update.callback_query
    oc = _onegin_ctx(ud)

    if data == "o_act:back_cmd":
        ud.pop("step", None)
        ud.pop("onegin_ctx", None)
        await q.edit_message_text(
            "Use /bible_verse to get a Bible verse.\nUse /onegin_verse to get a Eugene Onegin fragment."
        )
        return

    if data == "o_act:back_ch":
        ud["step"] = "onegin_chapter"
        oc.clear()
        await q.edit_message_text("Eugene Onegin — select chapter.", reply_markup=kb_onegin_chapters())
        return

    if data.startswith("o_ch:") and len(data) > 5:
        try:
            ch = int(data[5:])
        except ValueError:
            return
        if ch < 0 or ch > 8:
            return
        oc["chapter"] = ch
        oc["verse_page"] = 0
        ud["step"] = "onegin_verses"
        verses, total = db.onegin_list_verses(ch, 0, 10)
        total_pages = (total + 9) // 10 if total else 1
        await q.edit_message_text(
            f"Ch.{ch} — select verse (page 1/{total_pages}).",
            reply_markup=kb_onegin_verses(ch, 0, total, 10),
        )
        return

    if data.startswith("o_act:prev_v:") or data.startswith("o_act:next_v:"):
        if step != "onegin_verses":
            return
        try:
            page = int(data.split(":")[-1])
        except ValueError:
            return
        ch = oc.get("chapter", 0)
        verses, total = db.onegin_list_verses(ch, page, 10)
        total_pages = (total + 9) // 10 if total else 1
        oc["verse_page"] = page
        await q.edit_message_text(
            f"Ch.{ch} — select verse (page {page + 1}/{total_pages}).",
            reply_markup=kb_onegin_verses(ch, page, total, 10),
        )
        return

    if data == "o_act:back_verses":
        ch = oc.get("chapter", 0)
        page = oc.get("verse_page", 0)
        ud["step"] = "onegin_verses"
        verses, total = db.onegin_list_verses(ch, page, 10)
        total_pages = (total + 9) // 10 if total else 1
        await q.edit_message_text(
            f"Ch.{ch} — select verse (page {page + 1}/{total_pages}).",
            reply_markup=kb_onegin_verses(ch, page, total, 10),
        )
        return

    if data.startswith("o_v:") and len(data) > 4:
        if step != "onegin_verses":
            return
        try:
            verse_order = int(data[4:])
        except ValueError:
            return
        ch = oc.get("chapter", 0)
        info = db.onegin_get_verse(ch, verse_order)
        if not info:
            await q.answer("Verse not found.", show_alert=True)
            return
        oc["verse_order"] = verse_order
        oc["verse_id"] = info["verse_id"]
        oc["verse_name"] = info["verse_name"]
        oc["total_lines"] = info["total_lines"]
        oc["is_epigraph"] = info["is_epigraph"]
        oc["line_page"] = 0
        if info["is_epigraph"]:
            oc["line_start"], oc["line_end"] = 0, info["total_lines"]
            oc["line_ranges"] = [(0, info["total_lines"])]
            oc["line_range_index"] = 0
            oc["lang_ids"] = [c["id"] for c in db.onegin_column_list()]
            ud["step"] = "onegin_lang"
            await q.edit_message_text(
                f"Ch.{ch} · {info['verse_name']} — select language(s).",
                reply_markup=kb_onegin_lang(set(oc["lang_ids"])),
            )
            return
        ud["step"] = "onegin_lines"
        oc["line_ranges"] = _onegin_line_ranges(info["total_lines"])
        await q.edit_message_text(
            f"Ch.{ch} · {info['verse_name']} — select lines (1–{info['total_lines']}).",
            reply_markup=kb_onegin_lines(info["total_lines"], False, 0, 10),
        )
        return

    if data.startswith("o_act:prev_ln:") or data.startswith("o_act:next_ln:"):
        if step != "onegin_lines":
            return
        try:
            line_page = int(data.split(":")[-1])
        except ValueError:
            return
        oc["line_page"] = line_page
        total_lines = oc.get("total_lines", 0)
        await q.edit_message_text(
            f"Ch.{oc.get('chapter', 0)} · {oc.get('verse_name', '')} — select lines.",
            reply_markup=kb_onegin_lines(total_lines, False, line_page, 10),
        )
        return

    if data.startswith("o_ln:"):
        if step != "onegin_lines":
            return
        ch = oc.get("chapter", 0)
        verse_name = oc.get("verse_name", "")
        total_lines = oc.get("total_lines", 0)
        line_ranges = oc.get("line_ranges", [])
        if data == "o_ln:whole":
            oc["line_start"], oc["line_end"] = 0, total_lines
            oc["line_range_index"] = 0
        else:
            part = data[5:]
            try:
                start, end = map(int, part.split(":"))
            except ValueError:
                return
            oc["line_start"], oc["line_end"] = start, end
            idx = next((i for i, (a, b) in enumerate(line_ranges) if a == start and b == end), 0)
            oc["line_range_index"] = idx
        oc["lang_ids"] = [c["id"] for c in db.onegin_column_list()]
        ud["step"] = "onegin_lang"
        await q.edit_message_text(
            f"Ch.{ch} · {verse_name} — select language(s).",
            reply_markup=kb_onegin_lang(set(oc["lang_ids"])),
        )
        return

    if data.startswith("o_lang:"):
        if step != "onegin_lang":
            return
        cid = data[7:]
        ids = set(oc.get("lang_ids", []))
        if cid in ids:
            ids = ids - {cid}
        else:
            ids = ids | {cid}
        oc["lang_ids"] = list(ids)
        await q.edit_message_reply_markup(reply_markup=kb_onegin_lang(ids))
        return

    if data == "o_act:done_lang":
        if step != "onegin_lang":
            return
        ids = oc.get("lang_ids") or []
        if not ids:
            await q.answer("Pick at least one language.", show_alert=True)
            return
        verse_id = oc.get("verse_id")
        line_start = oc.get("line_start", 0)
        line_end = oc.get("line_end", 0)
        fragment = db.onegin_get_fragment(verse_id, line_start, line_end, ids)
        ch = oc.get("chapter", 0)
        verse_name = oc.get("verse_name", "")
        line_ranges = oc.get("line_ranges", [])
        idx = oc.get("line_range_index", 0)
        title = f"Eugene Onegin — Ch.{ch} · {verse_name}"
        if line_end - line_start < (oc.get("total_lines") or 0):
            title += f" (lines {line_start + 1}–{line_end})"
        blocks = [f"<b>{_esc(title)}</b>\n\n"]
        for col_id in ids:
            lines = fragment.get(col_id, [])
            flag = get_flag_for_onegin_column(col_id)
            cols = db.onegin_column_list()
            label = next((c["label"] for c in cols if c["id"] == col_id), col_id)
            blocks.append(f"<b>{flag} {_esc(label)}</b>\n")
            blocks.append("\n".join(_esc(ln) for ln in lines) + "\n\n")
        ud["step"] = "onegin_show"
        has_prev = idx > 0
        has_next = idx < len(line_ranges) - 1 if line_ranges else False
        await q.edit_message_text(
            "".join(blocks),
            parse_mode=ParseMode.HTML,
            reply_markup=kb_onegin_show_actions(has_prev, has_next),
        )
        return

    if data == "o_act:back_lines":
        if step != "onegin_lang":
            return
        ch = oc.get("chapter", 0)
        if oc.get("is_epigraph"):
            page = oc.get("verse_page", 0)
            ud["step"] = "onegin_verses"
            verses, total = db.onegin_list_verses(ch, page, 10)
            total_pages = (total + 9) // 10 if total else 1
            await q.edit_message_text(
                f"Ch.{ch} — select verse (page {page + 1}/{total_pages}).",
                reply_markup=kb_onegin_verses(ch, page, total, 10),
            )
        else:
            ud["step"] = "onegin_lines"
            total_lines = oc.get("total_lines", 0)
            line_page = oc.get("line_page", 0)
            await q.edit_message_text(
                f"Ch.{ch} · {oc.get('verse_name', '')} — select lines.",
                reply_markup=kb_onegin_lines(total_lines, False, line_page, 10),
            )
        return

    if data == "o_act:prev_frag":
        if step != "onegin_show":
            return
        line_ranges = oc.get("line_ranges", [])
        idx = oc.get("line_range_index", 0)
        if idx <= 0:
            return
        idx -= 1
        oc["line_range_index"] = idx
        start, end = line_ranges[idx]
        oc["line_start"], oc["line_end"] = start, end
        ids = oc.get("lang_ids") or []
        verse_id = oc.get("verse_id")
        fragment = db.onegin_get_fragment(verse_id, start, end, ids)
        ch = oc.get("chapter", 0)
        verse_name = oc.get("verse_name", "")
        title = f"Eugene Onegin — Ch.{ch} · {verse_name} (lines {start + 1}–{end})"
        blocks = [f"<b>{_esc(title)}</b>\n\n"]
        for col_id in ids:
            lines = fragment.get(col_id, [])
            flag = get_flag_for_onegin_column(col_id)
            cols = db.onegin_column_list()
            label = next((c["label"] for c in cols if c["id"] == col_id), col_id)
            blocks.append(f"<b>{flag} {_esc(label)}</b>\n")
            blocks.append("\n".join(_esc(ln) for ln in lines) + "\n\n")
        has_prev = idx > 0
        has_next = idx < len(line_ranges) - 1
        await q.edit_message_text(
            "".join(blocks),
            parse_mode=ParseMode.HTML,
            reply_markup=kb_onegin_show_actions(has_prev, has_next),
        )
        return

    if data == "o_act:next_frag":
        if step != "onegin_show":
            return
        line_ranges = oc.get("line_ranges", [])
        idx = oc.get("line_range_index", 0)
        if idx >= len(line_ranges) - 1:
            return
        idx += 1
        oc["line_range_index"] = idx
        start, end = line_ranges[idx]
        oc["line_start"], oc["line_end"] = start, end
        ids = oc.get("lang_ids") or []
        verse_id = oc.get("verse_id")
        fragment = db.onegin_get_fragment(verse_id, start, end, ids)
        ch = oc.get("chapter", 0)
        verse_name = oc.get("verse_name", "")
        title = f"Eugene Onegin — Ch.{ch} · {verse_name} (lines {start + 1}–{end})"
        blocks = [f"<b>{_esc(title)}</b>\n\n"]
        for col_id in ids:
            lines = fragment.get(col_id, [])
            flag = get_flag_for_onegin_column(col_id)
            cols = db.onegin_column_list()
            label = next((c["label"] for c in cols if c["id"] == col_id), col_id)
            blocks.append(f"<b>{flag} {_esc(label)}</b>\n")
            blocks.append("\n".join(_esc(ln) for ln in lines) + "\n\n")
        has_prev = idx > 0
        has_next = idx < len(line_ranges) - 1
        await q.edit_message_text(
            "".join(blocks),
            parse_mode=ParseMode.HTML,
            reply_markup=kb_onegin_show_actions(has_prev, has_next),
        )
        return

    if data == "o_act:back_verse":
        if step != "onegin_show":
            return
        ch = oc.get("chapter", 0)
        if oc.get("is_epigraph"):
            page = oc.get("verse_page", 0)
            ud["step"] = "onegin_verses"
            verses, total = db.onegin_list_verses(ch, page, 10)
            total_pages = (total + 9) // 10 if total else 1
            await q.edit_message_text(
                f"Ch.{ch} — select verse (page {page + 1}/{total_pages}).",
                reply_markup=kb_onegin_verses(ch, page, total, 10),
            )
        else:
            ud["step"] = "onegin_lines"
            total_lines = oc.get("total_lines", 0)
            line_page = oc.get("line_page", 0)
            await q.edit_message_text(
                f"Ch.{ch} · {oc.get('verse_name', '')} — select lines.",
                reply_markup=kb_onegin_lines(total_lines, False, line_page, 10),
            )
        return


# ----- message: chapter, verse -----


async def message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    ud = context.user_data
    step = _step(ud)
    if step not in ("chapter", "verse"):
        # Fallback: reply so bot always responds (e.g. if user typed "start" without /)
        if update.message:
            await update.message.reply_text(
                "Use /start for the menu.\n/bible_verse — Bible verse.\n/onegin_verse — Eugene Onegin fragment."
            )
        return
    text = (update.message.text or "").strip()
    try:
        n = int(text)
    except ValueError:
        await update.message.reply_text("Enter a number.")
        return
    if n < 1:
        await update.message.reply_text("Enter a positive number.")
        return

    ctx = _ctx(ud)
    name = ctx.get("book_name")

    if step == "chapter":
        max_c = db.get_max_chapter(name) if name else None
        if max_c is None or n > max_c:
            await update.message.reply_text(f"Enter a chapter between 1 and {max_c or '?'} for {name}.")
            return
        ctx["chapter"] = n
        ctx.pop("verse", None)
        ud["step"] = "verse"
        max_v = db.get_max_verse(name, n)
        cap = max_v or "?"
        await update.message.reply_text(
            f"Enter verse (1–{cap} for {name} {n}).",
            reply_markup=kb_level_up_only(),
        )
        return

    if step == "verse":
        ch = ctx.get("chapter")
        max_v = db.get_max_verse(name, ch) if name and ch is not None else None
        if max_v is None or n > max_v:
            await update.message.reply_text(f"Enter a verse between 1 and {max_v or '?'} for {name} {ch}.")
            return
        ctx["verse"] = n
        ctx["translation_ids"] = list(DEFAULT_TRANSLATION_IDS)
        ud["step"] = "translation"
        await update.message.reply_text("Select translation(s).", reply_markup=kb_translations(set(ctx["translation_ids"])))
