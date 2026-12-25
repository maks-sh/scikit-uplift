"""Package the repaired HTML tree as the Read the Docs offline download."""

import os
from pathlib import Path
import shutil


if __name__ == "__main__":
    output = Path(os.environ["READTHEDOCS_OUTPUT"])
    html = output / "html"
    if not (html / "index.html").is_file():
        raise FileNotFoundError(f"Missing documentation homepage in {html}")
    destination = output / "htmlzip"
    destination.mkdir(parents=True, exist_ok=True)
    shutil.make_archive(str(destination / "scikit-uplift"), "zip", root_dir=html)
