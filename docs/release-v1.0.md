# AI Organiser v1.0.0

## Release summary

AI Organiser is a local first notes and action tracking app. It turns pasted notes, supported PDFs, text files and audio recordings into an editable summary and task draft using a local Ollama model. Users review the result before it enters their SQLite workspace.

## Highlights

- Local profiles with persistent notes, projects, task tracking and daily planning
- PDF, text and optional audio ingestion
- Review prompts for weak source evidence and possible duplicate actions
- Editable note history, recoverable deletions and portable JSON backups
- Onboarding guide and dashboard priorities
- Local Ollama evaluation dashboard with model comparison, per case detail, response times and Markdown or JSON reports
- Automated test suite and reproducible, fictional data portfolio screenshots

## Fresh install verification

The main dependency is Python 3.11 or newer and Streamlit 1.69 or newer. Ollama must be installed and running for live extraction. Pull a local model first, such as `qwen3:4b`.

From a fresh project checkout on Windows

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe run_streamlit.py
```

The test suite uses temporary databases and mocked extraction calls. A live Ollama comparison is a separate check because model versions and hardware affect its results.

## Evaluation baseline

The committed local comparison uses four shared labelled cases. On the recording computer, Qwen3 4B matched 7/7 expected action topics with complete owner and date agreement. Qwen 2.5 1.5B matched 6/7 topics, missed one and returned two unmatched actions, with complete owner and date agreement on matched actions. Mean response time was 10.53 and 5.29 seconds per case, respectively. This sample is too small to establish general performance.

## Known limitations

- Extraction and speech transcription can be wrong. Review names, dates and actions against the source.
- Source evidence and duplicate alerts use text matching.
- Evaluation topic matching uses labelled keywords.
- Profiles on a local computer are not protected by a password.
- Backups include note text. Keep downloaded files private.
- Optional OCR, audio transcription and speaker labels require separate dependencies.

## Build the portfolio media

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-portfolio.txt
.\.venv\Scripts\python.exe tools/capture_portfolio.py
.\.venv\Scripts\python.exe tools/build_demo.py
```

Capture uses an isolated temporary database with fictional examples.
