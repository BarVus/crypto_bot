from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from services.bybit import get_top_symbols
from services.analytics import calculate_volatility
from services.news import fetch_fear_and_greed

from services.analytics import scan_rsi_opportunities, calculate_rsi
from services.bybit import get_kline, get_top_symbols
from aiogram.utils.chat_action import ChatActionSender  # Для индикатора "печатает"

from textes import *
from keyboards import *
from services.bybit import get_ticker, get_top_symbols, get_funding_rate, get_open_interest
from services.news import fetch_news
from services.analytics import get_market_analysis

from services.charts import generate_candle_chart
from services.bybit import get_kline

from keyboards import chart_timeframe_menu, chart_limit_menu

from services.bybit import SymbolNotFoundError

router = Router()

class PriceForm(StatesGroup):
    waiting_symbol = State()

class ChartForm(StatesGroup):
    waiting_timeframe = State()
    waiting_limit = State()

@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        start_text.format(name=message.from_user.first_name or "трейдер"),
        reply_markup=main_menu(),
    )

@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(help_text)

@router.message(Command("news"))
async def cmd_news(message: Message):
    msg = await message.answer(news_loading)
    items = await fetch_news(5)
    if not items:
        return await msg.edit_text(news_error)
    lines = ["📰 <b>Свежие новости крипты</b>\n"]
    for n in items:
        lines.append(f"• <a href='{n['link']}'>{n['title']}</a>\n<i>{n['source']} · {n['time']}</i>\n")
    await msg.edit_text("\n".join(lines), disable_web_page_preview=True)


@router.callback_query(F.data == "menu:main")
async def cb_main(call: CallbackQuery):
    await call.message.edit_text(menu_text, reply_markup=main_menu())
    await call.answer()

@router.callback_query(F.data == "menu:spot")
async def cb_spot(call: CallbackQuery):
    await call.message.edit_text(spot_text, reply_markup=spot_menu())
    await call.answer()

@router.callback_query(F.data == "menu:futures")
async def cb_futures(call: CallbackQuery):
    await call.message.edit_text(futures_text, reply_markup=futures_menu())
    await call.answer()

@router.callback_query(F.data == "menu:news")
async def cb_news(call: CallbackQuery):
    await call.answer()
    items = await fetch_news(5)
    if not items:
        return await call.message.answer(news_error)
    lines = ["📰 <b>Свежие новости</b>\n"]
    for n in items:
        lines.append(f"• <a href='{n['link']}'>{n['title']}</a>\n<i>{n['source']}</i>\n")
    await call.message.answer("\n".join(lines), disable_web_page_preview=True)

# Спот
@router.callback_query(F.data == "spot:top")
async def cb_spot_top(call: CallbackQuery):
    await call.answer()
    msg = await call.message.edit_text(spot_top_loading, reply_markup=back_to_main())
    try:
        lst = await get_top_symbols("spot", 10)
        await msg.edit_text(fmt_top(lst, "spot"), reply_markup=back_to_main())
    except Exception:
        await msg.edit_text("⚠️ Ошибка загрузки. Попробуй позже.", reply_markup=back_to_main())

@router.callback_query(F.data == "spot:price")
async def cb_spot_price(call: CallbackQuery, state: FSMContext):
    await call.answer()
    await call.message.answer(spot_price_prompt, reply_markup=back_to_main())
    await state.set_state(PriceForm.waiting_symbol)

# Фьючерсы
@router.callback_query(F.data == "fut:funding")
async def cb_fut_funding(call: CallbackQuery, state: FSMContext):
    await call.answer()
    await call.message.answer(
        "✍️ Напиши тикер для фьючерса (например: <code>BTC</code>):",
        reply_markup=back_to_main(),
    )
    await state.set_state(PriceForm.waiting_symbol)
    await state.update_data(fut_action="funding")

# Обработчики для кнопок "График"

@router.callback_query(F.data == "spot:chart")
async def cb_spot_chart(call: CallbackQuery, state: FSMContext):
    await call.answer()
    await call.message.answer(
        "✍️ Напиши тикер для графика (например: <code>BTC</code>):",
        reply_markup=back_to_main()
    )
    await state.set_state(PriceForm.waiting_symbol)
    await state.update_data(chart_action="spot_chart")


@router.callback_query(F.data == "fut:chart")
async def cb_fut_chart(call: CallbackQuery, state: FSMContext):
    await call.answer()
    await call.message.answer(
        "✍️ Напиши тикер для графика фьючерса (например: <code>BTC</code>):",
        reply_markup=back_to_main()
    )
    await state.set_state(PriceForm.waiting_symbol)
    await state.update_data(chart_action="fut_chart")


