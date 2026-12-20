"""Preserved offline downloads must be exact and must fail before partial output."""

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


PROJECT = Path(__file__).resolve().parents[2]
SCRIPT = PROJECT / "docs/maintenance/preserve_downloads.py"
SPEC = importlib.util.spec_from_file_location("preserved_downloads", SCRIPT)
DOWNLOADS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DOWNLOADS)
SOURCE_MANIFEST = SCRIPT.with_name("downloads") / "manifest.json"
EARLY_COMMIT = "9e4baa64df5cfeea1b6ce97a41ef5afe0aedac4f"
THIRD_COMMIT = "412b4904397628d1e1101b7c6c4a561cc2ef38f5"


class PreservedDownloadTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="sklift-download-preservation-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.output = self.root / "output"

    def fixture_manifest(self, include_package=True):
        directory = self.root / "capture"
        directory.mkdir()
        manifest = json.loads(SOURCE_MANIFEST.read_text())
        path = directory / "manifest.json"
        path.write_text(json.dumps(manifest))
        if include_package:
            shutil.copyfile(SOURCE_MANIFEST.parent / manifest["package"]["path"],
                            directory / manifest["package"]["path"])
        return path, manifest

    def test_original_user_links_are_copied_byte_for_byte(self):
        expected = [
            (EARLY_COMMIT, "pdf", 593220,
             "4f299be257bd36bfa8d55011fad44dd0e681385efa8a7d45620b238d87f3fbd4"),
            (EARLY_COMMIT, "epub", 1986893,
             "53beb47c934145ab05f67fe1d718873a4d93a66e9bfbce81bc7ef329333901a9"),
            (THIRD_COMMIT, "epub", 10863767,
             "b3629a34522436d12d5d9482d452d2f5fc5ff515dcbb1b3a05d7abec39fb27a1"),
        ]
        for commit, format_, size, checksum in expected:
            with self.subTest(commit=commit, format=format_):
                output = self.output / commit
                result = DOWNLOADS.copy_preserved_download(output, format_, commit)
                destination = output / format_ / f"scikit-uplift.{format_}"
                data = destination.read_bytes()
                self.assertEqual(len(data), size)
                self.assertEqual(hashlib.sha256(data).hexdigest(), checksum)
                self.assertEqual(result["sha256"], checksum)
                self.assertEqual(list((output / format_).iterdir()), [destination])

    def test_all_eleven_original_formats_are_accounted_for_and_verified(self):
        manifest = json.loads(SOURCE_MANIFEST.read_text())
        expected = {"v0.1.0": ["pdf", "epub"], "v0.1.1": ["pdf", "epub"],
                    "v0.1.2": ["pdf", "epub"], "v0.2.0": ["pdf", "epub"],
                    "v0.3.0": ["epub"], "v0.3.1": ["epub"], "v0.3.2": ["epub"]}
        self.assertEqual(manifest["original_file_count"], 11)
        self.assertEqual(manifest["original_total_bytes"], 56165544)
        self.assertEqual({release["tag"] for release in manifest["releases"].values()}, set(expected))
        for commit, release in manifest["releases"].items():
            with self.subTest(release=release["tag"]):
                self.assertEqual(DOWNLOADS.preserved_formats_for_commit(commit), expected[release["tag"]])
                for format_, record in release["formats"].items():
                    self.assertEqual(record["source_url"],
                                     f"https://www.uplift-modeling.com/_/downloads/en/{release['tag']}/{format_}/")

    def test_latest_and_stable_aliases_select_the_actual_checkout(self):
        for alias in ("v0.1.2", "latest", "stable"):
            with self.subTest(alias=alias), mock.patch.dict(os.environ, {
                    "READTHEDOCS_PROJECT": "scikit-uplift", "READTHEDOCS_VERSION": alias}), \
                    mock.patch.object(DOWNLOADS.subprocess, "check_output", return_value=EARLY_COMMIT + "\n"):
                result = DOWNLOADS.publish_current_download(self.output / alias, "pdf", PROJECT)
                self.assertEqual(result["sha256"],
                                 "4f299be257bd36bfa8d55011fad44dd0e681385efa8a7d45620b238d87f3fbd4")
                self.assertIn("/v0.1.2/pdf/", result["source_url"])

    def test_isolated_tools_select_the_checkout_from_the_current_directory(self):
        with mock.patch.dict(os.environ, {"READTHEDOCS_PROJECT": "scikit-uplift"}), \
                mock.patch.object(DOWNLOADS.Path, "cwd", return_value=self.root), \
                mock.patch.object(DOWNLOADS.subprocess, "check_output",
                                  return_value=EARLY_COMMIT + "\n") as command:
            result = DOWNLOADS.publish_current_download(self.output, "pdf")
        command.assert_called_once_with(["git", "rev-parse", "HEAD"], cwd=self.root, text=True)
        self.assertEqual(result["sha256"],
                         "4f299be257bd36bfa8d55011fad44dd0e681385efa8a7d45620b238d87f3fbd4")

    def test_missing_package_fails_before_output_is_created(self):
        path, _ = self.fixture_manifest(include_package=False)
        with self.assertRaises(OSError):
            DOWNLOADS.copy_preserved_download(self.output, "pdf", EARLY_COMMIT, path)
        self.assertFalse(self.output.exists())

    def test_corrupt_package_fails_before_output_is_created(self):
        path, manifest = self.fixture_manifest()
        with (path.parent / manifest["package"]["path"]).open("r+b") as file:
            file.write(b"BROKEN")
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            DOWNLOADS.copy_preserved_download(self.output, "epub", EARLY_COMMIT, path)
        self.assertFalse(self.output.exists())

    def test_missing_manifest_format_cannot_silently_disable_a_download(self):
        path, manifest = self.fixture_manifest()
        del manifest["releases"][EARLY_COMMIT]["formats"]["pdf"]
        path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "format inventory is incomplete"):
            DOWNLOADS.preserved_formats_for_commit(EARLY_COMMIT, path)
        self.assertFalse(self.output.exists())

    def test_bad_member_checksum_also_prevents_copying_the_other_format(self):
        path, manifest = self.fixture_manifest()
        manifest["releases"][EARLY_COMMIT]["formats"]["pdf"]["sha256"] = "0" * 64
        path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "member checksum mismatch"):
            DOWNLOADS.copy_preserved_download(self.output, "epub", EARLY_COMMIT, path)
        self.assertFalse(self.output.exists())

    def test_unknown_commit_or_format_does_not_produce_an_empty_artifact(self):
        unknown = "a" * 40
        self.assertEqual(DOWNLOADS.preserved_formats_for_commit(unknown), [])
        with self.assertRaisesRegex(ValueError, "No preserved pdf"):
            DOWNLOADS.copy_preserved_download(self.output, "pdf", unknown)
        with self.assertRaises(ValueError):
            DOWNLOADS.copy_preserved_download(self.output, "htmlzip", EARLY_COMMIT)
        self.assertFalse(self.output.exists())

    def test_existing_correct_output_is_repeatable_but_other_output_is_not_overwritten(self):
        first = DOWNLOADS.copy_preserved_download(self.output, "pdf", EARLY_COMMIT)
        self.assertEqual(DOWNLOADS.copy_preserved_download(self.output, "pdf", EARLY_COMMIT), first)
        destination = Path(first["output"])
        destination.write_bytes(b"existing different output")
        with self.assertRaisesRegex(ValueError, "Refusing to replace"):
            DOWNLOADS.copy_preserved_download(self.output, "pdf", EARLY_COMMIT)
        self.assertEqual(destination.read_bytes(), b"existing different output")

    def test_cli_rejects_an_unrelated_project_before_creating_output(self):
        environment = {**os.environ, "READTHEDOCS_PROJECT": "another-project"}
        result = subprocess.run([sys.executable, str(SCRIPT), str(self.output), "--format", "pdf"],
                                env=environment, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("only for scikit-uplift", result.stderr)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
