"""Build a captioned, screenshot-based portfolio walkthrough."""
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SIZE = (1280, 720)
FPS = 10
SCENES = [
    ("getting-started", "Getting started", "Follow the guide from your first note to your daily plan.", 10),
    ("dashboard", "Overview", "See open, completed, overdue and due-today work at a glance.", 14),
    ("capture", "Capture notes", "Paste notes or upload a PDF, text transcript or audio recording.", 14),
    ("review", "Review before saving", "Check source hints, owners and dates. Review possible duplicates.", 16),
    ("tracker", "Track actions", "Filter by status, priority or project, edit tasks and export the current view.", 14),
    ("planner", "Plan the day", "Choose a date to see open work due on or before that day.", 12),
    ("history", "Find past notes", "Search saved notes and revise earlier work from the history.", 12),
    ("recovery", "Recover and back up", "Restore deleted items or download a workspace backup.", 12),
    ("performance", "Compare models", "Review measured extraction scores and export evaluation reports.", 15),
]


def font(size, bold=False):
    for path in (Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
                 Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")):
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size=size)


def main():
    output = ROOT / "docs" / "ai-organiser-demo.mp4"
    writer = imageio_ffmpeg.write_frames(
        str(output), SIZE, fps=FPS, codec="libx264", pix_fmt_out="yuv420p",
        output_params=["-crf", "23", "-movflags", "+faststart"],
    )
    writer.send(None)
    total = sum(scene[3] for scene in SCENES) * FPS
    frame_number = 0
    try:
        for index, (name, title, caption, seconds) in enumerate(SCENES, 1):
            with Image.open(ROOT / "docs" / "images" / f"{name}.png") as source:
                shot = source.convert("RGB")
            shot.thumbnail((1160, 550), Image.Resampling.LANCZOS)
            base = Image.new("RGB", SIZE, "#10282e")
            base.paste(shot, ((SIZE[0] - shot.width) // 2, 78))
            draw = ImageDraw.Draw(base)
            draw.text((60, 20), f"AI Organiser  /  {index}. {title}", font=font(27, True), fill="white")
            draw.text((60, 650), caption, font=font(22), fill="#d5ecec")
            for _ in range(seconds * FPS):
                frame_number += 1
                frame = base.copy()
                ImageDraw.Draw(frame).rectangle((0, 710, int(1280 * frame_number / total), 719), fill="#32b5ae")
                writer.send(frame.tobytes())
    finally:
        writer.close()
    print(output)


if __name__ == "__main__":
    main()
