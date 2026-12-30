"""Render the capture workflow illustration used in the README and demo."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]


def font(size, bold=False):
    for path in (Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
                 Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")):
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size=size)


def build():
    image = Image.new("RGB", (1160, 550), "#f1f6f6")
    draw = ImageDraw.Draw(image)
    draw.text((42, 30), "Capture notes", font=font(38, True), fill="#183038")
    draw.text((42, 86), "From source material to reviewed actions", font=font(23), fill="#37555a")
    steps = [
        ("1", "Add your input", "Paste notes or upload a PDF or text transcript."),
        ("2", "Extract actions", "Send the text to the local Ollama model."),
        ("3", "Review and save", "Check the summary, owners and dates before saving."),
    ]
    for index, (number, title, detail) in enumerate(steps):
        y = 145 + index * 125
        draw.rounded_rectangle((40, y, 1120, y + 106), radius=16, fill="white", outline="#bfd1d2", width=2)
        draw.ellipse((62, y + 24, 118, y + 80), fill="#176b72")
        draw.text((90, y + 52), number, anchor="mm", font=font(25, True), fill="white")
        draw.text((142, y + 15), title, font=font(27, True), fill="#183038")
        draw.text((142, y + 54), detail, font=font(22), fill="#37555a")
    output = ROOT / "docs" / "images" / "capture-workflow.png"
    image.save(output)
    return output


if __name__ == "__main__":
    print(build())
