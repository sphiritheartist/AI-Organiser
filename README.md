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
ai_handler.py          Local Ollama extraction and structured data models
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

Use Python 3.11 or newer. Extraction runs through the local Ollama API without an API key or usage fees.

1. Install [Ollama for Windows](https://ollama.com/download/windows). Open a new PowerShell window and check the CLI with `ollama --version`.
2. Start Ollama if it is not already running. The portable CLI can be started with `ollama serve` in a separate terminal.
3. Download the default model in PowerShell. The download is about 2.5 GB.

```powershell
ollama pull qwen3:4b
```

4. From the project folder, install the Python dependencies and launch the app.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The `.env` file is optional. To use another downloaded local model, set `OLLAMA_MODEL` in it. If the file already exists, keep it and update the setting manually. Keep Ollama running while extracting notes.

Open the local URL printed by Streamlit. Paste a sample file into **Capture notes**, extract, review the fields, then save. For an offline demonstration, expand **Try a sample without an API key** and select **Preview sample extraction**. These results are prepared examples and do not call the AI API.

Use **Task tracker** to edit or complete tasks and filter by status or priority. **Due** means open tasks due today or earlier. **Daily plan** lists open tasks due by the selected date. **Note history** displays original notes and summaries; deleting a note also deletes its tasks.

Extract sends notes to the local Ollama service on port 11434. If it cannot be reached, open Ollama and try again. If the model is missing, run the pull command above. The database is stored locally beside the app.

After extracting a note, run `ollama ps` to see whether the loaded model is using GPU or CPU memory. Performance depends on the available hardware and runtime.

## Design decisions

- Streamlit keeps the interface and development setup small.
- SQLite provides persistent storage without a separate server. Notes and their tasks are saved in one transaction.
- Pydantic describes the response shape and validates dates and priorities. Missing owners and dates are nullable.
- Human review is required before saving because structured output can still be factually wrong.
- Daily planning reuses the task list, so there is no second schedule to maintain.

## AI tools during development

An AI coding assistant was used to draft the UI, extraction models, storage layer, sample notes and documentation. The application uses the local Ollama API for extraction at runtime. Review generated code and extracted results before relying on them.

## Local checks

Run the storage and sample checks from the project folder after installing dependencies.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

These checks use a temporary database, prepared examples and simulated API responses. They do not call the live model.

## Where AI Got It Wrong

The initial AI drafted UI kept the review form visible after saving. During the local walkthrough, the success message appeared below the old form, leaving a route to save the same note twice. The save flow now clears the draft and reruns the page with a success message. A UI regression check covers this flow.

In a live run with Qwen 2.5 1.5B, the brainstorm produced task titles such as “Sam” and included the undecided reader spotlight. The revised prompt gives an example of a complete action and asks the model to exclude undecided ideas. A second run produced better titles but still included the spotlight. Review every extraction before saving.

The voice memo in sample 3 also showed an invented catering task and an unnamed owner rendered as “Me”. The prompt asks for null when the speaker is unnamed, and the review form allows corrections.

In a comparison using Qwen3 4B, the model still returned “I” for an unnamed speaker. The application now converts that owner to null. After setting the temperature to zero and clarifying that undecided topics are not tasks, a run produced two actions for each sample. Results can vary and should be reviewed.

## Future improvements

- Add automated tests with recorded extraction fixtures and a separate evaluation set.
- Support editing note summaries and adding missing tasks during review.
- Add project filters, search and export.
- Add retry controls and clearer API error diagnostics.
