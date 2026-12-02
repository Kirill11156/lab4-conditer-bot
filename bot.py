# бот-ассистент кондитера
# калькулятор торта + журнал заказов
import json
import math
import os
import re

from telegram import ReplyKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN_FILE = 'token.txt'
SETTINGS_FILE = 'settings.json'
JOURNAL_FILE = 'journal.json'

# сколько грамм торта на одного гостя
GRAMS_PER_GUEST = 150
# плотность бисквита, кг на литр (примерно)
DENSITY = 0.55
# высота яруса, см
TIER_HEIGHT = 8
# стандартные диаметры форм, см
DIAMETERS = [16, 18, 20, 22, 24, 26, 28, 30]

# цена за кг по типу торта, посчитал среднюю по своим заказам в analysis.py
PRICE_BY_TYPE = {'бисквитный': 1300, 'муссовый': 1400}

KEYBOARD = ReplyKeyboardMarkup(
    [['Калькулятор', 'Добавить заказ'], ['Статистика', 'Настройки']],
    resize_keyboard=True,
)


def load_json(path, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError:
        return default


def save_json(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def get_settings(user_id):
    settings = load_json(SETTINGS_FILE, {})
    key = str(user_id)
    if key not in settings:
        # настройки по умолчанию, я брал из своей статистики
        settings[key] = {'cost_kg': 1000, 'grams': GRAMS_PER_GUEST}
    return settings[key]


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
    if rest > 0 and len(tiers) < 4:
        # остаток добираем малым ярусом, но только если он заметный
        v_small = math.pi * (DIAMETERS[0] / 2) ** 2 * TIER_HEIGHT
        if rest >= 0.4 * v_small:
            tiers.append(DIAMETERS[0])
    if not tiers:
        tiers = [DIAMETERS[0]]
    return sorted(tiers)


def calc_report(guests, cake_type, s):
    weight = guests * s['grams'] / 1000  # кг
    tiers = calc_tiers(weight)
    price_kg = PRICE_BY_TYPE[cake_type]
    price = round(weight * price_kg)
    cost = round(weight * s['cost_kg'])
    lines = [
        f'Торт: {cake_type}',
        f'Гостей: {guests}',
        f'Вес торта: {weight:.1f} кг',
        'Диаметр: ' + ', '.join(f'{d} см' for d in tiers),
        f'Себестоимость: {cost} руб',
        f'Цена за кг: {price_kg} руб',
        f'Цена для заказчика: {price} руб',
        f'Маржа: {price - cost} руб',
    ]
    return '\n'.join(lines)


def parse_number(text):
    # достаем число из сообщения, если ввели "12 человек" тоже сработает
    m = re.search(r'\d+[.,]?\d*', text)
    if not m:
        raise ValueError('no number')
    return float(m.group(0).replace(',', '.'))


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        'Привет! Я помощник кондитера.\n'
        'Напиши число гостей - посчитаю торт.\n'
        'Можно сразу указать тип, например: 20 муссовый\n'
        'Или жми кнопки внизу.',
        reply_markup=KEYBOARD,
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)


async def settings_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    s = get_settings(update.effective_user.id)
    await update.message.reply_text(
        f'Себестоимость за кг: {s["cost_kg"]} руб\n'
        f'грамм на гостя: {s["grams"]}\n'
        'Цена за кг берется из моей статистики: '
        'бисквитный 1300, муссовый 1400\n\n'
        'Чтобы поменять, напиши: настройки 1000 150'
    )


async def add_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        'Напиши заказ так: 12.06.2023 Медовик 2.5 3500\n'
        '(дата название вес цена)'
    )


async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    journal = load_json(JOURNAL_FILE, {})
    mine = journal.get(str(update.effective_user.id), [])
    if not mine:
        await update.message.reply_text('Журнал пока пустой')
        return
    total = sum(o['price'] for o in mine)
    avg = total / len(mine)
    await update.message.reply_text(
        f'Заказов: {len(mine)}\nВыручка: {total} руб\nСредний чек: {round(avg)} руб'
    )


async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    uid = update.effective_user.id

    # кнопки меню
    if text == 'Калькулятор':
        await update.message.reply_text(
            'Сколько будет гостей? Напиши число, можно с типом: 20 муссовый'
        )
        return
    if text == 'Добавить заказ':
        await add_cmd(update, context)
        return
    if text == 'Статистика':
        await stats_cmd(update, context)
        return
    if text == 'Настройки':
        await settings_cmd(update, context)
        return

    # смена настроек
    if text.lower().startswith('настройки'):
        parts = text.split()
        if len(parts) != 3:
            await update.message.reply_text('Формат: настройки 1000 150')
            return
        try:
            cost_kg, grams = map(float, parts[1:3])
            if grams <= 0 or cost_kg <= 0:
                raise ValueError
        except ValueError:
            await update.message.reply_text('Надо два положительных числа')
            return
        settings = load_json(SETTINGS_FILE, {})
        settings[str(uid)] = {'cost_kg': cost_kg, 'grams': grams}
        save_json(SETTINGS_FILE, settings)
        await update.message.reply_text('Сохранил настройки')
        return

    # запись заказа: дата название вес цена
    if re.match(r'\d{2}\.\d{2}\.\d{4}', text):
        parts = text.split()
        if len(parts) < 4:
            await update.message.reply_text('Мало данных, нужно: дата название вес цена')
            return
        try:
            order = {
                'date': parts[0],
                'name': ' '.join(parts[1:-2]),
                'weight_kg': float(parts[-2].replace(',', '.')),
                'price': int(parts[-1]),
            }
            if order['weight_kg'] <= 0 or order['price'] <= 0:
                raise ValueError
        except ValueError:
            await update.message.reply_text('Вес и цена должны быть числами больше нуля')
            return
        journal = load_json(JOURNAL_FILE, {})
        journal.setdefault(str(uid), []).append(order)
        save_json(JOURNAL_FILE, journal)
        await update.message.reply_text(f'Записал: {order["name"]}, {order["weight_kg"]} кг, {order["price"]} руб')
        return

    # иначе считаем что это число гостей
    try:
        guests = parse_number(text)
    except ValueError:
        await update.message.reply_text('Не понял. Напиши число гостей, например 15')
        return
    if guests < 1 or guests > 1000:
        await update.message.reply_text('Гостей должно быть от 1 до 1000')
        return
    # если написали "20 муссовый" - берем муссовый, иначе обычный бисквитный
    cake_type = 'муссовый' if 'мусс' in text.lower() else 'бисквитный'
    await update.message.reply_text(calc_report(int(guests), cake_type, get_settings(uid)))


def main():
    if not os.path.exists(TOKEN_FILE):
        raise SystemExit('положи токен в файл token.txt')
    token = open(TOKEN_FILE, encoding='utf-8').read().strip()
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler('start', start))
    app.add_handler(CommandHandler('help', help_cmd))
    app.add_handler(CommandHandler('settings', settings_cmd))
    app.add_handler(CommandHandler('add', add_cmd))
    app.add_handler(CommandHandler('stats', stats_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))
    app.run_polling()


if __name__ == '__main__':
    main()
