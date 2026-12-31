"""Download the optional Sherpa-ONNX speaker models from its releases."""
import shutil
import tarfile
import tempfile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / ".runtime" / "speaker-models"
BASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download"
SEGMENTATION = f"{BASE}/speaker-segmentation-models/sherpa-onnx-pyannote-segmentation-3-0.tar.bz2"
EMBEDDING = f"{BASE}/speaker-recongition-models/3dspeaker_speech_eres2net_base_sv_zh-cn_3dspeaker_16k.onnx"


def download(url, target):
    with urlopen(url, timeout=120) as response, target.open("wb") as output:
        shutil.copyfileobj(response, output)


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DEST) as folder:
        folder = Path(folder)
        archive = folder / "segmentation.tar.bz2"
        download(SEGMENTATION, archive)
        with tarfile.open(archive, "r:bz2") as bundle:
            member = next(m for m in bundle.getmembers() if m.isfile() and Path(m.name).name == "model.onnx")
            with bundle.extractfile(member) as source, (folder / "segmentation.onnx").open("wb") as output:
                shutil.copyfileobj(source, output)
        download(EMBEDDING, folder / "embedding.onnx")
        for name in ("segmentation.onnx", "embedding.onnx"):
            (folder / name).replace(DEST / name)
    print(f"Speaker models saved to {DEST}")


if __name__ == "__main__":
    main()
