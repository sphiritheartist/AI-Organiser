# Portfolio walkthrough

The [119-second demo](ai-organiser-demo.mp4) is a captioned walkthrough built from screenshots of the running app with fictional sample data. It has no spoken audio. Use the following outline when presenting it live.

## Demo script

1. **0:00–0:10 · Getting started** — Walk through the guided first note and daily plan steps.
2. **0:10–0:24 · Dashboard** — Review open, completed, overdue and due counts, followed by the next items.
3. **0:24–0:38 · Capture** — Paste meeting notes or select a file input type.
4. **0:38–0:54 · Review** — Check source excerpts, owners, dates and suggested actions before saving.
5. **0:54–1:08 · Tracker** — Filter tasks by status, priority and project. Edit a task or export the filtered rows as CSV.
6. **1:08–1:20 · Daily plan** — Pick a date to see open work due on or before it.
7. **1:20–1:32 · History** — Search saved notes and revise a note when plans change.
8. **1:32–1:44 · Recovery** — Undo deletions and create portable workspace backups.
9. **1:44–1:59 · AI performance** — Compare local models on shared labelled notes and inspect errors.

## Talking points

- **Why Streamlit and SQLite?** They keep setup small and provide a persistent local workflow suitable for a short project.
- **Why structured output?** Pydantic validates the model response before it reaches the review form. Validation checks shape and types, and users still need to verify the facts.
- **What was difficult?** Unnamed speakers and recipients can be mistaken for task owners. The app normalises first-person owner labels and lets users correct the draft. One live evaluation still missed an owner field.
- **How did you test it?** Automated database and Streamlit UI checks cover the main workflows. A separate labelled evaluation compares keyword matched actions, owners and dates across local Ollama models.
- **What are the evaluation limits?** Topic matching uses expected keywords. Four case baseline results are a small local sample, and response times depend on the computer.
- **What would you improve?** Expand the labelled set and check semantic matching with human-reviewed results.

## Application wording

Suggested CV bullet, to adapt to your own experience

> Built a local-first Streamlit organiser that uses Ollama to extract reviewable tasks from notes, persists them in SQLite, and supports filtering, CSV export and daily planning. Added automated tests and a labelled extraction evaluation.

For a project description, link the repository and demo, and explain which parts you personally implemented or reviewed. Disclose AI assistance according to the application requirements.
