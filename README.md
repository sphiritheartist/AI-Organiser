# AI Organiser

A small Streamlit app that turns rough notes into a summary and reviewable action items. Saved tasks stay available across notes and app restarts.

## Screenshots

### Capture notes

![Capture notes with the sample selector](docs/images/capture.png)

### Task tracker

![Saved tasks and filters](docs/images/tracker.png)

### Daily plan

![Daily plan for January 10](docs/images/planner.png)

## File structure

```text
app.py                 Streamlit interface and workflow
ai_handler.py          OpenAI extraction and structured data models
database.py            SQLite storage and task operations
sample_preview.py       Prepared examples for offline demonstrations
sample_notes_1.txt      Team meeting
sample_notes_2.txt      Informal brainstorm
sample_notes_3.txt      Voice transcript
requirements.txt       Python dependencies
.env.example           Local configuration template
organiser.db           Created on first run
```

## Quick setup

Use Python 3.11 or newer. From the project folder in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `OPENAI_API_KEY` to your OpenAI API key. Optionally change `OPENAI_MODEL` to a model supporting structured output. API usage may incur charges.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL printed by Streamlit. Paste a sample file into **Capture notes**, extract, review the fields, then save. For an offline demonstration, expand **Try a sample without an API key** and select **Preview sample extraction**. These results are prepared examples and do not call the AI API.

Use **Task tracker** to edit or complete tasks and filter by status or priority. **Due** means open tasks due today or earlier. **Daily plan** lists open tasks due by the selected date. **Note history** displays original notes and summaries; deleting a note also deletes its tasks.

Notes are sent to the configured AI API when you select Extract. The database is stored locally beside the app. Use sample or non-sensitive notes when demonstrating the app.

## Design decisions

- Streamlit keeps the interface and development setup small.
- SQLite provides persistent storage without a separate server. Notes and their tasks are saved in one transaction.
- Pydantic describes the response shape and validates dates and priorities. Missing owners and dates are nullable.
- Human review is required before saving because structured output can still be factually wrong.
- Daily planning reuses the task list, so there is no second schedule to maintain.

## AI tools during development

An AI coding assistant was used to draft the UI, extraction models, storage layer, sample notes and documentation. The application uses the OpenAI API for extraction at runtime. Review generated code and extracted results before relying on them.

## Local checks

Run the storage and sample checks from the project folder after installing dependencies.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

These checks use a temporary database and prepared examples. They do not call the live API.

## Where AI Got It Wrong

The initial AI drafted UI kept the review form visible after saving. During the local walkthrough, the success message appeared below the old form, leaving a route to save the same note twice. The save flow now clears the draft and reruns the page with a success message. A UI regression check covers this flow.

The voice memo in sample 3 also illustrates a possible extraction error. Jordan is the recipient of a list. The prompt asks the model to leave unnamed first person owners blank, and the review form allows corrections. Live API behavior has not been checked.

## Future improvements

- Add automated tests with recorded extraction fixtures and a separate evaluation set.
- Support editing note summaries and adding missing tasks during review.
- Add project filters, search and export.
- Add retry controls and clearer API error diagnostics.
