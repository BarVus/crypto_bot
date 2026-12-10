start_text = (
    "👋 Привет, {name}!\n\n"
    "Я — CryptoMarket Bot 🤖\n"
    "Анализирую рынок через Bybit: спот и фьючерсы.\n\n"
    "Выбери раздел ниже 👇"
)

help_text = (
    "🆘 <b>Помощь</b>\n\n"
    "/start — главное меню\n"
    "/help — эта справка\n"
    "/news — новости крипты\n\n"
    "💡 Внутри меню есть кнопки — так быстрее."
)

menu_text = "📊 <b>Главное меню</b>\nВыбери, что тебя интересует:"

spot_text = "📈 <b>Спотовый рынок Bybit</b>\nВыбери действие:"
futures_text = "📉 <b>Фьючерсы Bybit (USDT Perpetual)</b>\nВыбери действие:"

news_loading = "⏳ Загружаю свежие новости..."
news_error = "⚠️ Не удалось загрузить новости. Попробуй позже."

spot_top_loading = "⏳ Считаю топ по объёму..."
spot_price_prompt = "✍️ Напиши тикер монеты (например: <code>BTC</code>, <code>ETH</code>):"
price_not_found = "⚠️ Монета <b>{symbol}</b> не найдена на Bybit.\nПроверь тикер."

def fmt_price(t: dict) -> str:
    return (
        f"💰 <b>{t['symbol']}</b>\n\n"
        f"Цена: <b>${float(t['lastPrice']):,.4f}</b>\n"
        f"24ч изм.: <b>{float(t['price24hPcnt'])*100:+.2f}%</b>\n"
        f"24ч макс: ${float(t['highPrice24h']):,.4f}\n"
        f"24ч мин: ${float(t['lowPrice24h']):,.4f}\n"
        f"Объём 24ч: ${float(t['turnover24h']):,.0f}"
    )

def fmt_top(lst: list, category: str = "spot") -> str:
    lines = [f"🔥 <b>Топ-10 ({category}) по объёму</b>\n"]
    for i, t in enumerate(lst, 1):
        pct = float(t.get("price24hPcnt", 0)) * 100
        arrow = "🟢" if pct >= 0 else "🔴"
        lines.append(
            f"{i}. <b>{t['symbol']}</b> — ${float(t['lastPrice']):,.4f} "
            f"{arrow} {pct:+.2f}%"
        )
    return "\n".join(lines)

def fmt_funding(t: dict) -> str:
    fr = float(t.get("fundingRate", 0)) * 100
    oi = float(t.get("openInterest", 0))
    return (
        f"💵 <b>{t['symbol']} — Funding Rate</b>\n\n"
        f"Ставка: <b>{fr:+.4f}%</b>\n"
        f"Open Interest: <b>{oi:,.0f}</b>\n"
        f"Цена: ${float(t['lastPrice']):,.4f}\n"
        f"24ч изм.: {float(t['price24hPcnt'])*100:+.2f}%"
    )