import csv
import json
from datetime import date, timedelta
from pathlib import Path
from urllib.request import urlopen



START_DATE = date(2020, 4, 1)
END_DATE = date(2020, 6, 30)

FALLBACK_RATES_TO_USD = {
    "USD": 1.000000,
    "HRK": 0.146413,
    "CLP": 0.001220,
    "COP": 0.000260,
    "PEN": 0.291545,
    "RSD": 0.009434,
    "VND": 0.000043,
    "GTQ": 0.129870,
    "CRC": 0.001748,
    "UYU": 0.023256,
    "PYG": 0.000152,
    "BOB": 0.144718,
    "DOP": 0.017857,
    "KWD": 3.236246,
}

ALL_CURRENCIES = [
    "USD", "EUR", "GBP", "SEK", "CHF", "AUD", "CAD", "CZK", "HUF", "PLN",
    "MXN", "SGD", "CLP", "BGN", "HRK", "NZD", "TRY", "COP", "PEN", "PHP",
    "RSD", "VND", "HKD", "RON", "GTQ", "CRC", "JPY", "INR", "UYU", "DOP",
    "BOB", "PYG", "BRL", "KWD",
]
API = 'https://api.frankfurter.app/2020-03-27..2020-06-30?from=USD'
def fetch_ecb_rates() -> dict:
    url = API
    with urlopen(url, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data["rates"]
def main() -> None:
    ecb_rates = fetch_ecb_rates()
    ecb_dates = sorted(ecb_rates.keys())
    output_path = Path("glamira_dbt/seeds/fx_rates.csv")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    current = START_DATE
    while current <= END_DATE:
        day_str = current.isoformat()

        # valid_dates = [d for d in ecb_dates if d <= day_str]
        # ref_rates = ecb_dates[valid_dates[-1] if valid_dates else {}]

        valid_dates = []
        for d in ecb_dates:
            if d <= day_str:
                valid_dates.append(d)
        
        if len(valid_dates) > 0:
            latest_date = valid_dates[-1]      
            ref_rates = ecb_rates[latest_date] 
        else:
            ref_rates = {}                     

        for code in ALL_CURRENCIES:
            if code == "USD":
                rate_to_usd = 1.0
            elif code in ref_rates and ref_rates[code]:
                rate_to_usd = round(1.0 / float(ref_rates[code]),6)
            else:
                rate_to_usd = FALLBACK_RATES_TO_USD[code]
            rows.append((day_str, code, f"{rate_to_usd:.6f}"))
        current += timedelta(days=1)

    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["exchange_date", "currency_code", "exchange_rate_usd"])
        writer.writerows(rows)
    print(f"Generated {len(rows)} rows -> {output_path}")

if __name__ == "__main__":
    main()