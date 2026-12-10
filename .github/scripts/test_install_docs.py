import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest.mock import patch

import install_docs as docs


WORKFLOW = Path(__file__).parents[1] / "workflows/PyPi_upload.yml"
RELEASE_SCRIPT = textwrap.dedent(WORKFLOW.read_text().rsplit("        run: |\n", 1)[1])


class DocumentationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="sklift-docs-tests-")
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.root = self.directory / "checkout"
        self.root.mkdir()
        self.git = docs.Git(self.root)
        self.git.run("init", "-b", "master")
        for key, value in [("user.name", "Docs test"), ("user.email", "docs@example.invalid"),
                           ("commit.gpgsign", "false"), ("tag.gpgsign", "false")]:
            self.git.run("config", key, value)
        self.write("sklift/models.py", "released code\n")
        self.write("docs/index.rst", "Released docs\n")
        self.base = self.commit()
        self.git.run("tag", "-a", "v0.7.0", "-m", "Release 0.7.0")
        self.git.run("branch", "docs-release")
        self.remote = self.directory / "remote.git"
        subprocess.run(["git", "init", "--bare", str(self.remote)], check=True, capture_output=True)
        self.git.run("remote", "add", "origin", str(self.remote))
        self.git.run("push", "origin", "master", "docs-release", "--tags")
        self.summary = self.directory / "summary.md"

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def commit(self):
        self.git.run("add", "-A")
        self.git.run("commit", "-m", "Test change")
        return self.git.run("rev-parse", "HEAD")

    def docs_commit(self):
        self.write("docs/index.rst", "Updated docs\n")
        return self.commit()

    def publish_branch(self, commit):
        self.git.run("push", "origin", f"{commit}:refs/heads/docs-release")

    def release(self, tag):
        self.git.run("checkout", "--detach", tag)
        env = {**os.environ, "GITHUB_REF_NAME": tag, "GITHUB_STEP_SUMMARY": str(self.summary)}
        return subprocess.run(["bash", "-e", "-o", "pipefail", "-c", RELEASE_SCRIPT],
                              cwd=self.root, env=env, capture_output=True, text=True)

    def remote_head(self):
        return docs.Git(self.remote).run("rev-parse", "refs/heads/docs-release")

    def version(self, releases=None):
        with patch.object(docs, "published_releases", return_value=(
                {"0.7.0": [{}]} if releases is None else releases)):
            return docs.released_version(self.git)

    def test_a_package_release_follows_untagged_docs_commits(self):
        current = self.docs_commit()
        self.publish_branch(current)
        self.write("sklift/models.py", "new released code\n")
        target = self.commit()
        self.git.run("tag", "v0.8.0")
        result = self.release("v0.8.0")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.remote_head(), target)
        self.assertEqual(self.version({"0.7.0": [{}], "0.8.0": [{}]}), "0.8.0")

    def test_a_release_on_the_same_sha_requests_a_manual_rtd_build(self):
        current = self.docs_commit()
        self.publish_branch(current)
        self.git.run("tag", "v0.8.0")
        result = self.release("v0.8.0")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.remote_head(), current)
        self.assertIn("::warning::", result.stdout)
        self.assertIn(current, self.summary.read_text())
        self.assertIn("0.8.0", self.summary.read_text())
        self.assertIn("Build version", self.summary.read_text())
        self.assertEqual(self.version({"0.7.0": [{}], "0.8.0": [{}]}), "0.8.0")

    def test_retrying_a_release_preserves_newer_docs_and_reports_their_sha(self):
        current = self.docs_commit()
        self.publish_branch(current)
        result = self.release("v0.7.0")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.remote_head(), current)
        self.assertIn(current, self.summary.read_text())

    def test_an_older_release_cannot_roll_back_a_newer_release(self):
        current = self.docs_commit()
        self.git.run("tag", "v0.8.0")
        self.publish_branch(current)
        result = self.release("v0.7.0")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.remote_head(), current)
        self.assertNotIn("::warning::", result.stdout)

    def test_divergent_docs_history_is_not_overwritten(self):
        current = self.docs_commit()
        self.publish_branch(current)
        self.git.run("checkout", "--detach", self.base)
        self.write("sklift/models.py", "different history\n")
        self.commit()
        self.git.run("tag", "v0.8.0")
        result = self.release("v0.8.0")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.remote_head(), current)

    def test_docs_changes_keep_the_published_version(self):
        self.docs_commit()
        self.assertEqual(self.version(), "0.7.0")

    def test_citation_bibliography_keeps_the_published_version(self):
        self.write("CITATION.bib", "@software{scikit-uplift, title={scikit-uplift}}\n")
        self.commit()
        self.assertEqual(self.version(), "0.7.0")

    def test_the_docs_installation_tools_are_allowed_for_the_first_update(self):
        for name in docs.DOCS_FILES:
            self.write(name, "documentation tools\n")
        self.commit()
        self.assertEqual(self.version(), "0.7.0")

    def test_newer_unpublished_yanked_and_prerelease_tags_are_ignored(self):
        self.docs_commit()
        for tag in ["v0.8.0", "v0.9.0", "v0.10.0rc1"]:
            self.git.run("tag", tag)
        releases = {"0.7.0": [{}], "0.8.0": [], "0.9.0": [{"yanked": True}], "0.10.0rc1": [{}]}
        self.assertEqual(self.version(releases), "0.7.0")

    def test_versions_are_sorted_numerically(self):
        self.docs_commit()
        self.git.run("tag", "v0.9.0")
        self.git.run("tag", "v0.10.0")
        self.assertEqual(self.version({"0.9.0": [{}], "0.10.0": [{}]}), "0.10.0")

    def test_unreleased_package_and_packaging_changes_are_rejected(self):
        for name in ["sklift/models.py", "requirements.txt", "setup.py", "pyproject.toml", "MANIFEST.in"]:
            with self.subTest(name=name):
                self.git.run("checkout", "--detach", self.base)
                self.write(name, "unreleased code\n")
                self.commit()
                with self.assertRaisesRegex(docs.DocumentationError, "package release") as error:
                    self.version()
                self.assertIn(repr(name), str(error.exception))

    def test_renaming_package_code_into_docs_does_not_hide_the_deletion(self):
        self.git.run("mv", "sklift/models.py", "docs/models.txt")
        self.commit()
        with self.assertRaisesRegex(docs.DocumentationError, "sklift/models.py"):
            self.version()

    def test_a_missing_published_release_is_an_error(self):
        with self.assertRaisesRegex(docs.DocumentationError, "no published stable"):
            self.version({})

    def test_only_docs_release_installation_pins_the_version(self):
        actual_run = subprocess.run
        installations = []

        def run(command, **kwargs):
            if command[:3] == [sys.executable, "-m", "pip"]:
                installations.append(kwargs["env"])
                return subprocess.CompletedProcess(command, 0)
            if command[:2] == ["git", "fetch"]:
                return subprocess.CompletedProcess(command, 0, stdout="", stderr="")
            return actual_run(command, **kwargs)

        self.docs_commit()
        for identifier in ["docs-release", "v0.8.0", "123"]:
            with self.subTest(identifier=identifier), \
                    patch.dict(os.environ, {"READTHEDOCS_GIT_IDENTIFIER": identifier}), \
                    patch.object(docs, "published_releases", return_value={"0.7.0": [{}]}) as metadata, \
                    patch.object(docs.subprocess, "run", side_effect=run):
                docs.install_docs(self.git)
                if identifier == "docs-release":
                    self.assertEqual(installations[-1][docs.PRETEND_VERSION], "0.7.0")
                    metadata.assert_called_once()
                else:
                    self.assertEqual(installations[-1].get(docs.PRETEND_VERSION), os.environ.get(docs.PRETEND_VERSION))
                    metadata.assert_not_called()


if __name__ == "__main__":
    unittest.main()
