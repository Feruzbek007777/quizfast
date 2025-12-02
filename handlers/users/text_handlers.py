# -*- coding: utf-8 -*-
import json
import random
from difflib import SequenceMatcher
from telebot import TeleBot
from telebot.types import Message
from keyboards.default import main_menu_keyboard
from keyboards.inline import level_selector, translate_inline
from database.database import Database
from config import TTS_LANGS

from deep_translator import GoogleTranslator
from gtts import gTTS
import io

# Load quiz dataset once
with open("data/quiz.json", "r", encoding="utf-8") as f:
    QUIZ = json.load(f)

REACTIONS = ["👍", "🔥", "🤩", "👌", "❤️", "🥳"]

class UserHandlers:
    def __init__(self, bot: TeleBot, db: Database):
        self.bot = bot
        self.db = db

        @bot.message_handler(commands=["start"])
        def start(m: Message):
            self.db.upsert_user(m.from_user.id, m.from_user.username, m.from_user.first_name, m.from_user.last_name)
            self.db.set_mode(m.from_user.id, None)
            self.bot.send_message(
                m.chat.id,
                "Assalomu alaykum! 👋\nTanlang:",
                reply_markup=main_menu_keyboard()
            )

        @bot.message_handler(func=lambda m: m.text == "📝 Quiz")
        def quiz_menu(m: Message):
            self.db.set_mode(m.from_user.id, "quiz")
            self.bot.send_message(m.chat.id, "Darajani tanlang:", reply_markup=level_selector("quiz"))

        @bot.message_handler(func=lambda m: m.text == "⚡️ Fast Words")
        def fast_menu(m: Message):
            self.db.set_mode(m.from_user.id, "fast")
            self.bot.send_message(m.chat.id, "Darajani tanlang:", reply_markup=level_selector("fast"))

        @bot.message_handler(func=lambda m: m.text == "🌐 Translate")
        def tr_menu(m: Message):
            self.db.set_mode(m.from_user.id, "translate")
            self.bot.send_message(m.chat.id, "Til juftligini tanlang (faqat EN ↔ UZ):", reply_markup=level_selector("tr"))

        @bot.message_handler(func=lambda m: m.text == "🏆 Rating")
        def rating(m: Message):
            top = self.db.top10()
            lines = []
            for i, row in enumerate(top, start=1):
                uid, uname, first, last, score = row
                name = f"@{uname}" if uname else (first or str(uid))
                lines.append(f"{i}. {name}: {score} ball")
            me = self.db.user_rank(m.from_user.id)
            me_line = "\n" + (f"Siz: 🥇 #{me[0]} | {me[1]} ball" if me else "Siz hali ro'yxatdan o'tmagansiz")
            self.bot.send_message(m.chat.id, "Top 10:\n" + "\n".join(lines) + me_line)

        # Translate or FastWords text handler
        @bot.message_handler(func=lambda msg: bool(getattr(msg, "text", None)) and not msg.text.startswith("/"))
        def any_text(msg: Message):
            user = self.db.get_user(msg.from_user.id)
            if not user:
                return
            mode = user[6]
            if mode == "translate":
                pair = user[7] or "uz-en"
                src, dest = pair.split("-")
                try:
                    tr = GoogleTranslator(source=src, target=dest).translate(msg.text)
                except Exception:
                    tr = GoogleTranslator(source="auto", target=dest).translate(msg.text)
                response = f"So'z: {msg.text}\nTarjima: {tr}"
                self.bot.send_message(msg.chat.id, response, reply_markup=translate_inline(msg.text, tr))
            elif mode == "fast":
                ctx = self.db.get_context(msg.from_user.id)
                if not ctx:
                    return
                try:
                    ctx = json.loads(ctx)
                except Exception:
                    return
                if ctx.get("mode") != "fast":
                    return
                correct = ctx.get("answer")  # expected uz translation
                ratio = SequenceMatcher(None, (msg.text or "").lower().strip(), correct.lower().strip()).ratio()
                if ratio >= 0.85:
                    self.db.add_score(msg.from_user.id, 1)
                    self.bot.send_message(msg.chat.id, f"✅ To'g'ri! Sizga +1 ball berildi. {random.choice(REACTIONS)}")
                else:
                    self.bot.send_message(msg.chat.id, f"❌ Xato. To'g'ri javob: {correct}")
                self._send_fast_question(msg.chat.id, msg.from_user.id, level=ctx.get("level"))
            else:
                pass

    # --- Helpers ---
    def _pick_word(self, level: str):
        import random
        pool = []
        if level == "mix":
            for lv in ["a2","b1","b2","c1"]:
                pool.extend(QUIZ[lv])
        else:
            pool = QUIZ[level]
        return random.choice(pool)

    def start_quiz_round(self, chat_id: int, user_id: int, level: str):
        q = self._pick_word(level)
        opts = q["options"][:]
        random.shuffle(opts)
        qid = f"{q['en']}|{q['uz']}"
        from keyboards.inline import quiz_options
        self.bot.send_message(chat_id, f"{q['en']} — ?", reply_markup=quiz_options(opts, qid))
        ctx = {"mode":"quiz", "level": level, "answer": q["uz"], "qid": qid}
        self.db.set_context(user_id, json.dumps(ctx, ensure_ascii=False))

    def _send_fast_question(self, chat_id: int, user_id: int, level: str):
        q = self._pick_word(level)
        self.bot.send_message(chat_id, f"{q['en']} — tarjima qiling (UZ):")
        ctx = {"mode":"fast", "level": level, "answer": q["uz"]}
        self.db.set_context(user_id, json.dumps(ctx, ensure_ascii=False))

    def on_select_level(self, chat_id: int, user_id: int, which: str, level_code: str):
        if which == "quiz":
            self.db.set_level(user_id, level_code.replace("lvl_", ""))
            self.db.set_mode(user_id, "quiz")
            self.start_quiz_round(chat_id, user_id, level=self._normalize(level_code))
        elif which == "fast":
            self.db.set_level(user_id, level_code.replace("lvl_", ""))
            self.db.set_mode(user_id, "fast")
            self._send_fast_question(chat_id, user_id, level=self._normalize(level_code))
        elif which == "tr":
            mapping = {"lvl_a2":"uz-en","lvl_b1":"en-uz","lvl_b2":"uz-en","lvl_c1":"en-uz","lvl_mix":"uz-en"}
            self.db.set_lang_pair(user_id, mapping.get(level_code, "uz-en"))
            self.db.set_mode(user_id, "translate")
            pair = mapping.get(level_code, "uz-en").upper().replace("-", " → ")
            self.bot.send_message(chat_id, f"✅ Tarjima juftligi tanlandi: {pair}. Matn yuboring.")

    def _normalize(self, level_code: str) -> str:
        code = level_code.replace("lvl_","")
        return code if code in ("a2","b1","b2","c1","mix") else "a2"

    def tts_and_send(self, chat_id: int, text: str, lang: str):
        try:
            buf = io.BytesIO()
            gTTS(text=text, lang=TTS_LANGS.get(lang, lang)).write_to_fp(buf)
            buf.seek(0)
            self.bot.send_voice(chat_id, buf)
        except Exception as e:
            self.bot.send_message(chat_id, f"🔇 Ovoz yaratib bo'lmadi: {e}")