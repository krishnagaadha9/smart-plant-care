import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PRIVATE = [
    "local_data/plants.db",
    "local_data/photos/P01.jpg",
    "local_data/journal/note.txt",
    "plants.db",
    "plants.db-journal",
    "copy.sqlite3",
    "Image (10).jpg",
    "seed/P01.JPG",
    "frontend/src/plant.HEIC",
    "frontend/public/plant.png",
    ".env",
]


def test_git_leaves_out_private_files(tmp_path):
    shutil.copy(ROOT / ".gitignore", tmp_path)
    for name in [*PRIVATE, "seed/plants.json"]:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    tracked = subprocess.run(
        ["git", "ls-files"], cwd=tmp_path, check=True, capture_output=True, text=True
    ).stdout.split("\n")
    assert sorted(filter(None, tracked)) == [".gitignore", "seed/plants.json"]
