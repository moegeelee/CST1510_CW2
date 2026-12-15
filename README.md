# Country explorer

Search historical COVID-19 figures for 229 countries and territories, compare World Bank trends and discuss the figures with a Groq assistant.

## About

The two saved datasets work offline. The historical totals can be edited locally. World Bank figures are read-only and have a year for each observation. The COVID-19 snapshot has no reliable date, so the app keeps the two timelines separate.

## Tech stack

| Area | Tools |
| --- | --- |
| Application | Python 3.12, Streamlit |
| Data | requests, pandas, SQLite |
| Accounts | bcrypt, Streamlit session state |
| Assistant | Groq Chat Completions, streamed with requests |
| Tests | Python unittest and mock, optional pytest runner |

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

Only the assistant needs an API key. The first run creates `DATA/app.db` from `DATA/raw.csv`. Later runs preserve edits. To refresh the CSV, run `python fetch_data.py`. A replacement needs at least 50 valid rows. To try a new snapshot without disturbing saved changes, use a separate working folder with a fresh database.

### Groq

Log in, open **Assistant** and enter a [Groq key](https://console.groq.com/keys) in the masked sidebar field. For a private local installation you can instead copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill in `GROQ_API_KEY`, or set the environment variable of the same name. The Week 12 name `AI_API_KEY` also works with a Groq key. Keep the key out of source files, chat messages and recordings.

The app uses [Groq Chat Completions](https://console.groq.com/docs/api-reference) with `openai/gpt-oss-20b`. It only sends a request when you ask a question. Expand **Context shared with Groq** to inspect the figures or training example. The question and up to ten earlier exchanges in that domain travel with that context. The app does not include the login details or private database rows in the prompt. Verify the reply against the source figures.

## Features and usage

Open [Country explorer](http://127.0.0.1:8511/). Register a local account with a disposable password of at least eight characters and at most 72 UTF-8 bytes. Select **Log in** and use the same details. Use the menu to change pages.

- **Data** lets you search a column, set a minimum case count and sort the results. Search for Nigeria in the country column. The saved row has 267,188 cases, so a minimum of 267,188 includes it and 267,189 hides it. Set the minimum back to zero to clear the filter.
- **Dashboard** compares the selected countries or continents. With the original data, choosing Africa leaves 58 of 229 entries (25.3%). The two charts show the number of entries and the average of your chosen measure in each group.
- **Manage** saves changes in SQLite. Add a test row, note its ID and use that ID to edit or delete the test row. Deletions are permanent within that database.
- **Compare** plots two countries over a chosen range of years. Choose **Internet use**, Nigeria and UAE for 2020–2024. Nigeria rose from 31.89% to 41.21%, a difference of 9.32 percentage points. Missing observations stay blank in the CSV. Without both endpoints, the app leaves the change unknown.
- **Assistant** offers Data Science, Cybersecurity and IT Operations in one sidebar. Data Science uses a numerical summary of the local records. **Ask about this comparison** adds the selected annual figures. The other domains use fictional examples about a misdirected report and a delayed import. Each has separate history. **Clear chat** resets the active conversation. A new data summary starts a fresh Data Science conversation.

Return to the main page to log out. Reloading a browser tab ends its session. The terminal menu at `python -m app_model` uses the same accounts. Stop the local server with Ctrl+C in the terminal.

### Terminal chat

`python assistant_cli.py --inspect` shows the example incident, prompt lengths and message order without a key. Each request includes previous turns so a follow-up can refer to the earlier answer. To chat, set the Groq environment variable and run `python assistant_cli.py --domain "IT Operations"`. Type `quit` to stop. The terminal uses the saved CSV for Data Science. The browser uses the editable database.

### Streamlit Community Cloud

Select `moegeelee/CST1510_CW2`, branch `main`, entry file `main.py` and Python 3.12. In Advanced settings, put the following in Secrets.

```toml
CW2_DEMO = true
```

Leave server API keys out of a public deployment. In demo mode each browser session gets a temporary database and each visitor supplies their own key. Refreshing the tab starts a new session. For a local preview run `CW2_DEMO=true python -m streamlit run main.py --server.port 8512` on macOS or Linux.

After deploying, open the public URL in a private window. Check that a protected page requires login. Register with a disposable password, sign in and open Compare. In a second browser session, check that the first account is unavailable. Sign out and check Assistant again.

## Project structure

| File | Purpose |
| --- | --- |
| `fetch_data.py` | Fetch, validate and save a new country snapshot. |
| `load_data.py` | Import the CSV and any older local accounts. |
| `app_model/db.py`, `schema.py` | Open SQLite and prepare the users table. |
| `app_model/users.py`, `session.py` | Verify accounts and maintain login state. |
| `app_model/records.py` | Import, search, add, update and delete records. |
| `app_model/selection.py` | Use `CountrySelection` to show the filtered count and share of entries. |
| `fetch_indicators.py` | Match country codes and save annual indicators. |
| `app_model/trends.py` | Use `CountryComparison` to calculate changes and prepare a comparison for chat. |
| `app_model/ai.py` | Use one `Conversation` object per domain to stream replies and keep complete message pairs. |
| `main.py`, `pages/` | Display registration, login and the five protected pages. |

## Security

- The users table stores salted bcrypt password hashes.
- All five pages check login state. Local accounts share one dataset. Logging out clears the conversations, comparison and visitor key.
- Database queries bind values using placeholders. The app checks selected columns against the table schema.
- Keep local databases, passwords, account files, `.env` and `.streamlit/secrets.toml` out of version control.

## Tests

```sh
python -m unittest discover -v

# Alternative test runner
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The tests run offline with temporary databases and simulated HTTP calls. They cover registration, filtering, edits, invalid CSV rows, country matching, missing endpoints, separate demo sessions, chat history, timeouts and interrupted streams. A simulated reply tests the application only. To verify a live connection, send a question with a valid key and check the response against the selected figures.

## Sources and refresh

- [disease.sh](https://disease.sh/v3/covid-19/countries) supplies the historical counts and three-letter country codes.
- [World Bank World Development Indicators](https://datacatalog.worldbank.org/search/dataset/0037712/world-development-indicators) supplies [population](https://data.worldbank.org/indicator/SP.POP.TOTL), [life expectancy at birth](https://data.worldbank.org/indicator/SP.DYN.LE00.IN) and [internet use](https://data.worldbank.org/indicator/IT.NET.USER.ZS). Underlying sources include UN and national statistics and the International Telecommunication Union. The data is adapted under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- `python fetch_indicators.py` downloads the indicators, removes regional totals and matches exact country codes to the saved country list. The included extract has 209 matches, five years per match and 1,045 rows. The remaining 20 entries have no exact match. Of 1,045 internet-use observations, 138 are missing. Refreshing this file leaves the SQLite records alone.

## Author

Mohammed Alhaji Mohammed · [moegeelee](https://github.com/moegeelee) · CST1510 Coursework 2 · Middlesex University

## Acknowledgements

- Libraries include [requests](https://requests.readthedocs.io/), [pandas](https://pandas.pydata.org/), [Streamlit](https://streamlit.io/) and [bcrypt](https://pypi.org/project/bcrypt/).
- The login and page structure follow the supplied CST1510 Week 11 lab, steps 3–6. The setup and assistant adapt the Week 12 lab, programming exercises and README template for Groq.
- Codex assisted with adapting the lab code, input validation, debugging, connecting the existing selection class, filtering, Groq integration, World Bank comparisons, demo sessions, tests, VS Code setup and documentation.
