"""Week 8: fetch country COVID-19 records and save them as DATA/raw.csv.

Mohammed Mohammed Alhaji
Data Science | CST1510
Run with: python fetch_data.py
"""

import re
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd
import requests


URL = "https://disease.sh/v3/covid-19/countries"
PARAMS = {}
RECORDS_KEY = None

RENAME = {}
KEEP = [
    "country",
    "continent",
    "cases",
    "deaths",
    "recovered",
    "tests",
    "population",
    "active",
]
MUST_HAVE = KEEP.copy()
TEXT_COLUMNS = ["country", "continent"]
COUNT_COLUMNS = [column for column in KEEP if column not in TEXT_COLUMNS]
RAW_FILE = Path(__file__).parent / "DATA" / "raw.csv"


def get_data(url, params):
    """Return the API's JSON data, or None when the request fails."""
    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as error:
        print("Could not get the data:", error)
        return None


def make_table(data, records_key):
    """Convert the list of JSON records into a flat table."""
    if records_key:
        if not isinstance(data, dict) or records_key not in data:
            raise ValueError(f"Missing list of records: {records_key}")
        data = data[records_key]
    if not isinstance(data, list) or not data or not all(isinstance(row, dict) for row in data):
        raise ValueError("Expected a non-empty list of country records.")
    return pd.json_normalize(data, sep="_")


def clean_label(value):
    """Strip spaces and treat blank labels as missing."""
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def clean_count(value):
    """Accept whole counts, including zero and values such as 12.0."""
    text = str(value).strip()
    if not re.fullmatch(r"[0-9]{1,19}(?:\.0+)?", text):
        return None
    number = int(text.partition(".")[0])
    # SQLite INTEGER is signed and stores at most 63 positive bits.
    return number if number <= 2**63 - 1 else None


def tidy_data(df):
    """The dashboard needs a name, a continent and six usable counts per row."""
    df = df.rename(columns=RENAME)
    missing = [column for column in KEEP if column not in df.columns]
    if missing:
        raise ValueError("Missing country columns: " + ", ".join(missing))
    df = df[KEEP].copy()
    for column in TEXT_COLUMNS:
        df[column] = df[column].map(clean_label)
    for column in COUNT_COLUMNS:
        df[column] = pd.array([clean_count(value) for value in df[column]], dtype="Int64")
    df = df.dropna(subset=MUST_HAVE)
    return df.astype({column: "int64" for column in COUNT_COLUMNS})


def save_data(df, path):
    """Save the CSV, replacing the old file only after writing succeeds."""
    path = Path(path)
    # The Week 8 notebook calls this function directly.
    if path.resolve() == RAW_FILE.resolve() and len(df) < 50:
        raise ValueError("The dataset needs at least 50 usable records.")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=path.parent, delete=False
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            df.to_csv(temporary_file, index=False)
        temporary_path.replace(path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
    print(f"Saved {len(df)} rows to {path}")


if __name__ == "__main__":
    response_data = get_data(URL, PARAMS)
    if response_data is not None:
        try:
            table = make_table(response_data, RECORDS_KEY)
            table = tidy_data(table)
            save_data(table, RAW_FILE)
            print(table.head())
        except (KeyError, TypeError, ValueError, OSError) as error:
            print("Could not save the data:", error)
