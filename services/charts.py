import io
import pandas as pd
import mplfinance as mpf
import matplotlib

# Обязательно для работы на сервере/в фоне (без открытия окон)
matplotlib.use('Agg')


def generate_candle_chart(candles: list, symbol: str, interval_name: str = "1H"):
    """
    Генерирует красивый свечной график с MA20, MA50 и объемами.
    Возвращает BytesIO с PNG-изображением или None, если данных нет.
    """
    if not candles:
        return None

    # Bybit отдает свечи от новых к старым, переворачиваем
    candles.reverse()

    # Подготовка данных для pandas
    data = []
    for c in candles:
        data.append({
            "Date": pd.to_datetime(int(c[0]), unit="ms"),
            "Open": float(c[1]),
            "High": float(c[2]),
            "Low": float(c[3]),
            "Close": float(c[4]),
            "Volume": float(c[5]),
        })

    df = pd.DataFrame(data)
    df.set_index("Date", inplace=True)

    # --- ЦВЕТОВАЯ СХЕМА (TradingView Dark) ---
    mc = mpf.make_marketcolors(
        up="#26a69a", down="#ef5350",
        edge="inherit", wick="inherit",
        volume={"up": "#26a69a", "down": "#ef5350"}
    )

    # Стиль оформления
    style = mpf.make_mpf_style(
        marketcolors=mc,
        facecolor="#131722",
        edgecolor="#131722",
        figcolor="#131722",
        gridcolor="#2a2e39",
        gridstyle="--",
        y_on_right=True,
        rc={
            "axes.labelcolor": "#d1d4dc",
            "xtick.color": "#d1d4dc",
            "ytick.color": "#d1d4dc",
            "font.size": 9,
            "axes.titlecolor": "#ffffff",
        }
    )

    # Скользящие средние (MA20 и MA50)
    mav = (20, 50)

    # Генерация картинки в буфер
    buf = io.BytesIO()

    mpf.plot(
        df,
        type="candle",
        style=style,
        title=f"\n{symbol} — {interval_name}",
        ylabel="",
        ylabel_lower="Volume",
        volume=True,
        mav=mav,
        tight_layout=True,
        savefig=dict(fname=buf, dpi=150, bbox_inches="tight", pad_inches=0.2),
    )

    buf.seek(0)
    return buf
