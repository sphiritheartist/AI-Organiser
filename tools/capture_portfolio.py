"""Capture real UI screenshots using an isolated, fictional workspace."""
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def seed_workspace(path):
    import database as db
    from ai_handler import ActionItem, NoteExtraction

    db.DB_PATH = path / "organiser.db"
    db.init_db()
    profile = db.create_profile("Alex Morgan", "Product team")
    today = date.today()
    examples = [
        ("Atlas planning. Maya will update onboarding copy. Leo will share wireframes.", "Atlas",
         [("Update onboarding copy", "Maya", -1, "high", False), ("Share wireframes", "Leo", 0, "medium", False)]),
        ("Cedar handoff. Priya will confirm the venue. Sam has sent the agenda.", "Cedar",
         [("Confirm the venue", "Priya", 1, "high", False), ("Send the agenda", "Sam", -2, "medium", True)]),
    ]
    for body, project, items in examples:
        actions = [ActionItem(title=t, owner=o, due_date=today + timedelta(days=d), priority=p)
                   for t, o, d, p, _ in items]
        note_id = db.save_note(profile, body, NoteExtraction(summary=body, project=project, actions=actions))
        tasks = [t for t in db.list_tasks(profile) if t["note_id"] == note_id]
        for task in tasks:
            item = next(i for i in items if i[0] == task["title"])
            if item[4]:
                db.update_task(profile, task["id"], task["title"], task["owner"], task["due_date"], task["priority"], True)


def main():
    from playwright.sync_api import sync_playwright

    output = ROOT / "docs" / "images"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="organiser-portfolio-", ignore_cleanup_errors=True) as folder:
        work = Path(folder)
        for pattern in ("*.py", "sample_notes_*.txt"):
            for source in ROOT.glob(pattern):
                shutil.copy2(source, work / source.name)
        shutil.copytree(ROOT / ".streamlit", work / ".streamlit")
        shutil.copytree(ROOT / "evaluation", work / "evaluation")
        reports = work / ".runtime" / "evaluations"
        reports.mkdir(parents=True)
        baselines = sorted((ROOT / "evaluation" / "baselines").glob("*.json"))
        if baselines:
            shutil.copy2(baselines[-1], reports / baselines[-1].name)
        seed_workspace(work)
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        with (work / "server.log").open("w", encoding="utf-8") as log:
            server = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless=true",
                "--server.address=127.0.0.1", f"--server.port={port}", "--browser.gatherUsageStats=false"],
                cwd=work, stdout=log, stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            try:
                for _ in range(40):
                    try:
                        with urlopen(f"http://127.0.0.1:{port}/_stcore/health", timeout=1) as response:
                            if response.read() == b"ok":
                                break
                    except OSError:
                        time.sleep(1)
                else:
                    raise RuntimeError("Portfolio Streamlit instance did not start.")
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(channel=os.getenv("PORTFOLIO_BROWSER", "msedge"), headless=True)
                    page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
                    page.goto(f"http://127.0.0.1:{port}", wait_until="domcontentloaded")
                    page.get_by_role("button", name="Open workspace").click(timeout=30000)
                    page.get_by_text("Getting started", exact=True).wait_for(timeout=30000)

                    def shot(name):
                        page.screenshot(path=str(output / f"{name}.png"), animations="disabled")

                    def tab(name):
                        page.get_by_role("tab", name=name, exact=True).click()
                        page.wait_for_timeout(700)

                    shot("getting-started")
                    page.get_by_role("button", name="Dismiss guide").click()
                    page.get_by_role("button", name="Dismiss guide").wait_for(state="hidden", timeout=30000)
                    page.get_by_text("Next up", exact=True).wait_for()
                    page.wait_for_timeout(800)
                    shot("dashboard")
                    tab("Capture notes")
                    page.get_by_label("Paste meeting notes or a transcript").fill(
                        "Atlas planning. Maya will update onboarding copy by Friday. Leo will share wireframes.")
                    shot("capture")
                    page.get_by_text("Example library", exact=True).click()
                    page.get_by_role("button", name="Load example").click()
                    page.get_by_label("Task", exact=True).first.wait_for(timeout=30000)
                    page.get_by_label("Task", exact=True).first.scroll_into_view_if_needed()
                    page.wait_for_timeout(800)
                    shot("review")
                    for label, filename, heading in [
                        ("Task tracker", "tracker", "Action items"), ("Daily plan", "planner", "Daily plan"),
                        ("Note history", "history", "Saved notes"), ("Recovery", "recovery", "Recovery and backups"),
                        ("AI performance", "performance", "AI performance")]:
                        tab(label)
                        page.get_by_role("heading", name=heading, exact=True).first.scroll_into_view_if_needed()
                        shot(filename)
                    browser.close()
            finally:
                server.terminate()
                server.wait(timeout=15)
    print(f"Screenshots saved to {output}")


if __name__ == "__main__":
    main()