@router.message(PriceForm.waiting_symbol, F.text)
async def process_price_or_chart(message: Message, state: FSMContext):
    data = await state.get_data()
    symbol = message.text.strip().upper()
    if not symbol.endswith("USDT"):
        symbol += "USDT"

    # ЛОГИКА ДЛЯ ГРАФИКОВ
    if data.get("chart_action") in ["spot_chart", "fut_chart"]:
        category = "spot" if data["chart_action"] == "spot_chart" else "linear"

        # Проверка существования монеты (запрос 1 свечи)
        try:
            test_candles = await get_kline(category, symbol, interval="60", limit=1)
            if not test_candles:
                return await message.answer(
                    f"⚠️ Монета <b>{symbol}</b> не найдена на Bybit.\n"
                    f"Проверь правильность написания тикера.",
                    parse_mode="HTML",
                    reply_markup=back_to_main()
                )
        except SymbolNotFoundError:
            return await message.answer(
                f"⚠️ Монета <b>{symbol}</b> не найдена на Bybit.\n"
                f"Проверь правильность написания тикера.",
                parse_mode="HTML",
                reply_markup=back_to_main()
            )
        except Exception:
            return await message.answer(
                "⚠️ Ошибка при проверке тикера. Попробуй позже.",
                reply_markup=back_to_main()
            )

        # Если проверка успешна, сохраняем тикер и предлагаем таймфрейм
        await state.update_data(chart_symbol=symbol, chart_category=category)
        await message.answer(
            f"Выбран тикер: <b>{symbol}</b> ({category}).\n"
            "Теперь выбери таймфрейм (интервал свечей):",
            reply_markup=chart_timeframe_menu(),
            parse_mode="HTML"
        )
        await state.set_state(ChartForm.waiting_timeframe)
        return  # Выходим, чтобы не обрабатывать как обычную цену

    # ЛОГИКА ДЛЯ ЦЕН И ФЬЮЧЕРСОВ
    await state.clear()  # Очищаем состояние, так как дальше простые запросы

    try:
        # 2.1. Funding Rate
        if data.get("fut_action") == "funding":
            t = await get_funding_rate(symbol)
            if not t:
                return await message.answer(
                    f"⚠️ Монета <b>{symbol}</b> не найдена на Bybit.\nПроверь правильность написания тикера.",
                    parse_mode="HTML",
                    reply_markup=back_to_main()
                )
            await message.answer(fmt_funding(t), reply_markup=back_to_main())

        # 2.2. Open Interest
        elif data.get("fut_action") == "oi":
            oi_data = await get_open_interest(symbol)
            if not oi_data:
                return await message.answer(
                    f"⚠️ Не удалось получить Open Interest для <b>{symbol}</b>.\n"
                    f"Возможно, монеты нет на фьючерсах Bybit.",
                    parse_mode="HTML",
                    reply_markup=back_to_main()
                )

            oi_value = float(oi_data.get("openInterest", 0))

            text = (
                f"📊 <b>{symbol} — Open Interest</b>\n"
                f"──────────────────────\n"
                f"Текущее значение: <b>{oi_value:,.0f}</b>\n\n"
                f"💡 <i>Open Interest показывает общее количество открытых позиций. "
                f"Рост OI + рост цены = сильный тренд.</i>"
            )
            await message.answer(text, parse_mode="HTML", reply_markup=back_to_main())

        # 2.3. Обычная цена (Спот)
        else:
            t = await get_ticker("spot", symbol)
            if not t:
                return await message.answer(
                    f"⚠️ Монета <b>{symbol}</b> не найдена на Bybit.\nПроверь правильность написания тикера.",
                    parse_mode="HTML",
                    reply_markup=back_to_main()
                )
            await message.answer(fmt_price(t), reply_markup=back_to_main())

    except SymbolNotFoundError:
        await message.answer(
            f"⚠️ Монета <b>{symbol}</b> не найдена на Bybit.\nПроверь правильность написания тикера.",
            parse_mode="HTML",
            reply_markup=back_to_main()
        )
    except Exception:
        await message.answer("⚠️ Ошибка запроса к Bybit. Попробуй позже.", reply_markup=back_to_main())


@router.callback_query(ChartForm.waiting_timeframe, F.data.startswith("tf:"))
async def cb_chart_timeframe(call: CallbackQuery, state: FSMContext):
    await call.answer()
    tf = call.data.split(":")[1]  # Получаем '15', '60', '240' или 'D'

    # Сохраняем таймфрейм
    await state.update_data(chart_tf=tf)

    # Красивое название для отображения
    tf_names = {"5": "5 минут", "15": "15 минут", "60": "1 час", "240": "4 часа", "D": "1 день"}

    await call.message.edit_text(
        f"Таймфрейм: <b>{tf_names.get(tf, tf)}</b>.\n"
        "Теперь выбери количество свечей:",
        reply_markup=chart_limit_menu(tf),
        parse_mode="HTML"
    )
    await state.set_state(ChartForm.waiting_limit)


