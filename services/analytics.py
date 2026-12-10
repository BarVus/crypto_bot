import pandas as pd


def calculate_rsi(data: list, period: int = 14) -> float:
    """Считает RSI на основе цен закрытия"""
    if len(data) < period + 1:
        return 50.0  # Если данных мало, возвращаем нейтральное значение

    # Берем только цены закрытия
    closes = pd.Series([float(c[4]) for c in data])

    # Разница между текущей и предыдущей ценой
    delta = closes.diff()

    # Разделяем на рост и падение
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()

    # Формула RSI
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))

    # Возвращаем последнее значение
    return round(rsi.iloc[-1], 2)


def get_market_analysis(candles: list) -> dict:
    """Возвращает словарь с показателями: RSI, тренд, волатильность"""
    if len(candles) < 50:
        return {
            "trend": "Недостаточно данных",
            "rsi": 50.0,
            "rsi_status": "Нейтрально",
            "ma_status": "—"
        }

    # 1. Считаем RSI
    rsi = calculate_rsi(candles)

    # 2. Считаем скользящие средние (MA20 и MA50)
    closes = [float(c[4]) for c in candles]
    current_price = closes[-1]  # Последняя цена (свечи идут от новых к старым)

    # Переворачиваем для правильного расчета (от старых к новым)
    closes_rev = closes[::-1]
    ma20 = sum(closes_rev[-20:]) / 20
    ma50 = sum(closes_rev[-50:]) / 50

    # 3. Определяем тренд
    if current_price > ma20 > ma50:
        trend = "🟢 Восходящий"
        ma_status = "Цена выше MA20 и MA50"
    elif current_price < ma20 < ma50:
        trend = "🔴 Нисходящий"
        ma_status = "Цена ниже MA20 и MA50"
    else:
        trend = "🟡 Боковик (Флэт)"
        ma_status = "Цена между MA20 и MA50"

    # 4. Статус RSI
    if rsi >= 70:
        rsi_status = "Перекупленность (риск падения)"
    elif rsi <= 30:
        rsi_status = "Перепроданность (риск роста)"
    else:
        rsi_status = "Нейтральная зона"

    return {
        "trend": trend,
        "rsi": rsi,
        "rsi_status": rsi_status,
        "ma_status": ma_status
    }


def calculate_volatility(ticker: dict) -> float:
    """
    Считает волатильность как процентное соотношение (High-Low) к текущей цене.
    Чем выше — тем больше болтается цена.
    """
    try:
        high = float(ticker.get("highPrice24h", 0))
        low = float(ticker.get("lowPrice24h", 0))
        current = float(ticker.get("lastPrice", 1))

        if current == 0:
            return 0.0

        return round(((high - low) / current) * 100, 2)
    except:
        return 0.0


async def scan_rsi_opportunities(bybit_client_func, symbols: list) -> list:
    """
    Принимает функцию get_kline и список тикеров.
    Возвращает список словарей с тикером и его RSI.
    """
    results = []
    # Ограничим до 10 монет, чтобы не спамить API
    for symbol in symbols[:10]:
        try:
            # Запрашиваем дневные свечи для расчета RSI
            candles = await bybit_client_func("spot", symbol, interval="D", limit=50)
            if not candles or len(candles) < 15:
                continue

            # Считаем RSI (функция calculate_rsi у нас уже есть)
            rsi = calculate_rsi(candles)
            results.append({"symbol": symbol, "rsi": rsi})
        except Exception:
            # Пропускаем монету, если не удалось получить данные
            continue

    return results