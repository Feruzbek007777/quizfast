# -*- coding: utf-8 -*-
import json
from telebot import TeleBot
from telebot.types import CallbackQuery
from database.database import Database
from .text_handlers import UserHandlers

class CallbackHandlers:
    def __init__(self, bot: TeleBot, db: Database, users: UserHandlers):
        self.bot = bot
        self.db = db
        self.users = users

        @bot.callback_query_handler(func=lambda c: c.data.startswith("quiz:"))
        def choose_level(c: CallbackQuery):
            _, level_code = c.data.split(":", 1)
            self.users.on_select_level(c.message.chat.id, c.from_user.id, "quiz", level_code)
            self.bot.answer_callback_query(c.id)

        @bot.callback_query_handler(func=lambda c: c.data.startswith("fast:"))
        def choose_level_fast(c: CallbackQuery):
            _, level_code = c.data.split(":", 1)
            self.users.on_select_level(c.message.chat.id, c.from_user.id, "fast", level_code)
            self.bot.answer_callback_query(c.id)

        @bot.callback_query_handler(func=lambda c: c.data.startswith("tr:"))
        def choose_lang_pair(c: CallbackQuery):
            _, level_code = c.data.split(":", 1)
            self.users.on_select_level(c.message.chat.id, c.from_user.id, "tr", level_code)
            self.bot.answer_callback_query(c.id)

        @bot.callback_query_handler(func=lambda c: c.data.startswith("quiz_ans:"))
        def quiz_answer(c: CallbackQuery):
            # quiz_ans:<qid>:<option>
            _, qid, option = c.data.split(":", 2)
            ctx_raw = self.db.get_context(c.from_user.id)
            if not ctx_raw:
                self.bot.answer_callback_query(c.id, "Vaqt o'tdi")
                return
            ctx = json.loads(ctx_raw)
            if ctx.get("mode") != "quiz":
                self.bot.answer_callback_query(c.id)
                return
            correct = ctx.get("answer")
            self.bot.edit_message_reply_markup(c.message.chat.id, c.message.id, reply_markup=None)
            if option == correct:
                self.db.add_score(c.from_user.id, 1)
                self.bot.send_message(c.message.chat.id, "✅ To'g'ri! Sizga +1 ball berildi.")
            else:
                self.bot.send_message(c.message.chat.id, f"❌ Xato. To'g'ri javob: {correct}")
            lvl = ctx.get("level", "a2")
            self.users.start_quiz_round(c.message.chat.id, c.from_user.id, lvl)
            self.bot.answer_callback_query(c.id)

        @bot.callback_query_handler(func=lambda c: c.data.startswith("tr_tts:"))
        def tr_tts(c: CallbackQuery):
            text = c.data.split(":",1)[1]
            lang = "en" if all(ord(ch) < 128 for ch in text) else "uz"
            self.users.tts_and_send(c.message.chat.id, text, lang)
            self.bot.answer_callback_query(c.id)

        @bot.callback_query_handler(func=lambda c: c.data.startswith("back:"))
        def back_btn(c: CallbackQuery):
            section = c.data.split(":",1)[1]
            if section == "translate":
                from keyboards.inline import level_selector
                self.bot.send_message(c.message.chat.id, "Til juftligini tanlang (EN ↔ UZ):", reply_markup=level_selector("tr"))
            elif section == "quiz":
                from keyboards.inline import level_selector
                self.bot.send_message(c.message.chat.id, "Darajani tanlang:", reply_markup=level_selector("quiz"))
            elif section == "fast":
                from keyboards.inline import level_selector
                self.bot.send_message(c.message.chat.id, "Darajani tanlang:", reply_markup=level_selector("fast"))
            self.bot.answer_callback_query(c.id)