@router.callback_query(ChartForm.waiting_limit, F.data.startswith("lim:"))
async def cb_chart_limit(call: CallbackQuery, state: FSMContext):
    await call.answer()

    # Достаем данные из callback и FSM
    _, limit_str, tf = call.data.split(":")
    data = await state.get_data()
    symbol = data.get("chart_symbol")
    category = data.get("chart_category")

    if not symbol:
        return await call.message.edit_text(
            "⚠️ Ошибка: потерян тикер. Начни заново.",
            reply_markup=back_to_main()
        )

    await call.message.edit_text("⏳ Рисую график и считаю аналитику...")

    try:
        limit = int(limit_str)
        # Запрашиваем свечи
        candles = await get_kline(category, symbol, interval=tf, limit=limit)

        # Проверяем, есть ли данные (если тикер неверный, Bybit вернет пустоту)
        if not candles:
            return await call.message.edit_text(
                f"⚠️ По монете <b>{symbol}</b> нет данных.\n"
                f"Возможно, такого тикера не существует или он недоступен в категории {category.upper()}.",
                parse_mode="HTML",
                reply_markup=back_to_main()
            )

        # Считаем аналитику (RSI, тренд)
        analysis = get_market_analysis(candles)

        tf_names = {"5": "5м", "15": "15м", "60": "1ч", "240": "4ч", "D": "1д"}
        tf_label = tf_names.get(tf, tf)

        # Рисуем график
        chart_buf = generate_candle_chart(candles, symbol, tf_label)

        if not chart_buf:
            return await call.message.edit_text(
                f"⚠️ Не удалось отрисовать график для <b>{symbol}</b>.",
                parse_mode="HTML",
                reply_markup=back_to_main()
            )

        caption = (
            f"📊 <b>{symbol}</b> ({category.upper()}) | Интервал: {tf_label}\n"
            f"──────────────────────\n"
            f"📈 Тренд: {analysis['trend']}\n"
            f"⚡ RSI (14): <b>{analysis['rsi']}</b> ({analysis['rsi_status']})\n"
            f"📏 MA: {analysis['ma_status']}\n"
            f"💡 <i>Аналитика сгенерирована автоматически.</i>"
        )

        # Отправляем фото
        chart_file = BufferedInputFile(chart_buf.getvalue(), filename=f"{symbol}_chart.png")

        await call.message.answer_photo(
            photo=chart_file,
            caption=caption,
            parse_mode="HTML",
            reply_markup=back_to_main()
        )
        # Удаляем сообщение "Рисую график..."
        await call.message.delete()

    except SymbolNotFoundError:
        # Ловим ошибку, если Bybit явно сказал, что тикера нет
        await call.message.edit_text(
            f"⚠️ Монета <b>{symbol}</b> не найдена на Bybit.\n"
            f"Проверь правильность написания тикера.",
            parse_mode="HTML",
            reply_markup=back_to_main()
        )
    except Exception as e:
        # Ловим все остальные ошибки (сеть, таймауты и т.д.)
        await call.message.edit_text(
            f"⚠️ Ошибка при построении графика: {e}",
            reply_markup=back_to_main()
        )
    finally:
        # Обязательно очищаем состояние, чтобы бот не застрял в ожидании
        await state.clear()

