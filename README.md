# Weekly Scientific Paper Search

> **Note:** This README was written with the help of AI (Claude).

A personal research digest that runs once a week, finds new scientific papers related to your interests, and emails them to you along with an AI-written summary and a podcast-style audio overview.



## How it works

1. **Find papers.** The [Semantic Scholar API](https://www.semanticscholar.org/product/api) is searched for recent papers matching a list of topics you choose.
2. **Rank them.** Each paper has an *embedding* (a list of numbers describing what it's about). New papers are compared against a set of "seed" papers that represent your interests, and each one is scored by how close it is to its single most similar seed. The top 10 are kept.
3. **Get full text.** PDFs are downloaded through [OpenAlex](https://openalex.org/) where available. Otherwise the abstract is used.
4. **Summarize.** The papers are uploaded to [NotebookLM](https://notebooklm.google.com/), which writes a summary and generates an audio overview.
5. **Email.** You get an email listing the papers with 👍 Like / 👎 Dislike links for each one, with the summary (as a Markdown file) and the podcast attached.
6. **Learn.** Papers you like are added to your seeds, so recommendations improve over time. Dislikes are saved for future use.

<!-- Screenshot: example weekly email -->
![Example weekly email](docs/images/example_email.png)

## Requirements

- **Python 3.12 or newer**
- **A Semantic Scholar API key:** [request one here](https://www.semanticscholar.org/product/api#api-key-form)
- **An OpenAlex API key:** free; create an account at [openalex.org](https://openalex.org/) and copy your key from [openalex.org/settings/api](https://openalex.org/settings/api)
- **A Gmail account with an app password:** requires 2-Step Verification. See [Google's app password instructions](https://support.google.com/accounts/answer/185833).
- **A Google account** for NotebookLM and the Google Sheet that stores your likes/dislikes

## Setup


Click Use this template to create your own copy, then follow the steps below.

### 1. Clone the repo and install dependencies

```bash
git clone https://github.com/PATRICKBERNIUS/Weekly-Scientific-Paper-Search.git
cd Weekly-Scientific-Paper-Search
python -m venv .venv
```

Activate the virtual environment:

- **Windows:** `.venv\Scripts\activate`
- **Mac/Linux:** `source .venv/bin/activate`

Then install the packages and the browser NotebookLM needs:

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Choose your interests

Open `config.py` and edit:

- **`QUERY`**: the list of topics to search for each week. Short, broad terms (2–3 words) work best.
- **`chat_prompt`** and **`audio_prompt`**: the instructions NotebookLM uses for the written summary and the podcast. Change the description of your background so it fits you.

### 3. Build your seed papers

Your seeds are the starting point for ranking. Run this once:

```bash
python get_original_papers.py
```

This pulls well-cited papers for each topic in `QUERY` and saves them with their embeddings to `data/original_papers_with_embeddings.parquet`. It can take several minutes.

### 4. Set up like/dislike tracking

Reactions are saved to a Google Sheet through a small Google Apps Script web app.

1. **Create a Google Sheet.** In the first tab, add these three headers in row 1: `Timestamp`, `paper_id`, `response`.
2. **Add the script.** In the sheet, go to **Extensions → Apps Script**.
   - Replace the contents of `Code.gs` with `app_scripts/Code.gs` from this repo.
   - Click **+ → HTML**, name the file `Confirm`, and paste in `app_scripts/Confirm.html`.
   - Save.
3. **Deploy it.** Click **Deploy → New deployment**, choose **Web app**, and set:
   - **Execute as:** Me
   - **Who has access:** Anyone

   Click **Deploy**, approve the permissions, and copy the **Web app URL**.
4. **Publish the sheet as CSV.** In the sheet, go to **File → Share → Publish to web**, select the first tab, choose **Comma-separated values (.csv)**, and click **Publish**. Copy the link.

### 5. Fill in your `.env` file

Copy `.env.example` to `.env` and fill in each value:

| Variable | What it is |
|---|---|
| `SEMANTIC_API_KEY` | Your Semantic Scholar API key |
| `PYALEX_API` | Your OpenAlex API key |
| `GMAIL_ADDRESS` | The Gmail address that sends and receives the digest |
| `GMAIL_APP_PASSWORD` | Your Gmail app password (not your normal password) |
| `REACTION_URL` | The Apps Script **Web app URL** from step 4 |
| `RESPONSES_CSV` | The published CSV link from step 4 |

`.env` is listed in `.gitignore`. Never commit it.

### 6. Log in to NotebookLM

Run this once and sign in to your Google account in the browser window that opens:

```bash
notebooklm login
```

Your session is saved locally and reused on later runs.

### 7. Test it

Run the whole pipeline once by hand before scheduling it:

- **Windows:** double-click `run.bat`, or run it from a terminal
- **Mac/Linux:** run the commands in the scheduling section below

Check `log.txt` for errors and your inbox for the email.

## Scheduling the weekly run

The pipeline runs on your own computer, so it needs to be on (or able to wake up) at the scheduled time.

### Windows (Task Scheduler)

1. Open **Task Scheduler** and choose **Create Task**.
2. **General:** give it a name and choose **Run only when user is logged on**. NotebookLM opens a browser, so the task needs your desktop session.
3. **Triggers:** **New → Weekly**, and pick a day and time (for example, Monday at 7:00 AM).
4. **Actions:** **New → Start a program**, and browse to `run.bat` in the project folder.
5. **Settings:** check **Run task as soon as possible after a scheduled start is missed**.
6. **Conditions (optional):** check **Wake the computer to run this task**.

To test it, right-click the task and choose **Run**.

### Mac/Linux (cron)

`run.bat` is Windows-only. Make a shell script instead (for example `run.sh`) that runs the same steps:

```bash
#!/bin/bash
cd "$(dirname "$0")"
source .venv/bin/activate
python get_new_papers.py >> log.txt 2>&1
notebooklm login >> log.txt 2>&1
python notebook_lm.py >> log.txt 2>&1
python build_and_send_email.py >> log.txt 2>&1
```

Make it executable with `chmod +x run.sh`, then add a weekly cron job with `crontab -e`. For example, every Monday at 7:00 AM:

```
0 7 * * 1 /full/path/to/Weekly-Scientific-Paper-Search/run.sh
```

## Project structure

| File | Purpose |
|---|---|
| `get_original_papers.py` | One-time script that builds your seed papers |
| `get_new_papers.py` | Weekly: updates seeds from your likes, finds and ranks new papers, downloads PDFs |
| `notebook_lm.py` | Weekly: uploads papers to NotebookLM and saves the summary and podcast |
| `build_and_send_email.py` | Weekly: builds and sends the digest email |
| `semantic_api_functions.py` | Shared functions for searching, embeddings, ranking and seed updates |
| `config.py` | Your topics and NotebookLM prompts |
| `app_scripts/` | Google Apps Script files for the like/dislike page |
| `run.bat` | Runs the full weekly pipeline on Windows |

## Troubleshooting

**`429 Too Many Requests` from Semantic Scholar**
Check that `SEMANTIC_API_KEY` is set in `.env` and spelled correctly. Requests without a key share a heavily rate-limited pool. Even with a key, the API sometimes returns 429s under heavy load. The script retries automatically, so waiting and rerunning usually works.

**`UnicodeEncodeError: 'charmap' codec can't encode character`**
Windows can't write some characters (like Greek letters in paper titles) to `log.txt`. Add `set PYTHONUTF8=1` near the top of `run.bat`.

**`No module named ...` or `'notebooklm' is not recognized`**
The script is using your system Python instead of the virtual environment. Make sure `run.bat` (or `run.sh`) activates `.venv` before running anything.

**NotebookLM step fails or asks you to log in**
Your Google session has expired. Run `notebooklm login` yourself in a terminal and sign in again. Note that NotebookLM is accessed through [notebooklm-py](https://pypi.org/project/notebooklm-py/), an unofficial package, so changes on Google's side can occasionally break it.

**Like/Dislike links show an error page**
Check that the Apps Script deployment's **Who has access** is set to **Anyone**, and that `REACTION_URL` in `.env` is the **Web app URL** (it ends in `/exec`). If you edit the script, deploy a new version for the changes to take effect.

**Gmail won't send (authentication error)**
Use an app password, not your regular Gmail password. App passwords require 2-Step Verification to be turned on.

**Some papers only have an abstract**
That's expected. OpenAlex only has PDFs for open-access papers, so for the rest NotebookLM works from the abstract.

## License

MIT. See [LICENSE](LICENSE).
