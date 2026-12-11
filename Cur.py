import sys
import json
from decimal import Decimal, ROUND_HALF_UP

try:
    import requests
except ImportError:
    requests = None


# Резервные курсы (на случай отсутствия интернета)
FALLBACK_RATES = {
    "USD": 1.0,
    "EUR": 0.92,
    "GBP": 0.79,
    "RUB": 92.5,
    "KZT": 450.0,
    "CNY": 7.25,
    "JPY": 157.0,
    "TRY": 32.0,
    "UAH": 41.0,
}


def fetch_rates(base: str = "USD") -> dict:
    """Получает курсы с бесплатного API. При ошибке — fallback."""
    if requests is None:
        print("[!] requests не установлен, используются резервные курсы.")
        return FALLBACK_RATES

    url = f"https://open.er-api.com/v6/latest/{base}"
    try:
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        if data.get("result") != "success":
            raise ValueError("API вернул ошибку")
        return data["rates"]
    except Exception as e:
        print(f"[!] Не удалось получить курсы ({e}). Используются резервные.")
        return FALLBACK_RATES


def convert(amount: float, from_cur: str, to_cur: str, rates: dict) -> float:
    """Конвертирует сумму из одной валюты в другую через базовую (USD)."""
    from_cur = from_cur.upper()
    to_cur = to_cur.upper()

    if from_cur not in rates:
        raise ValueError(f"Валюта {from_cur} не найдена")
    if to_cur not in rates:
        raise ValueError(f"Валюта {to_cur} не найдена")

    amount = Decimal(str(amount))
    rate_from = Decimal(str(rates[from_cur]))
    rate_to = Decimal(str(rates[to_cur]))

    result = amount / rate_from * rate_to
    return float(result.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def show_currencies(rates: dict, selected: str = None) -> None:
    """Печатает пронумерованный список доступных валют."""
    codes = sorted(rates.keys())
    print("\nДоступные валюты:")
    # разбиваем на столбцы по 3
    for i in range(0, len(codes), 3):
        row = codes[i:i + 3]
        line = "".join(
            f"{i + j + 1:>3}. {c}{' ←' if c == selected else '   '}"
            for j, c in enumerate(row)
        )
        print("  " + line)
    print()


def ask_currency(rates: dict, prompt: str, default: str = "USD") -> str:
    """Спрашивает валюту: номер, код или Enter (по умолчанию)."""
    show_currencies(rates, default)
    codes = sorted(rates.keys())

    while True:
        raw = input(f"{prompt} (Enter = {default}): ").strip().upper()

        # пустой ввод → значение по умолчанию
        if not raw:
            return default

        # число → номер из списка
        if raw.isdigit():
            idx = int(raw) - 1
            if 0 <= idx < len(codes):
                return codes[idx]
            print(f"  ⚠ Номер должен быть от 1 до {len(codes)}")
            continue

        # код валюты
        if raw in rates:
            return raw

        print(f"  ⚠ Валюта «{raw}» не найдена. Введите номер или код.")


def main():
    # CLI-режим: python converter.py 100 USD EUR
    if len(sys.argv) == 4:
        try:
            amount = float(sys.argv[1].replace(",", "."))
        except ValueError:
            print("Сумма должна быть числом")
            sys.exit(1)
        from_cur, to_cur = sys.argv[2], sys.argv[3]
        rates = fetch_rates(base="USD")
    else:
        # Интерактивный режим
        rates = fetch_rates(base="USD")

        try:
            amount = float(input("Сумма: ").replace(",", "."))
            if amount < 0:
                raise ValueError
        except (ValueError, EOFError):
            print("Некорректная сумма")
            sys.exit(1)

        from_cur = ask_currency(rates, "Из какой валюты", default="USD")
        to_cur   = ask_currency(rates, "В какую валюту",  default="EUR")

    try:
        result = convert(amount, from_cur, to_cur, rates)
    except ValueError as e:
        print(f"Ошибка: {e}")
        sys.exit(1)

    print(f"\n{amount} {from_cur.upper()} = {result} {to_cur.upper()}")


if __name__ == "__main__":
    main()