@router.message(Command("summary"))
async def cmd_summary(message: Message):
    msg = await message.answer("⏳ Собираю сводку по рынку...")

    try:
        # 1. Получаем топ-100 монет по объему (чтобы выбрать лидеров)
        top_symbols = await get_top_symbols("spot", limit=100)

        if not top_symbols:
            return await msg.edit_text("⚠️ Не удалось получить данные с Bybit.")

        # 2. Сортируем по росту и падению
        # Bybit отдает price24hPcnt как долю (0.05 = 5%)
        sorted_by_pct = sorted(
            top_symbols,
            key=lambda x: float(x.get("price24hPcnt", 0)),
            reverse=True
        )

        gainers = sorted_by_pct[:3]  # Топ-3 роста
        losers = sorted_by_pct[-3:]  # Топ-3 падения (они в конце списка)
        losers.reverse()  # Чтобы самый упавший был первым

        # 3. Ищем самые волатильные (разница между high и low)
        # Отфильтруем стейблкоины и монеты с нулевой ценой
        volatile_candidates = [t for t in top_symbols if float(t.get("lastPrice", 0)) > 0]
        sorted_by_vol = sorted(
            volatile_candidates,
            key=lambda x: calculate_volatility(x),
            reverse=True
        )
        most_volatile = sorted_by_vol[0] if sorted_by_vol else None

        # 4. Получаем индекс страха и жадности
        fng = await fetch_fear_and_greed()

        text = "📰 <b>Сводка дня — Bybit</b>\n"
        text += "──────────────────────\n\n"

        text += "🟢 <b>Лидеры роста (24ч):</b>\n"
        for t in gainers:
            pct = float(t.get("price24hPcnt", 0)) * 100
            text += f"• <b>{t['symbol']}</b> — ${float(t['lastPrice']):,.4f} (+{pct:.2f}%)\n"

        text += "\n🔴 <b>Лидеры падения (24ч):</b>\n"
        for t in losers:
            pct = float(t.get("price24hPcnt", 0)) * 100
            text += f"• <b>{t['symbol']}</b> — ${float(t['lastPrice']):,.4f} ({pct:.2f}%)\n"

        text += "\n⚡ <b>Максимальная волатильность:</b>\n"
        if most_volatile:
            vol = calculate_volatility(most_volatile)
            text += f"• <b>{most_volatile['symbol']}</b> — размах {vol}% за сутки\n"

        text += f"\n😨 <b>Индекс страха и жадности:</b>\n"
        text += f"• Значение: <b>{fng['value']}</b> ({fng['classification']})\n\n"

        text += "<i>Данные обновляются при каждом запросе.</i>"

        await msg.edit_text(text, parse_mode="HTML")

    except Exception as e:
        await msg.edit_text(f"⚠️ Ошибка при формировании сводки: {e}")


@router.callback_query(F.data == "menu:scanner")
async def cb_scanner(call: CallbackQuery):
    await call.answer()

    # Показываем, что бот "печатает" (займет несколько секунд)
    async with ChatActionSender.typing(bot=call.bot, chat_id=call.message.chat.id):
        msg = await call.message.edit_text(
            "🔍 <b>Сканирую рынок...</b>\n\n"
            "Проверяю RSI для топ-10 монет по объему.\n"
            "Это займет около 5-10 секунд.",
            parse_mode="HTML"
        )

        try:
            # 1. Получаем топ-10 монет по объему (спот)
            top_symbols = await get_top_symbols("spot", limit=10)
            if not top_symbols:
                return await msg.edit_text("⚠️ Не удалось получить список монет.")

            # Извлекаем тикеры (они уже в формате BTCUSDT)
            symbols = [t["symbol"] for t in top_symbols]

            # 2. Сканируем RSI для этих монет
            scan_results = await scan_rsi_opportunities(get_kline, symbols)

            if not scan_results:
                return await msg.edit_text("⚠️ Не удалось рассчитать RSI ни для одной монеты.")

            # 3. Формируем отчет
            # Ищем перепроданные (RSI < 30) и перекупленные (RSI > 70)
            oversold = [r for r in scan_results if r["rsi"] <= 30]
            overbought = [r for r in scan_results if r["rsi"] >= 70]
            neutral = [r for r in scan_results if 30 < r["rsi"] < 70]

            text = "🔍 <b>Сканер рынка (RSI)</b>\n"
            text += "──────────────────────\n\n"

            if oversold:
                text += "🟢 <b>Перепроданность (возможен отскок):</b>\n"
                for item in oversold:
                    text += f"• <b>{item['symbol']}</b> — RSI: <b>{item['rsi']}</b>\n"
                text += "\n"
            else:
                # Если перепроданных нет, пишем об этом
                text += "🟢 <b>Перепроданность:</b> не обнаружена (рынок растет).\n\n"

            if overbought:
                text += "🔴 <b>Перекупленность (возможна коррекция):</b>\n"
                for item in overbought:
                    text += f"• <b>{item['symbol']}</b> — RSI: <b>{item['rsi']}</b>\n"
                text += "\n"

            if not oversold and not overbought:
                text += "⚪ <b>Все монеты в нейтральной зоне.</b>\n"
                text += "RSI находится в диапазоне 30–70, резких сигналов нет.\n\n"

            text += f"<i>Просканировано {len(scan_results)} монет из топ-10 по объему.</i>"

            await msg.edit_text(text, parse_mode="HTML", reply_markup=back_to_main())

        except Exception as e:
            await msg.edit_text(f"⚠️ Ошибка сканера: {e}", reply_markup=back_to_main())


# Обработчик нажатия на кнопку OI
@router.callback_query(F.data == "fut:oi")
async def cb_fut_oi(call: CallbackQuery, state: FSMContext):
    await call.answer()
    await call.message.answer(
        "✍️ Напиши тикер для проверки Open Interest (например: <code>BTC</code>):",
        reply_markup=back_to_main(),
        parse_mode="HTML"
    )
    # Используем то же состояние, что и для цен
    await state.set_state(PriceForm.waiting_symbol)
    await state.update_data(fut_action="oi") # <--- Запоминаем, что это OI