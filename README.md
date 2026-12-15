# Country explorer

For students comparing historical COVID-19 figures across 229 countries and territories.

## About

Search for a country, compare groups and edit a local copy of the records. The saved [disease.sh country data](https://disease.sh/v3/covid-19/countries) works offline. Each row holds a country or territory, its continent and six counts.

## Tech stack

| Area | Tools |
| --- | --- |
| Application | Python 3.12, Streamlit |
| Data | requests, pandas, SQLite |
| Accounts | bcrypt, Streamlit session state |
| Tests | Python unittest and mock |

## Getting started

Use Git and Python 3.12. If you already have the project, open the folder containing `main.py` and skip the first two commands. On macOS or Linux, run these commands in a terminal.

```sh
git clone https://github.com/moegeelee/CST1510_CW2.git
cd CST1510_CW2
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python load_data.py
python -m streamlit run main.py --server.address 127.0.0.1 --server.port 8511
```

On Windows use `py -3.12 -m venv .venv` and `.venv\Scripts\Activate.ps1` in PowerShell to create and activate the environment.

### Configuration

No API key is needed. The first run creates `DATA/app.db` from `DATA/raw.csv`. Later runs preserve edits. To refresh the CSV, run `python fetch_data.py`. A replacement needs at least 50 valid rows. To try a new snapshot without disturbing saved changes, use a separate working folder with a fresh database.

## Features and usage

Open [Country explorer](http://127.0.0.1:8511/). Register a local account with a disposable password of at least eight characters and at most 72 UTF-8 bytes. Select **Log in** and use the same details. Use the menu to change pages.

- **Data** lets you search a column, set a minimum case count and sort the results. Search for Nigeria in the country column. The saved row has 267,188 cases, so a minimum of 267,188 includes it and 267,189 hides it. Set the minimum back to zero to clear the filter.
- **Dashboard** compares the selected countries or continents. With the original data, choosing Africa leaves 58 of 229 entries (25.3%). The two charts show the number of entries and the average of your chosen measure in each group.
- **Manage** saves changes in SQLite. Add a test row, note its ID and use that ID to edit or delete the test row. Deletions are permanent.

Return to the main page to log out. Reloading a browser tab ends its session. The terminal menu at `python -m app_model` uses the same accounts. Stop the local server with Ctrl+C in the terminal.

## Project structure

| File | Purpose |
| --- | --- |
| `fetch_data.py` | Fetch, validate and save a new country snapshot. |
| `load_data.py` | Import the CSV and any older local accounts. |
| `app_model/db.py`, `schema.py` | Open SQLite and prepare the users table. |
| `app_model/users.py`, `session.py` | Verify accounts and maintain login state. |
| `app_model/records.py` | Import, search, add, update and delete records. |
| `app_model/selection.py` | Use `CountrySelection` to show the filtered count and share of entries. |
| `main.py`, `pages/` | Display registration, login, data, charts and editing controls. |

## Security

- The users table stores salted bcrypt password hashes.
- Data, Dashboard and Manage check the login state before showing records. All signed-in users share the same local dataset.
- Database queries bind values using placeholders. The app checks selected columns against the table schema.
- Keep local databases, passwords, account files, `.env` and `.streamlit/secrets.toml` out of version control.

## Tests

```sh
python -m unittest discover -v
```

The 29 automated tests cover registration and login (8), CSV and API handling (13), record operations (5) and selection totals (3). They use temporary databases and a simulated timeout. For a manual check, sign out and open each data page. Each should ask you to log in. After signing in again, check that an edited test row still contains the saved value.

## Author

Mohammed Alhaji Mohammed · [moegeelee](https://github.com/moegeelee) · CST1510 Coursework 2 · Middlesex University

## Acknowledgements

- Data from [disease.sh](https://disease.sh/v3/covid-19/countries).
- Libraries include [requests](https://requests.readthedocs.io/), [pandas](https://pandas.pydata.org/), [Streamlit](https://streamlit.io/) and [bcrypt](https://pypi.org/project/bcrypt/).
- The login and page structure follow the supplied CST1510 Week 11 lab, steps 3–6. The setup follows the Week 12 lab and README template.
- Codex assisted with adapting the lab code, input validation, debugging, connecting the existing selection class, filtering, tests, VS Code setup and documentation.
