"""Compare local Ollama models on the labelled evaluation notes."""
import argparse
import os
from pathlib import Path

from dotenv import load_dotenv

from evaluation_service import REPORT_DIR, report_markdown, run_benchmark, save_report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", action="append", help="Installed local model; repeat to compare")
    parser.add_argument("--case", action="append", help="Case name; repeat to select cases")
    parser.add_argument("--recorded", action="store_true", help="Use the two bundled recorded responses")
    parser.add_argument("--output-dir", type=Path, default=REPORT_DIR)
    args = parser.parse_args()
    load_dotenv()
    models = args.model if args.recorded else args.model or [os.getenv("OLLAMA_MODEL", "qwen3:4b")]
    try:
        report = run_benchmark(models, args.case, recorded=args.recorded)
        path = save_report(report, args.output_dir)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(report_markdown(report))
    print(f"Reports saved to {path} and {path.with_suffix('.md')}")
    return int(any(m["summary"]["errors"] for m in report["models"]))


if __name__ == "__main__":
    raise SystemExit(main())
