# Country explorer

CST1510 · Coursework 2

Search historical COVID-19 totals for 229 countries and territories, compare groups and edit a local copy of the records. The saved [disease.sh country data](https://disease.sh/v3/covid-19/countries) works offline.

## Run it

Use Python 3.12. Open the folder containing `main.py`. On macOS or Linux, run these commands in a terminal.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python load_data.py
python -m streamlit run main.py --server.address 127.0.0.1 --server.port 8511
```

On Windows use `py -3.12 -m venv .venv` and `.venv\Scripts\Activate.ps1` in PowerShell for the first two steps.

Open [Country explorer](http://127.0.0.1:8511/). Register a local account with a disposable password of at least eight characters and at most 72 UTF-8 bytes. Select **Log in** and use the same details. Use the menu to change pages.

- **Data** lets you search a column and sort the results. Try searching for Nigeria in the country column.
- **Dashboard** compares the selected countries or continents. With the original data, choosing Africa leaves 58 of 229 entries (25.3%). The two charts show the number of entries and the average of your chosen measure in each group.
- **Manage** saves changes in SQLite. Add a test row, note its ID and use that ID to edit or delete the test row. Deletions are permanent.

Return to the main page to log out. Stop the local server with Ctrl+C in the terminal.

## Files and data

| File | Purpose |
| --- | --- |
| `fetch_data.py` | Fetch, validate and save a new country snapshot. |
| `load_data.py` | Import the CSV and any older local accounts. |
| `app_model/db.py`, `schema.py` | Open SQLite and prepare the users table. |
| `app_model/users.py`, `session.py` | Verify accounts and maintain login state. |
| `app_model/records.py` | Import, search, add, update and delete records. |
| `app_model/selection.py` | Use `CountrySelection` to show the filtered count and share of entries. |
| `main.py`, `pages/` | Display registration, login, data, charts and editing controls. |

The first run creates `DATA/app.db` from `DATA/raw.csv`. Later runs preserve edits. The menu at `python -m app_model` uses the same accounts. Reloading a browser tab ends its session. You can sign back in.

To refresh the CSV, run `python fetch_data.py`. A replacement needs at least 50 valid rows. To try a new snapshot without disturbing saved changes, use a separate working folder with a fresh database. No API key is needed.

## Tests

```sh
python -m unittest discover -v
```

The 29 automated tests cover registration and login (8), CSV and API handling (13), record operations (5) and selection totals (3). They use temporary databases and a simulated timeout. For a manual check, sign out and open each data page. Each should ask you to log in. After signing in again, check that an edited test row still contains the saved value.

## Sources and assistance

The login and page structure follow the supplied CST1510 Week 11 lab, steps 3–6. The setup follows the Week 12 lab. Codex assisted with debugging, adapting the supplied files to the country data, validation, connecting the existing selection class, tests, VS Code setup and documentation. Local practice material stays separate from the application.

Keep local databases, passwords, account files, `.env` and `.streamlit/secrets.toml` out of version control.
