# -*- coding: utf-8 -*-
# бот-ассистент кондитера
# пока только заготовка
import os

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN_FILE = 'token.txt'


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        'Привет! Я помощник кондитера.\n'
        'Пока умею только здороваться :)'
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)


def main():
    if not os.path.exists(TOKEN_FILE):
        raise SystemExit('положи токен в файл token.txt')
    token = open(TOKEN_FILE, encoding='utf-8').read().strip()
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler('start', start))
    app.add_handler(CommandHandler('help', help_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, help_cmd))
    app.run_polling()


if __name__ == '__main__':
    main()
