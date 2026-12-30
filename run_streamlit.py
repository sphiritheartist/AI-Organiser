"""Run Streamlit locally with logs and automatic restart after an exit."""
import argparse
import os
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / ".runtime"
STOP = RUNTIME / "stop"
LOG = RUNTIME / "streamlit.log"


@contextmanager
def single_instance():
    """Hold a local file lock for the lifetime of the supervisor."""
    with (RUNTIME / "supervisor.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def run():
    RUNTIME.mkdir(exist_ok=True)
    with single_instance():
        STOP.unlink(missing_ok=True)
        if LOG.exists() and LOG.stat().st_size > 5_000_000:
            LOG.replace(RUNTIME / "streamlit.previous.log")
        with LOG.open("a", encoding="utf-8", buffering=1) as log:
            def record(message):
                log.write(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}] {message}\n")

            delay = 2
            child = None
            try:
                while not STOP.exists():
                    record("Starting Streamlit")
                    started = time.monotonic()
                    child = subprocess.Popen(
                        [sys.executable, "-m", "streamlit", "run", "app.py",
                         "--server.headless=true", "--server.address=127.0.0.1", "--server.port=8501"],
                        cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                    )
                    while child.poll() is None and not STOP.exists():
                        time.sleep(1)
                    if STOP.exists():
                        break
                    record(f"Streamlit exited with code {child.returncode}; retrying in {delay}s")
                    if time.monotonic() - started > 60:
                        delay = 2
                    for _ in range(delay):
                        if STOP.exists():
                            break
                        time.sleep(1)
                    delay = min(delay * 2, 30)
            except KeyboardInterrupt:
                record("Stop requested from terminal")
            finally:
                if child and child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        child.kill()
                        child.wait()
                record("Supervisor stopped")
                STOP.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stop", action="store_true", help="Request the running supervisor to stop")
    args = parser.parse_args()
    RUNTIME.mkdir(exist_ok=True)
    if args.stop:
        STOP.touch()
        print("Stop requested.")
        return
    try:
        run()
    except OSError as exc:
        print(f"Could not start the supervisor: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
