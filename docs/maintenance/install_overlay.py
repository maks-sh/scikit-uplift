"""Install the pinned publication configuration after the original Git checkout.

This runs before Read the Docs reads its YAML configuration, so it deliberately
uses only the Python standard library. It never checks out or changes a Git ref.
"""

import os
from pathlib import Path
import shutil
import subprocess


# The 14 published release revisions observed in the RTD active-version list.
# Eligibility is based on HEAD, including when latest/stable alias these commits.
PUBLISHED_RELEASES = {
    "f24ecc8f620ad6cc50300e856b845a80762635a2": "v0.1.0",
    "7854df262776eaef217fab6a3770d7505477893b": "v0.1.1",
    "9e4baa64df5cfeea1b6ce97a41ef5afe0aedac4f": "v0.1.2",
    "3eef25490579f12eaefd8726d44b8310ad2ca241": "v0.2.0",
    "7c1e88a017c97d9be55605e740bc2ae03be311be": "v0.3.0",
    "412b4904397628d1e1101b7c6c4a561cc2ef38f5": "v0.3.1",
    "e9de7abbb327fd461c1fe8bea5c4a1f25d0a823e": "v0.3.2",
    "c9dd56aa0277e81ef7c4be62bf2fd33432e46f36": "v0.4.0",
    "e549140c45eadc6afd5401a1c133edd8a5770037": "v0.4.1",
    "e132f1285641fc7b5e2b762c5035b4e31da18b0c": "v0.5.0",
    "0038e659428f6e7a49b935b850651cd9a9db3f54": "v0.5.1",
    "48046b8671784c43dc941b7925fc76239caa11cf": "v0.6.0",
    "930a6e9dc7a2cc05f58075caee0988c0219ad8ff": "v0.7.0",
    "7c1b2b6af75724e103fc75bf2e8b070d80fb1d05": "v0.7.1",
}
EXCLUDE_MARKER = "# scikit-uplift publication maintenance: exclude build tools"
EXCLUDE_CONFIG = """
# scikit-uplift publication maintenance: exclude build tools
exclude_patterns = list(globals().get("exclude_patterns", []))
if "maintenance/**" not in exclude_patterns:
    exclude_patterns.append("maintenance/**")
"""


def install_overlay(repository_root=None):
    if os.environ.get("READTHEDOCS_PROJECT") != "scikit-uplift":
        raise RuntimeError("This publication overlay is only for scikit-uplift")

    root = Path(repository_root) if repository_root else Path(__file__).resolve().parents[2]
    original_commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    eligible = original_commit in PUBLISHED_RELEASES
    if eligible:
        source = root / "docs" / "maintenance" / "readthedocs.yml"
        destination = root / ".readthedocs.yml"
        if (root / ".readthedocs.yaml").exists():
            raise RuntimeError("Resolve the additional .readthedocs.yaml before applying this overlay")
        shutil.copyfile(source, destination)

    # The exported tools must stay out of Sphinx even on newer revisions that
    # use their own build configuration and dependencies.
    sphinx_config = root / "docs" / "conf.py"
    if sphinx_config.is_file():
        original_config = sphinx_config.read_text(encoding="utf-8")
        if EXCLUDE_MARKER not in original_config:
            sphinx_config.write_text(original_config.rstrip() + "\n" + EXCLUDE_CONFIG, encoding="utf-8")
    if not eligible:
        print("Kept native build configuration for revision:", original_commit)
        return False
    print("Installed documentation publication overlay; original HEAD:", original_commit)
    return True


if __name__ == "__main__":
    install_overlay()
