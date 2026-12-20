"""Republish byte-identical archived downloads without rebuilding PDF or EPUB."""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import zipfile


MANIFEST = Path(__file__).with_name("downloads") / "manifest.json"
# An explicit inventory prevents a missing manifest entry from silently removing
# a format during publication. Select by commit, including latest/stable aliases.
EXPECTED_DOWNLOADS = {
    "f24ecc8f620ad6cc50300e856b845a80762635a2": ("pdf", "epub"),
    "7854df262776eaef217fab6a3770d7505477893b": ("pdf", "epub"),
    "9e4baa64df5cfeea1b6ce97a41ef5afe0aedac4f": ("pdf", "epub"),
    "3eef25490579f12eaefd8726d44b8310ad2ca241": ("pdf", "epub"),
    "7c1e88a017c97d9be55605e740bc2ae03be311be": ("epub",),
    "412b4904397628d1e1101b7c6c4a561cc2ef38f5": ("epub",),
    "e9de7abbb327fd461c1fe8bea5c4a1f25d0a823e": ("epub",),
}


def _checked_bytes(path, expected_size, expected_hash):
    data = path.read_bytes()
    if len(data) != expected_size:
        raise ValueError(f"Archived download size mismatch: {path.name}")
    if hashlib.sha256(data).hexdigest() != expected_hash:
        raise ValueError(f"Archived download checksum mismatch: {path.name}")
    return data


def _read_manifest(manifest_path):
    path = Path(manifest_path)
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if (manifest.get("schema_version") != 1 or manifest.get("project") != "scikit-uplift"
            or manifest.get("language") != "en"):
        raise ValueError("Unsupported archived download manifest")
    releases = manifest["releases"]
    if set(releases) != set(EXPECTED_DOWNLOADS):
        raise ValueError("Archived download release inventory is incomplete")
    for commit, formats in EXPECTED_DOWNLOADS.items():
        release = releases[commit]
        if set(release["formats"]) != set(formats):
            raise ValueError(f"Archived download format inventory is incomplete: {release['tag']}")
        for format_, record in release["formats"].items():
            if record["member"] != f"{release['tag']}.{format_}":
                raise ValueError("Unexpected archived download member name")
            if not isinstance(record["byte_size"], int) or record["byte_size"] <= 0:
                raise ValueError("Invalid archived download size")
    package = manifest["package"]
    if package["path"] != "original-downloads.tar.xz":
        raise ValueError("Unexpected archived download package path")
    data = _checked_bytes(path.parent / package["path"], package["byte_size"], package["sha256"])
    return manifest, data


def _verified_downloads(commit, manifest_path=MANIFEST):
    manifest, package = _read_manifest(manifest_path)
    if commit not in EXPECTED_DOWNLOADS:
        return {}
    release = manifest["releases"][commit]
    expected_members = {
        record["member"]: record
        for item in manifest["releases"].values() for record in item["formats"].values()
    }
    result = {}
    with tarfile.open(fileobj=io.BytesIO(package), mode="r:xz") as archive:
        members = archive.getmembers()
        if (len(members) != len(expected_members)
                or {member.name for member in members} != set(expected_members)):
            raise ValueError("Archived download package inventory does not match manifest")
        for member in members:
            if not member.isfile() or member.size != expected_members[member.name]["byte_size"]:
                raise ValueError("Invalid archived download package member")
        for format_, record in release["formats"].items():
            data = archive.extractfile(record["member"]).read(record["byte_size"] + 1)
            if (len(data) != record["byte_size"]
                    or hashlib.sha256(data).hexdigest() != record["sha256"]):
                raise ValueError(f"Archived download member checksum mismatch: {record['member']}")
            if format_ == "pdf":
                if not data.startswith(b"%PDF-"):
                    raise ValueError("Archived PDF has an invalid signature")
            else:
                with zipfile.ZipFile(io.BytesIO(data)) as epub:
                    if (epub.read("mimetype") != b"application/epub+zip"
                            or epub.testzip() is not None):
                        raise ValueError("Archived EPUB is invalid")
            result[format_] = (data, record)
    return result


def preserved_formats_for_commit(commit, manifest_path=MANIFEST):
    """Return verified formats for the original checkout, not its version alias."""
    verified = _verified_downloads(commit, manifest_path)
    return [format_ for format_ in EXPECTED_DOWNLOADS.get(commit, ()) if format_ in verified]


def copy_preserved_download(output, format_, commit, manifest_path=MANIFEST):
    """Copy one verified original into the RTD output directory for that format."""
    if format_ not in {"pdf", "epub"}:
        raise ValueError("Only archived PDF and EPUB downloads are supported")
    # Verify all required files for the selected release before creating output.
    downloads = _verified_downloads(commit, manifest_path)
    if format_ not in downloads:
        raise ValueError(f"No preserved {format_} download for checkout {commit}")
    data, record = downloads[format_]
    directory = Path(output) / format_
    destination = directory / f"scikit-uplift.{format_}"
    if directory.exists():
        entries = list(directory.iterdir())
        if entries and (entries != [destination] or not destination.is_file()
                        or destination.read_bytes() != data):
            raise ValueError(f"Refusing to replace unexpected {format_} output")
    directory.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=directory, suffix=".tmp", delete=False) as file:
            temporary = Path(file.name)
            file.write(data)
        os.replace(temporary, destination)
    finally:
        if temporary and temporary.exists():
            temporary.unlink()
    return {"format": format_, "source_url": record["source_url"],
            "byte_size": len(data), "sha256": record["sha256"], "output": str(destination)}


def publish_current_download(output, format_, repository_root=None, manifest_path=MANIFEST):
    if os.environ.get("READTHEDOCS_PROJECT") != "scikit-uplift":
        raise RuntimeError("Archived downloads are only for scikit-uplift")
    root = Path(repository_root) if repository_root else Path(__file__).resolve().parents[2]
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    return copy_preserved_download(output, format_, commit, manifest_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Read the Docs output root")
    parser.add_argument("--format", choices=("pdf", "epub"), required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(publish_current_download(args.output, args.format)))
    except (ValueError, OSError, RuntimeError, tarfile.TarError, zipfile.BadZipFile) as error:
        parser.error(str(error))
