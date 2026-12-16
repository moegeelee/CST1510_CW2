# Country explorer

[Open the public demo](https://cst1510-country-explorer.streamlit.app/). Register with a temporary password, log in and choose **Assistant**. Use the sidebar to switch between Data Science, Cybersecurity and IT Operations.

Country explorer lets you search historical COVID-19 records for 229 countries and territories, edit local records and compare annual World Bank figures from 2020 to 2024.

The COVID-19 snapshot has no confirmed date. The app keeps it separate from the read-only annual figures. Both datasets work offline.

## Tech stack

| Area | Tools |
| --- | --- |
| Application | Python 3.12, Streamlit |
| Data | requests, pandas, SQLite |
| Accounts | bcrypt, Streamlit session state |
| Assistant | Groq Chat Completions and local examples |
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

Open [Country explorer](http://127.0.0.1:8511/). Register with a new password of at least eight characters and at most 72 UTF-8 bytes, then log in. The first run loads `DATA/raw.csv` into SQLite. Later runs keep your changes.

### Assistant setup

- **Local answers** work without a key. Try a suggested question to see calculations from the saved data or a reply based on a classroom example.
- **Groq** supports live questions. Enter a [Groq key](https://console.groq.com/keys) in the masked sidebar field. To stay on the Free plan, check your account in Groq Console. Switch to local answers if you reach the [usage limit](https://console.groq.com/docs/rate-limits).
- For a private setup, set `GROQ_API_KEY` in your environment or `.streamlit/secrets.toml` and restart the app. The Week 12 variable `AI_API_KEY` also works with a Groq key.

Open **Context shared with Groq** to check what the model receives. A request includes your question, the summary or scenario and up to ten recent exchanges from that domain. Local conversations stay separate.

## Features and usage

| Page | Example |
| --- | --- |
| Data | Search for Nigeria. A minimum of 267,188 cases includes it. Raising the minimum to 267,189 hides it. |
| Dashboard | Choose Africa to see 58 of the original 229 entries (25.3%). The charts show counts and averages. |
| Manage | Add a row and use its ID to edit a field or confirm deletion. Changes apply to the shared local database. |
| Compare | For 2020–2024, Nigeria’s internet use rose from 31.89% to 41.21%, up 9.32 percentage points. A missing endpoint leaves the change unknown. |
| Assistant | Data Science uses country summaries and any attached comparison. Cybersecurity covers a misdirected report. IT Operations covers a delayed import. Both incidents are fictional. |

**Ask about this comparison** opens Data Science. **Clear chat** clears the current conversation. A new summary starts a fresh conversation. Log out on the home page to clear all chats.

Run `python -m app_model` for the terminal account menu. Stop the local Streamlit server with Ctrl+C.

### Terminal chat

Run `python assistant_cli.py` from the project folder. Use `--domain "IT Operations"` to change topics, `--local` for offline answers or `--inspect` to check the example prompts. Type `quit` to stop. The terminal reads the original CSV. The browser uses the edited database.

### Streamlit Community Cloud

Select `moegeelee/CST1510_CW2`, branch `main`, entry file `main.py` and Python 3.12. In Advanced settings, put the following in Secrets.

```toml
CW2_DEMO = true
```

Each browser session gets its own temporary database. Register and log in using the same tab. Reloading starts a fresh session.

To enable Groq for visitors, add the following section in the private Secrets panel and replace the empty string there. Keep the key out of the repository.

```toml
[demo]
groq_key = ""
```

Demo mode ignores local keys. With a hosted key, each session can make up to 12 live requests across the three domains, subject to the account's shared free allowance. If a request fails, the demo switches to labelled local answers and keeps them separate from the Groq chat. Without a hosted key, visitors can use local answers or provide their own key.

To preview the demo on macOS or Linux, run `CW2_DEMO=true python -m streamlit run main.py --server.port 8512`. Check in two separate browser sessions that a new account in one session is unavailable in the other.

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
| `app_model/ai.py` | Use one `Conversation` per mode and domain to stream replies and keep complete message pairs. |
| `app_model/local_answers.py` | Answer supported questions using the current summary and classroom notes. |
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

The tests use temporary databases and simulated web requests. They cover registration, filtering, edits, missing figures, session isolation, offline answers and interrupted replies. For a live check, ask the suggested question in each domain and compare the answer with the displayed context.

## Sources and refresh

- [disease.sh](https://disease.sh/v3/covid-19/countries) supplies historical counts and three-letter country codes. Run `python fetch_data.py` to refresh the CSV. A replacement needs at least 50 valid rows. This leaves the working database unchanged.
- [World Bank World Development Indicators](https://datacatalog.worldbank.org/search/dataset/0037712/world-development-indicators) supplies [population](https://data.worldbank.org/indicator/SP.POP.TOTL), [life expectancy at birth](https://data.worldbank.org/indicator/SP.DYN.LE00.IN) and [internet use](https://data.worldbank.org/indicator/IT.NET.USER.ZS). Underlying sources include UN and national statistics and the International Telecommunication Union. The data is adapted under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- `python fetch_indicators.py` downloads the indicators, removes regional totals and matches exact country codes to the saved country list. The included extract has 209 matches, five years per match and 1,045 rows. The remaining 20 entries have no exact match. Of 1,045 internet-use observations, 138 are missing. Refreshing this file leaves the SQLite records alone.

## Author

Mohammed Alhaji Mohammed · [moegeelee](https://github.com/moegeelee) · CST1510 Coursework 2 · Middlesex University

## Acknowledgements

- Libraries include [requests](https://requests.readthedocs.io/), [pandas](https://pandas.pydata.org/), [Streamlit](https://streamlit.io/) and [bcrypt](https://pypi.org/project/bcrypt/).
- The login and page structure follow the supplied CST1510 Week 11 lab, steps 3–6. The setup and assistant adapt the Week 12 lab, programming exercises and README template for Groq.
- Codex assisted with adapting the lab code, input validation, debugging, connecting the existing selection class, filtering, Groq integration, local answers, World Bank comparisons, demo sessions, public deployment, interface edits, tests, VS Code setup and documentation.
