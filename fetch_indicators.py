"""Refresh the World Bank comparison data without changing the local database."""

import math
from pathlib import Path

import pandas as pd
import requests

from fetch_data import RAW_FILE, URL, save_data

OUTPUT = Path(__file__).parent / "DATA" / "indicators.csv"
BANK = "https://api.worldbank.org/v2/country"
YEARS = range(2020, 2025)
SERIES = {
    "population": "SP.POP.TOTL",
    "internet": "IT.NET.USER.ZS",
    "life_expectancy": "SP.DYN.LE00.IN",
}


def bank_rows(response):
    metadata, rows = response
    if metadata["pages"] != 1 or len(rows) != metadata["total"]:
        raise ValueError("The World Bank response was incomplete.")
    return rows


def prepare(names, countries, locations, indicators):
    """Join on country codes, omitting regional totals and unmatched locations."""
    allowed = {row["id"] for row in bank_rows(locations) if row["region"]["id"] != "NA"}
    matches = {}
    for country in countries:
        code = country["countryInfo"]["iso3"]
        if country["country"] in names and code in allowed:
            if code in matches:
                raise ValueError("Duplicate country code.")
            matches[code] = country["country"]

    rows = {
        (code, year): dict(country=name, code=code, year=year)
        for code, name in matches.items() for year in YEARS
    }
    for column, indicator in SERIES.items():
        for item in bank_rows(indicators[indicator]):
            pair = (item["countryiso3code"], int(item["date"]))
            if pair not in rows:
                continue
            if item["indicator"]["id"] != indicator or column in rows[pair]:
                raise ValueError(f"Unexpected or duplicate value for {indicator}.")
            value = item["value"]
            if value is not None:
                if not math.isfinite(value) or value < 0 or (column == "internet" and value > 100):
                    raise ValueError(f"Invalid value for {indicator}.")
            rows[pair][column] = value
        if not rows or any(column not in row for row in rows.values()):
            raise ValueError(f"Missing records for {indicator}.")

    table = pd.DataFrame(rows.values()).sort_values(["country", "year"])
    if table[list(SERIES)].isna().all().any():
        raise ValueError("A whole indicator is empty.")
    table["population"] = table["population"].astype("Int64")
    return table


def download(url, **params):
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def refresh():
    names = set(pd.read_csv(RAW_FILE)["country"])
    countries = download(URL)
    locations = download(BANK, format="json", per_page=400)
    indicators = {}
    for indicator in SERIES.values():
        indicators[indicator] = download(
            f"{BANK}/all/indicator/{indicator}", date="2020:2024", format="json", per_page=2000
        )
    table = prepare(names, countries, locations, indicators)
    if table["code"].nunique() < 50:
        raise ValueError("Too few matching countries to replace the saved data.")
    save_data(table, OUTPUT)


if __name__ == "__main__":
    try:
        refresh()
    except (requests.RequestException, OSError, ValueError, TypeError, KeyError) as error:
        raise SystemExit(f"Could not update the indicators: {error}") from None
