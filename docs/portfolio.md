# Portfolio walkthrough

The [102-second demo](ai-organiser-demo.mp4) is a captioned walkthrough built from screenshots of the running app with fictional sample data. It has no spoken audio. Use the following outline when presenting it live.

## Demo script

1. **0:00–0:16 · Dashboard** — Start with the overview. Open, completed and due counts come from the saved task list.
2. **0:16–0:33 · Capture** — Paste rough meeting notes or upload a PDF or text transcript. Ollama returns a structured draft. The example library contains prepared examples for exploring the review flow.
3. **0:33–0:52 · Review** — Check the summary, project, owners and dates. Remove an incorrect action or add a missing one before saving.
4. **0:52–1:11 · Tracker** — Filter tasks by status, priority and project. Edit a task or export the filtered rows as CSV.
5. **1:11–1:26 · Daily plan** — Pick a date to see open work due on or before it.
6. **1:26–1:42 · History** — Search saved notes to find the original context.

## Talking points

- **Why Streamlit and SQLite?** They keep setup small and provide a persistent local workflow suitable for a short project.
- **Why structured output?** Pydantic validates the model response before it reaches the review form. Validation checks shape and types, and users still need to verify the facts.
- **What was difficult?** Unnamed speakers and recipients can be mistaken for task owners. The app normalises first-person owner labels and lets users correct the draft. One live evaluation still missed an owner field.
- **How did you test it?** Unit and Streamlit UI tests cover storage, filtering, validation and the review flow. A separate live evaluation measures keyword-based action matching and owner and date agreement on labelled examples.
- **What would you improve?** Expand the labelled evaluation set, test more date expressions and add editing for saved note summaries.

## Application wording

Suggested CV bullet, to adapt to your own experience

> Built a local-first Streamlit organiser that uses Ollama to extract reviewable tasks from notes, persists them in SQLite, and supports filtering, CSV export and daily planning. Added automated tests and a labelled extraction evaluation.

For a project description, link the repository and demo, and explain which parts you personally implemented or reviewed. Disclose AI assistance according to the application requirements.
