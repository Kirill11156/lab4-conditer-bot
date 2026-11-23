# -*- coding: utf-8 -*-
# бот-ассистент кондитера
# калькулятор торта
import math
import os
import re

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN_FILE = 'token.txt'

# сколько грамм торта на одного гостя
GRAMS_PER_GUEST = 150
# плотность бисквита, кг на литр (примерно)
DENSITY = 0.55
# высота яруса, см
TIER_HEIGHT = 8
# стандартные диаметры форм, см
DIAMETERS = [16, 18, 20, 22, 24, 26, 28, 30]

# цены по умолчанию, потом вынесу в настройки
PRICE_KG = 1300
COST_KG = 1000


def calc_tiers(weight_kg):
    # объем который нужен, в см^3
    need_cm3 = weight_kg / DENSITY * 1000
    tiers = []
    rest = need_cm3
    for d in reversed(DIAMETERS):
        v = math.pi * (d / 2) ** 2 * TIER_HEIGHT
        while rest >= v and len(tiers) < 4:
            tiers.append(d)
            rest -= v
        if len(tiers) >= 4:
            break
    if not tiers:
        tiers = [DIAMETERS[0]]
    return sorted(tiers)


def calc_report(guests):
    weight = guests * GRAMS_PER_GUEST / 1000  # кг
    tiers = calc_tiers(weight)
    price = round(weight * PRICE_KG)
    cost = round(weight * COST_KG)
    lines = [
        f'Гостей: {guests}',
        f'Вес торта: {weight:.1f} кг',
        'Ярусы: ' + ', '.join(f'{d} см' for d in tiers),
        f'Себестоимость: {cost} руб',
        f'Цена для заказчика: {price} руб',
        f'Маржа: {price - cost} руб',
    ]
    return '\n'.join(lines)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        'Привет! Я помощник кондитера.\n'
        'Напиши число гостей - посчитаю торт.\n'
        '/help - справка'
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text('Просто напиши сколько гостей будет, например 15')


async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    m = re.search(r'\d+', text)
    if not m:
        await update.message.reply_text('Не понял. Напиши число гостей, например 15')
        return
    guests = int(m.group(0))
    if guests < 1 or guests > 1000:
        await update.message.reply_text('Гостей должно быть от 1 до 1000')
        return
    await update.message.reply_text(calc_report(guests))


def main():
    if not os.path.exists(TOKEN_FILE):
        raise SystemExit('положи токен в файл token.txt')
    token = open(TOKEN_FILE, encoding='utf-8').read().strip()
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler('start', start))
    app.add_handler(CommandHandler('help', help_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))
    app.run_polling()


if __name__ == '__main__':
    main()
