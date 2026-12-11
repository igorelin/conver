import streamlit as st
from decimal import Decimal, ROUND_HALF_UP
import requests

FALLBACK_RATES = {
    "USD": 1.0, "EUR": 0.92, "GBP": 0.79, "RUB": 92.5,
    "KZT": 450.0, "CNY": 7.25, "JPY": 157.0, "TRY": 32.0, "UAH": 41.0,
}

@st.cache_data(ttl=3600)          # кэш на час — не дёргаем API при каждом клике
def fetch_rates(base: str = "USD") -> dict:
    url = f"https://open.er-api.com/v6/latest/{base}"
    try:
        r = requests.get(url, timeout=5)
        r.raise_for_status()
        data = r.json()
        if data.get("result") != "success":
            raise ValueError("API вернул ошибку")
        return data["rates"]
    except Exception as e:
        st.warning(f"Не удалось получить курсы ({e}). Используются резервные.")
        return FALLBACK_RATES


def convert(amount: float, from_cur: str, to_cur: str, rates: dict) -> float:
    from_cur, to_cur = from_cur.upper(), to_cur.upper()
    if from_cur not in rates: raise ValueError(f"Валюта {from_cur} не найдена")
    if to_cur   not in rates: raise ValueError(f"Валюта {to_cur} не найдена")

    amount_d    = Decimal(str(amount))
    rate_from   = Decimal(str(rates[from_cur]))
    rate_to     = Decimal(str(rates[to_cur]))
    result = amount_d / rate_from * rate_to
    return float(result.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


st.set_page_config(page_title="Конвертер валют", page_icon="💱")
st.title("💱 Конвертер валют")

rates = fetch_rates()
codes = sorted(rates.keys())

col1, col2 = st.columns(2)
with col1:
    amount = st.number_input("Сумма", min_value=0.0, value=100.0, step=1.0, format="%.2f")
    from_cur = st.selectbox("Из валюты", codes, index=codes.index("USD"))
with col2:
    to_cur = st.selectbox("В валюту", codes, index=codes.index("EUR"))

if st.button("Конвертировать", type="primary"):
    try:
        result = convert(amount, from_cur, to_cur, rates)
        st.success(f"{amount:,.2f} {from_cur} = **{result:,.2f} {to_cur}**")
        st.caption(f"Курс: 1 {from_cur} ≈ {result/amount if amount else 0:.4f} {to_cur}")
    except ValueError as e:
        st.error(f"Ошибка: {e}")

st.caption("Курсы: open.er-api.com, кэш на 1 час")