from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 Сканер рынка", callback_data="menu:scanner")],
        [InlineKeyboardButton(text="📈 Спот", callback_data="menu:spot"),
         InlineKeyboardButton(text="📉 Фьючерсы", callback_data="menu:futures")],
        [InlineKeyboardButton(text="📰 Новости", callback_data="menu:news")],
    ])

def spot_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 График монеты", callback_data="spot:chart")],
        [InlineKeyboardButton(text="🔥 Топ-10 по объёму", callback_data="spot:top")],
        [InlineKeyboardButton(text="💰 Цена монеты", callback_data="spot:price")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:main")],
    ])

def futures_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 График фьючерса", callback_data="fut:chart")],
        [InlineKeyboardButton(text="💵 Funding Rate", callback_data="fut:funding")],
        [InlineKeyboardButton(text="📊 Open Interest", callback_data="fut:oi")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:main")],
    ])

def back_to_main():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ В меню", callback_data="menu:main")],
    ])

def chart_timeframe_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="5 минут", callback_data="tf:5")],
        [InlineKeyboardButton(text="15 минут", callback_data="tf:15"),
         InlineKeyboardButton(text="1 час", callback_data="tf:60")],
        [InlineKeyboardButton(text="4 часа", callback_data="tf:240"),
         InlineKeyboardButton(text="1 день", callback_data="tf:D")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:main")],
    ])

def chart_limit_menu(timeframe: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="50 свечей", callback_data=f"lim:50:{timeframe}"),
         InlineKeyboardButton(text="100 свечей", callback_data=f"lim:100:{timeframe}")],
        [InlineKeyboardButton(text="200 свечей", callback_data=f"lim:200:{timeframe}")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:main")],
    ])