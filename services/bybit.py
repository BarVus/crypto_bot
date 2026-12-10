import aiohttp
from typing import Optional

BASE = "https://api.bybit.com/v5"

class SymbolNotFoundError(Exception):
    """Выбрасывается, когда Bybit не знает такой тикер"""
    pass

async def _get(path: str, params: dict) -> dict:
    async with aiohttp.ClientSession() as s:
        async with s.get(f"{BASE}{path}", params=params, timeout=10) as r:
            data = await r.json()

            # Если Bybit вернул ошибку
            if data.get("retCode") != 0:
                error_msg = data.get("retMsg", "")
                # Код 10001 обычно означает "неверный параметр/символ"
                if "symbol" in error_msg.lower() or "not found" in error_msg.lower():
                    raise SymbolNotFoundError(f"Монета не найдена: {params.get('symbol')}")
                raise ValueError(error_msg)

            return data["result"]

async def get_ticker(category: str, symbol: str) -> Optional[dict]:
    """category: spot | linear"""
    result = await _get("/market/tickers", {"category": category, "symbol": symbol})
    lst = result.get("list", [])
    return lst[0] if lst else None

async def get_top_symbols(category: str = "spot", limit: int = 10) -> list:
    result = await _get("/market/tickers", {"category": category})
    lst = result.get("list", [])
    # сортируем по turnover24h (объём в USDT)
    lst.sort(key=lambda x: float(x.get("turnover24h", 0)), reverse=True)
    return lst[:limit]

async def get_funding_rate(symbol: str) -> Optional[dict]:
    result = await _get("/market/tickers", {"category": "linear", "symbol": symbol})
    lst = result.get("list", [])
    return lst[0] if lst else None


async def get_open_interest(symbol: str) -> Optional[dict]:
    """Получает текущий Open Interest для фьючерса"""
    try:
        result = await _get("/market/open-interest", {
            "category": "linear",
            "symbol": symbol,
            "intervalTime": "5min"
        })

        # Bybit возвращает данные в поле "list", а не "openInterestList"
        lst = result.get("list", [])
        if not lst:
            return None

        return lst[0]

    except Exception as e:
        print(f"[Ошибка OI] {e}")
        return None

async def get_kline(category: str, symbol: str, interval: str = "60", limit: int = 100) -> list:
    """Получает исторические свечи для графика (category: spot | linear)"""
    result = await _get("/market/kline", {
        "category": category,
        "symbol": symbol,
        "interval": interval,
        "limit": limit,
    })
    return result.get("list", [])

