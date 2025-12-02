# -*- coding: utf-8 -*-
from telebot.types import ReplyKeyboardMarkup, KeyboardButton

def main_menu_keyboard():
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(
        KeyboardButton("📝 Quiz"),
        KeyboardButton("⚡️ Fast Words"),
        KeyboardButton("🌐 Translate"),
        KeyboardButton("🏆 Rating"),
    )
    return kb