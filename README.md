# AI Organiser

A small Streamlit app that turns rough notes into a summary and reviewable action items. Each local profile has its own saved notes and tasks. A dashboard, searchable history and daily plan help keep work organised.

## Portfolio demo

Watch the [captioned walkthrough](docs/ai-organiser-demo.mp4) or read the [demo script and interview talking points](docs/portfolio.md). The video uses screenshots of fictional sample data and has no spoken audio.

The screenshots and walkthrough were captured from the current app using an isolated workspace with fictional data.

## Screenshots

### Dashboard

![Dashboard showing task counts and items needing attention](docs/images/dashboard.png)

### Capture workflow

![Capture notes workflow from input through extraction and review](docs/images/capture-workflow.png)

### Task tracker

![Saved tasks and filters](docs/images/tracker.png)

### Daily plan

![Daily plan with open tasks](docs/images/planner.png)

### Note history

![Searchable note history with project filter](docs/images/history.png)

### Getting started

![First run guide with capture, review and daily plan steps](docs/images/getting-started.png)

### Review

![Editable action review with a suggested source excerpt](docs/images/review.png)

### AI performance

![Saved evaluation report comparing local Ollama models](docs/images/performance.png)

### Recovery

![Deleted item recovery and workspace backup options](docs/images/recovery.png)

## File structure

```text
app.py                 Streamlit interface and workflow
ai_handler.py          Local Ollama extraction and structured data models
database.py            SQLite storage and task operations
dashboard.py           Task counts and attention list
onboarding.py          First run guide and workspace navigation
recovery.py            Deleted item recovery and portable backup controls
workspace_backup.py    Validated JSON workspace backup format
evaluation_service.py  Model evaluation, scoring and report generation
performance_view.py    Streamlit evaluation dashboard
evaluate_models.py     Command line local model comparison
task_tracker.py        Task filters, editing and CSV export
note_search.py         Note search and project filtering
profiles.py            Local welcome and workspace selection
document_reader.py     PDF and text transcript import
audio_reader.py        Local speech transcription
ocr_reader.py          Local OCR for image-only PDF pages
speaker_reader.py      Optional speaker labels and transcript alignment
date_resolver.py       Supported date phrase conversion
evaluate_samples.py    Live model evaluation on bundled samples
evaluate_real_world.py Live evaluation on labelled messy notes
evaluation/            Additional labelled examples
evaluation/baselines/  Reproducible local model comparison results
tests/                 Automated tests
sample_preview.py       Prepared examples for offline demonstrations
sample_notes_1.txt      Team meeting
sample_notes_2.txt      Informal brainstorm
sample_notes_3.txt      Voice transcript
requirements.txt       Python dependencies
.env.example           Local configuration template
organiser.db           Created on first run
```

## Quick setup

Use Python 3.11 or newer. The current Streamlit build requires Streamlit 1.69 or later. Extraction runs through the local Ollama API.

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
.\.venv\Scripts\python.exe run_streamlit.py
```

The `.env` file is optional. To use another downloaded local model, set `OLLAMA_MODEL` in it. If the file already exists, keep it and update the setting manually. Keep Ollama running while extracting notes.

For a fresh-install check on Windows, use the following in a temporary project checkout. Replace the source path with the folder containing the downloaded project. The main dependencies include Streamlit 1.69 or later.

```powershell
$source = "D:\AI Organiser"
$fresh = Join-Path $env:TEMP "ai-organiser-release-check"
git clone $source $fresh
Set-Location $fresh
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

To run the complete acceptance check on this machine, keep Ollama running and make sure the selected models have been pulled first.

Open the local URL printed by Streamlit. At **Hi! Who are you?**, enter your name and optionally your role, then create a workspace. A new workspace starts empty. On a later visit, choose your existing profile and select **Open workspace**. Use **Switch workspace** in the sidebar to return to the welcome screen.

Profiles and their notes and tasks are stored in the local SQLite database. No registration or password is required. Anyone with access to the app can choose any profile, so this is intended for a trusted local computer. Existing notes from before profiles were introduced are preserved under **Previous workspace**.

In **Capture notes**, choose **Paste text**, enter a note, and select **Extract with AI**. Review the fields, then save. The original text, summary and actions are saved to the active workspace when you save the review. To explore the workflow, expand **Example library** and select **Load example**. These examples contain prepared results.

Choose **PDF or text file** in **Capture notes**, upload a text-based PDF or UTF-8 `.txt` transcript, then select **Extract uploaded document**. Review and save the result as usual. The workspace stores the extracted text and source filename. It does not retain the original file.

