# -*- coding: utf-8 -*-
import os
from telebot import TeleBot
from config import BOT_TOKEN
from database.database import Database
from handlers.users.text_handlers import UserHandlers
from handlers.users.callbacks import CallbackHandlers

bot = TeleBot(BOT_TOKEN, parse_mode='HTML', num_threads=4)

db = Database()
users = UserHandlers(bot, db)
callbacks = CallbackHandlers(bot, db, users)

if __name__ == "__main__":
    print("Bot is running...")
    bot.infinity_polling(skip_pending=True, timeout=20)