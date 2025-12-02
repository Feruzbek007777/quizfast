# -*- coding: utf-8 -*-
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

LEVELS = [
    ("A2", "lvl_a2"),
    ("B1", "lvl_b1"),
    ("B2", "lvl_b2"),
    ("C1", "lvl_c1"),
    ("MIX", "lvl_mix"),
]

def level_selector(prefix: str):
    # prefix = "quiz" or "fast" or "tr"
    kb = InlineKeyboardMarkup(row_width=3)
    btns = [InlineKeyboardButton(text=txt, callback_data=f"{prefix}:{code}") for txt, code in LEVELS]
    kb.add(*btns)
    return kb

def quiz_options(options: list, qid: str):
    # options: list[str]  (3 variants), qid = question id/hash
    kb = InlineKeyboardMarkup(row_width=3)
    kb.add(*[InlineKeyboardButton(text=o, callback_data=f"quiz_ans:{qid}:{o}") for o in options])
    kb.add(InlineKeyboardButton("⬅️ Ortga", callback_data="back:quiz"))
    return kb

def translate_inline(word: str, translation: str):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("🔊 Ovoz", callback_data=f"tr_tts:{translation}"),
        InlineKeyboardButton("⬅️ Ortga", callback_data="back:translate")
    )
    return kb

def back_only(section: str):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("⬅️ Ortga", callback_data=f"back:{section}"))
    return kb