Pasted voice transcripts work the same way. For audio recordings, install the optional transcription dependency from the project folder

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-audio.txt
~~~

Restart the organiser after installation. In **Capture notes**, choose **Audio recording**, upload a WAV, MP3, M4A, OGG or FLAC file and select **Transcribe audio**. Review the transcript, then extract and review the actions. The first transcription downloads the multilingual Whisper base model. Later transcriptions run locally. The app saves the reviewed transcript and filename, not the recording.

Uploads are limited to 20 MB. Audio must be at most 30 minutes, and extracted text must be at most 100,000 characters. Password-protected PDFs are unsupported.

### Scanned PDFs

Install the optional OCR dependencies from the project folder

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ocr.txt
~~~

Restart the organiser, upload the PDF, and select **Read scanned PDF pages with OCR**. OCR runs on pages with no selectable text, up to 20 such pages per upload. Check the extracted text during review. Pages containing a mix of text and images use their selectable text.

### Speaker labels

For audio with multiple voices, install the optional speaker tools after installing the audio dependencies

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-speakers.txt
.\.venv\Scripts\python.exe tools/download_speaker_models.py
~~~

The download script retrieves the [Sherpa-ONNX speaker models](https://github.com/k2-fsa/sherpa-onnx/releases/tag/speaker-segmentation-models) into `.runtime/speaker-models`. Restart the organiser and select **Label different speakers** when transcribing. Labels such as Speaker 1 group voices within a recording. They do not identify people by name. Correct labels and names in the transcript review.

### Date handling

The app resolves supported English phrases such as “tomorrow”, “in two weeks”, “Friday”, “next Friday” and dates with a year. “Next Friday” means Friday in the next calendar week. A bare weekday means its next occurrence, including today. Ambiguous dates such as “03/04/2027” or “soon” remain blank for review.

If the model returns an unusable date phrase, the app can recover an ISO date from a uniquely matching clause. It leaves conflicting matches and notes with correction wording unresolved. Check dates before saving, as keyword matching can associate a date with the wrong action.

Use **Task tracker** to edit or complete tasks, filter by status, priority or project, and export the filtered list as CSV. **Due** means open tasks due today or earlier. **Daily plan** lists open tasks due by the selected date. **Note history** searches original notes and summaries and supports project filtering. Deleting a note also deletes its tasks.

Open a saved note in **Note history** and select **Edit summary** to revise its summary. Saving the summary leaves the original text and tasks unchanged.

### Recovery and workspace backups

Deleting a note or task moves it to **Recovery**. Use **Undo deletion** immediately, or restore it later from the deleted items list. Restoring a note also restores its tasks, except tasks separately deleted earlier. Items remain in recovery until you explicitly confirm permanent deletion.

Use **Download workspace backup** in **Recovery** to save a JSON copy of the active workspace. It includes active notes, task details and completion status. Deleted items, original uploaded files and other workspaces are excluded. Restore deleted items first if you want them included.

To restore, choose the JSON file in **Recovery** or **Restore a workspace backup** on the welcome screen. Review the counts and enter a new workspace name. Restore creates a separate workspace and leaves existing workspaces unchanged. Backups contain your note text, so store them somewhere private. Files are limited to 20 MB.

### Getting started guide

The dashboard shows a checklist for capturing a note, reviewing and saving it, and opening the daily plan. The guide uses the workspace's saved notes and records when the plan is opened. You can dismiss it at any time and bring it back using **Show getting started guide** in the sidebar. Live extraction requires the local Ollama service and configured model described above.

The dashboard highlights overdue and upcoming work. During extraction review, you can correct fields and add missing action items before saving.

The **Next up** dashboard section prioritises overdue tasks, tasks due today and high-priority work. Each entry shows its timing, owner and project.

### Review and revise safely

The review flags actions with little matching text and owners whose names do not appear in the note. Check flagged actions against the original and confirm the review before saving. These checks use text matching and cannot prove that an action or owner is correct.

Possible duplicate titles are flagged within the draft and against the active workspace's saved tasks. Remove the action or select **Allow possible duplicate tasks** to save it deliberately. Similar wording can still be missed, and repeated work may be legitimate.

In **Note history**, choose **Edit note** to change the original text, summary or project. **Save note edits** keeps existing tasks. **Extract revised note** opens a fresh review. Link each action to a saved task to update it while preserving its completion status, or choose **Add as new**. Matching titles are linked by default. Tasks not linked in the review remain in the tracker, where they can be edited or deleted explicitly.

Review also shows a possible source excerpt when words in the action match the note. This is a keyword-based hint, and it may miss context or point to the wrong sentence. Check the original note when deciding whether to include an action. Processing indicators show when a file is being read, audio is being transcribed, or actions are being extracted.

Extract sends notes to the local Ollama service on port 11434. If it cannot be reached, open Ollama and try again. If the model is missing, run the pull command above. The database is stored locally beside the app.

After extracting a note, run `ollama ps` to see whether the loaded model is using GPU or CPU memory. Performance depends on the available hardware and runtime.

## Keep Streamlit running on Windows

The recommended local launcher supervises Streamlit, logs its output and restarts it after an exit with a short delay.

From the project folder, start it in the background with

~~~powershell
cd "D:\AI Organiser"
$project = (Get-Location).Path
$pythonw = Join-Path $project ".venv\Scripts\pythonw.exe"
Start-Process -FilePath $pythonw -ArgumentList "run_streamlit.py" -WorkingDirectory $project -WindowStyle Hidden
~~~

Open [http://localhost:8501](http://localhost:8501). To stop the supervisor and app, run

~~~powershell
.\.venv\Scripts\python.exe run_streamlit.py --stop
~~~

Read `.runtime\streamlit.log` for startup output and restart messages. The supervisor prevents a second copy from starting. It can restart the app while the supervisor is running. Windows restarts and sign-outs can still stop both processes.

The Quick setup command runs the supervisor in the terminal. Closing that terminal or pressing Ctrl+C stops it. Closing the browser tab alone does not stop it. If the app fails to load, check the log and make sure another app is not already using port 8501.

For automatic startup, create a task in **Windows Task Scheduler** with an **At log on** trigger. Set the program to the full path of the project's `.venv\Scripts\pythonw.exe`, the arguments to `run_streamlit.py`, and **Start in** to the full project folder. In the task settings, enable restart on failure and choose a retry interval. Test the task with **Run** after stopping any existing supervisor.

The computer must be awake for the app to be available. Ollama also needs to be running for live extraction. See the [Streamlit run guide](https://docs.streamlit.io/develop/concepts/architecture/run-your-app).

## Design decisions

- Streamlit keeps the interface and development setup small.
- SQLite provides persistent storage without a separate server. Notes and their tasks are saved in one transaction.
- Pydantic describes the response shape and validates dates and priorities. Missing owners and dates are nullable.
- Human review is required before saving because structured output can still be factually wrong.
- Daily planning reuses the task list, so there is no second schedule to maintain.
- Workspace restore creates a separate profile so existing local work remains easy to inspect.
- Evaluation reports describe the matching rules and keep per case errors beside their aggregate scores.

## AI tools during development

An AI coding assistant was used to draft the UI, extraction models, storage layer, sample notes and documentation. The application uses the local Ollama API for extraction at runtime. Review generated code and extracted results before relying on them.

## Application architecture

```mermaid
flowchart LR
    U[Person] --> UI[Streamlit app]
    UI --> IN[Text, PDF or audio]
    IN -->|optional local transcription or OCR| TXT[Editable text]
    TXT --> MODEL[Ollama local model]
    MODEL --> REVIEW[Human review and evidence checks]
    REVIEW --> DB[(SQLite workspace)]
    DB --> DASH[Dashboard and task tracker]
    DB --> PLAN[Daily plan and note history]
    DB --> SAFE[Recovery and workspace backup]
    CASES[Labelled evaluation cases] --> BENCH[Evaluation service]
    BENCH --> MODEL
    BENCH --> REPORT[Markdown and JSON reports]
```

## Local checks

Run the automated checks from the project folder after installing dependencies.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

These checks use a temporary database, prepared examples and simulated API responses. They do not call the live model.

GitHub Actions runs the test suite on pushes and pull requests. To evaluate a running local model against the three bundled samples, run

~~~powershell
.\.venv\Scripts\python.exe evaluate_samples.py
~~~

The evaluator reports keyword-based precision, recall and F1 alongside owner and date checks. Results can vary between runs and the small sample set is not a comprehensive accuracy benchmark. Use `--help` for options, including an optional minimum F1 threshold.

Run selected labelled cases and inspect the returned actions with

```powershell
.\.venv\Scripts\python.exe evaluate_real_world.py --case "Rescheduled deliverable" --details
```

Repeat `--case` to select multiple cases. The labelled set includes reassignment, changed deadlines and tentative ideas. Keyword scores measure action-topic matches, so review owners and dates separately.

If extraction fails, the app explains the problem. Temporary failures offer **Retry extraction** using the original input. A missing model needs to be installed before submitting again.

The labelled set contains twelve hand checked cases covering missing owners and dates, completed and undecided topics, reassignment, changed deadlines and mixed projects. Live results vary by model and hardware.

For the full messy note set, run

~~~powershell
.\.venv\Scripts\python.exe evaluate_real_world.py
~~~

The command line evaluator prints per case keyword scores. The performance dashboard includes additional owner and date agreement metrics, case details and timing.

To evaluate two saved model responses without running Ollama, use

~~~powershell
.\.venv\Scripts\python.exe evaluate_real_world.py --recorded --minimum-f1 1
~~~

The recordings include the model name and recording time. They are examples for repeatable checks, not a guarantee of future model accuracy.

### AI performance dashboard and model comparisons

Open **AI performance**, select labelled cases and enter one or more installed local model names. Separate model names with commas. The app runs each model on the same notes and reports action precision and recall, F1, owner accuracy, date accuracy, response time, unmatched outputs, missed actions and per case errors. Evaluation notes are sent to your configured local Ollama server.

Reports are saved in `.runtime\evaluations` and can be downloaded as Markdown or JSON. A committed baseline report is available in [Markdown](evaluation/baselines/20261231T081237Z-a0be49d5.md) and [JSON](evaluation/baselines/20261231T081237Z-a0be49d5.json). It compares `qwen3:4b` and `qwen2.5:1.5b` across four shared cases. In this run, Qwen3 4B matched 7 of 7 expected action topics, while Qwen 2.5 1.5B matched 6 of 7, missed one topic and returned two unmatched actions. Both had complete owner and date agreement on their matched actions. The larger model averaged 10.53 seconds per case and the smaller averaged 5.29 seconds on this computer. This is a four case local sample, not a general accuracy or speed guarantee.

To generate a command line comparison with the installed models

```powershell
.\.venv\Scripts\python.exe evaluate_models.py --model qwen3:4b --model qwen2.5:1.5b
```

Up to five local models can be compared. Names ending in `:cloud` are not accepted. Every comparison writes timestamped JSON and Markdown reports.

### Screenshots and demo

The committed screenshots and captioned video use an isolated database seeded with fictional sample notes. They can be refreshed with a portfolio development install

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-portfolio.txt
.\.venv\Scripts\python.exe tools/capture_portfolio.py
.\.venv\Scripts\python.exe tools/build_demo.py
```

The screenshot script launches a temporary local app and uses Microsoft Edge by default. Set `PORTFOLIO_BROWSER=chrome` to use Chrome. It does not read or change the app's real `organiser.db`.

The video can be rebuilt from the committed screenshots with

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-demo.txt
.\.venv\Scripts\python.exe tools/build_demo.py
~~~

## Release v1.0

Release notes and the fresh-install checklist are in [the v1.0 draft](docs/release-v1.0.md). A GitHub release should use tag `v1.0.0` and include the notes and current test result.

## Where AI Got It Wrong

AI can produce a well-formed answer and still misunderstand the notes. These are examples we observed.

| What happened | What changed |
| --- | --- |
| The first UI kept the review form open after saving. A note could be saved twice. | The app now clears the draft after saving. An automated test checks this behaviour. |
| Qwen 2.5 1.5B used a person's name, “Sam”, as a task title and treated an undecided idea as a task. | The prompt now asks for a complete action and tells the model to leave out undecided ideas. The idea still appeared in a later run. |
| The voice memo produced a catering task that was never agreed. It also listed “Me” as the owner. | The prompt asks the model to leave unnamed owners blank. Users can remove or correct tasks during review. |
| Qwen3 4B returned “I” for an unnamed speaker. | The app now treats “I” and “Me” as missing owners. |
| A later messy-note test matched the expected tasks but missed one owner across six actions. | We kept the review step so users can correct the owner before saving. |
| In a synthetic audio test, Whisper heard “Myon” when the recording said “Maya”. | The transcript is editable before action extraction. Check names against the recording. |
| In two local model checks, the model returned malformed date phrases such as “2:04” for a dated task. | The app now looks for a uniquely matching ISO date in the action's clause. Both dates were recovered in a follow-up check. Review the result before saving. |

The model now uses a temperature of zero to reduce variation. Results can still change, so check the summary, owners and dates before saving.

### Current limitations

- **Audio transcripts can contain mistakes.** Check names and dates in the transcript before extracting actions. Speaker identification is not included.
- **OCR can misread scans.** Review the extracted text before saving.
- **Evaluation coverage is small.** The examples help catch mistakes, but they cannot show how the model will perform on every kind of note.

## Future improvements

- Expand the evaluation set with longer notes and more date expressions.
- Improve OCR for mixed-layout pages and additional languages.
- Improve speaker labeling for overlapping voices.
