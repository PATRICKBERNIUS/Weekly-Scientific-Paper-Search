cd /d "%~dp0"
call .venv\Scripts\activate

set PYTHONUTF8=1
.venv\Scripts\python.exe get_new_papers.py >> log.txt 2>&1
notebooklm login >> log.txt 2>&1
.venv\Scripts\python.exe notebook_lm.py >> log.txt 2>&1
.venv\Scripts\python.exe build_and_send_email.py >> log.txt 2>&1
