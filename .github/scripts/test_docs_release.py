from email.message import Message
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs
from urllib.request import HTTPSHandler, build_opener
from urllib.response import addinfourl

import docs_release as docs


V7 = (0, 7, 0)
V8 = (0, 8, 0)


class RepositoryTests(unittest.TestCase):
    def setUp(self):
        summary = patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": ""})
        summary.start()
        self.addCleanup(summary.stop)
        self.temporary = tempfile.TemporaryDirectory(prefix="sklift-docs-tests-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "checkout"
        self.root.mkdir()
        self.git = docs.Git(self.root)
        self.git.run("init", "-b", "master")
        self.git.run("config", "user.name", "Docs publication test")
        self.git.run("config", "user.email", "docs-test@example.invalid")
        self.git.run("config", "commit.gpgsign", "false")
        self.git.run("config", "tag.gpgsign", "false")
        self.write("sklift/models.py", "released code\n")
        self.write("docs/index.rst", "Released documentation\n")
        self.base = self.commit("Release 0.7.0")
        self.git.run("tag", "-a", "v0.7.0", "-m", "Release 0.7.0")
        self.git.run("branch", "docs-release")

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def commit(self, message):
        self.git.run("add", "-A")
        self.git.run("commit", "-m", message)
        return self.git.resolve("HEAD")

    def documentation_commit(self, text="Updated documentation\n"):
        self.write("docs/index.rst", text)
        return self.commit("Update documentation")

    def next_release(self):
        self.write("sklift/models.py", "new released code\n")
        target = self.commit("Release 0.8.0")
        self.git.run("tag", "-a", "v0.8.0", "-m", "Release 0.8.0")
        return target

    def test_documentation_after_a_tag_can_be_published_without_a_new_version(self):
        target = self.documentation_commit()
        plan = docs.plan_docs(self.git, target, self.base, target, {V7})
        self.assertTrue(plan.update)
        self.assertEqual(plan.release.version, V7)
        self.assertEqual(plan.release.commit, self.base)

    def test_documentation_pipeline_and_citation_metadata_are_allowed(self):
        for name in docs.DOCS_FILES | {"docs/_static/css/custom.css", "notebooks/example.ipynb"}:
            self.write(name, "documentation change\n")
        target = self.commit("Change documentation and its publishing tools")
        self.assertTrue(docs.plan_docs(self.git, target, self.base, target, {V7}).update)

    def test_package_implementation_and_installation_changes_are_rejected(self):
        for name in ["sklift/models.py", "requirements.txt", "setup.py", "pyproject.toml", "MANIFEST.in"]:
            with self.subTest(name=name):
                self.write(name, "unreleased change\n")
                target = self.commit("Change the package")
                with self.assertRaisesRegex(docs.PublicationError, "package release"):
                    docs.plan_docs(self.git, target, self.base, target, {V7})

    def test_renaming_package_code_into_docs_does_not_hide_its_removal(self):
        self.git.run("mv", "sklift/models.py", "docs/models.txt")
        target = self.commit("Move package code")
        with self.assertRaisesRegex(docs.PublicationError, "sklift/models.py"):
            docs.plan_docs(self.git, target, self.base, target, {V7})

    def test_an_unpublished_tag_does_not_change_the_documented_version(self):
        target = self.documentation_commit()
        self.git.run("tag", "v0.8.0")
        plan = docs.plan_docs(self.git, target, self.base, target, {V7})
        self.assertEqual(plan.release.version, V7)

    def test_a_newer_pypi_release_must_be_present_in_master(self):
        target = self.documentation_commit()
        self.next_release()
        with self.assertRaisesRegex(docs.PublicationError, "latest published"):
            docs.plan_docs(self.git, target, self.base, target, {V7, V8})

    def test_master_moving_after_the_button_was_clicked_requires_a_retry(self):
        target = self.documentation_commit()
        later = self.documentation_commit("Newer documentation\n")
        with self.assertRaisesRegex(docs.PublicationError, "master moved"):
            docs.plan_docs(self.git, target, self.base, later, {V7})

    def test_repeating_a_successful_publication_does_not_push(self):
        target = self.documentation_commit()
        plan = docs.plan_docs(self.git, target, target, target, {V7})
        self.assertFalse(plan.update)
        with patch.object(self.git, "run") as run:
            docs.publish(plan, self.git)
        run.assert_not_called()

    def test_a_new_release_can_follow_untagged_documentation_commits(self):
        current = self.documentation_commit()
        target = self.next_release()
        plan = docs.plan_release(self.git, target, current, target, "v0.8.0", {V7, V8})
        self.assertTrue(plan.update)
        self.assertEqual(plan.release.version, V8)
        self.assertFalse(plan.rebuild)

    def test_a_release_on_the_published_docs_commit_rebuilds_with_the_new_version(self):
        remote = Path(self.temporary.name) / "remote.git"
        subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
        self.git.run("remote", "add", "origin", str(remote))
        self.git.run("push", "origin", "master", "docs-release", "--tags")
        target = self.documentation_commit()
        self.git.run("push", "origin", "master")
        docs.publish(docs.plan_docs(self.git, target, self.base, target, {V7}), self.git)
        installations, _ = self.install("docs-release")
        self.assertEqual(installations[0][1]["env"][docs.PRETEND_VERSION], "0.7.0")

        self.git.run("tag", "-a", "v0.8.0", "-m", "Release 0.8.0")
        self.git.run("push", "origin", "refs/tags/v0.8.0")
        current = docs.Git(remote).resolve("refs/heads/docs-release")
        plan = docs.plan_release(self.git, target, current, target, "v0.8.0", {V7, V8})
        self.assertFalse(plan.update)
        self.assertTrue(plan.rebuild)
        self.assertEqual(plan.release.version, V8)
        with patch.object(docs, "rebuild_latest") as rebuild, patch.object(self.git, "run") as run:
            docs.publish(plan, self.git)
        run.assert_not_called()
        rebuild.assert_called_once_with()
        self.assertEqual(docs.Git(remote).resolve("refs/heads/docs-release"), target)
        installations, _ = self.install("docs-release", {V7, V8})
        self.assertEqual(installations[0][1]["env"][docs.PRETEND_VERSION], "0.8.0")

    def test_retrying_a_release_keeps_its_newer_documentation(self):
        current = self.documentation_commit()
        plan = docs.plan_release(self.git, self.base, current, current, "v0.7.0", {V7})
        self.assertFalse(plan.update)
        self.assertTrue(plan.rebuild)
        self.assertEqual(plan.current, current)

    def test_an_old_release_cannot_roll_back_a_newer_release(self):
        current = self.next_release()
        plan = docs.plan_release(self.git, self.base, current, current, "v0.7.0", {V7, V8})
        self.assertFalse(plan.update)
        self.assertEqual(plan.release.version, V8)
        self.assertFalse(plan.rebuild)
        with patch.object(docs, "rebuild_latest") as rebuild, patch.object(self.git, "run") as run:
            docs.publish(plan, self.git)
        run.assert_not_called()
        rebuild.assert_not_called()

    def test_a_tag_is_not_enough_without_a_successful_pypi_publication(self):
        target = self.next_release()
        with self.assertRaisesRegex(docs.PublicationError, "available on PyPI"):
            docs.plan_release(self.git, target, self.base, target, "v0.8.0", {V7})

    def test_a_release_outside_master_is_rejected(self):
        target = self.next_release()
        with self.assertRaisesRegex(docs.PublicationError, "belong to master"):
            docs.plan_release(self.git, target, self.base, self.base, "v0.8.0", {V7, V8})

    def test_diverged_histories_are_not_overwritten(self):
        current = self.documentation_commit()
        self.git.run("checkout", "--detach", self.base)
        target = self.next_release()
        with self.assertRaisesRegex(docs.PublicationError, "diverged"):
            docs.plan_release(self.git, target, current, target, "v0.8.0", {V7, V8})

    def test_versions_are_compared_numerically(self):
        self.git.run("tag", "v0.9.0")
        target = self.documentation_commit()
        self.git.run("tag", "v0.10.0")
        release = docs.released_ancestor(self.git, target, {V7, (0, 9, 0), (0, 10, 0)})
        self.assertEqual(release.version, (0, 10, 0))

    def test_concurrent_branch_movement_is_rejected_by_git(self):
        remote = Path(self.temporary.name) / "remote.git"
        subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
        self.git.run("remote", "add", "origin", str(remote))
        self.git.run("push", "origin", "master", "docs-release")
        target = self.documentation_commit()
        plan = docs.plan_docs(self.git, target, self.base, target, {V7})
        newer = self.documentation_commit("Another publisher's newer documentation\n")
        self.git.run("push", "origin", f"{newer}:refs/heads/docs-release")
        with self.assertRaisesRegex(docs.PublicationError, "git push failed"):
            docs.publish(plan, self.git)
        self.assertEqual(docs.Git(remote).resolve("refs/heads/docs-release"), newer)

    def test_successful_publication_moves_only_docs_release_and_creates_no_tag(self):
        remote = Path(self.temporary.name) / "remote.git"
        subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
        self.git.run("remote", "add", "origin", str(remote))
        self.git.run("push", "origin", "master", "docs-release", "--tags")
        target = self.documentation_commit()
        self.git.run("push", "origin", "master")
        plan = docs.plan_docs(self.git, target, self.base, target, {V7})
        docs.publish(plan, self.git)
        published = docs.Git(remote)
        self.assertEqual(published.resolve("refs/heads/docs-release"), target)
        self.assertEqual(published.resolve("refs/heads/master"), target)
        self.assertEqual(published.run("tag", "--list"), "v0.7.0")

    def test_dry_run_does_not_push(self):
        target = self.documentation_commit()
        plan = docs.plan_docs(self.git, target, self.base, target, {V7})
        with patch.object(self.git, "run") as run:
            docs.publish(plan, self.git, dry_run=True)
        run.assert_not_called()

    def test_dry_run_does_not_request_a_release_rebuild(self):
        plan = docs.plan_release(self.git, self.base, self.base, self.base, "v0.7.0", {V7})
        with patch.object(docs, "rebuild_latest") as rebuild, patch.object(self.git, "run") as run:
            docs.publish(plan, self.git, dry_run=True)
        run.assert_not_called()
        rebuild.assert_not_called()

    def install(self, identifier, versions=None):
        actual_run = subprocess.run
        installations = []

        def run(command, **kwargs):
            if command[:3] == [sys.executable, "-m", "pip"]:
                installations.append((command, kwargs))
                return subprocess.CompletedProcess(command, 0)
            if command[:2] == ["git", "fetch"]:
                return subprocess.CompletedProcess(command, 0, stdout="", stderr="")
            return actual_run(command, **kwargs)

        with patch.dict(os.environ, {"READTHEDOCS_GIT_IDENTIFIER": identifier}), \
                patch.object(docs, "published_versions", return_value={V7} if versions is None else versions) as releases, \
                patch.object(docs.subprocess, "run", side_effect=run):
            docs.install_docs(self.git)
        return installations, releases

    def test_read_the_docs_keeps_the_released_version_after_docs_only_changes(self):
        self.documentation_commit()
        installations, releases = self.install("docs-release")
        self.assertEqual(installations[0][1]["env"][docs.PRETEND_VERSION], "0.7.0")
        releases.assert_called_once()

    def test_read_the_docs_refuses_to_label_unreleased_code_as_a_release(self):
        self.write("sklift/models.py", "unreleased code\n")
        self.commit("Change the library")
        with self.assertRaisesRegex(docs.PublicationError, "package release"):
            self.install("docs-release")

    def test_tag_and_pr_builds_do_not_wait_for_pypi_or_override_their_version(self):
        for identifier in ["v0.8.0", "123"]:
            with self.subTest(identifier=identifier):
                installations, releases = self.install(identifier)
                releases.assert_not_called()
                self.assertEqual(installations[0][1]["env"].get(docs.PRETEND_VERSION),
                                 os.environ.get(docs.PRETEND_VERSION))


class CITests(unittest.TestCase):
    def setUp(self):
        self.target = "a" * 40
        self.run = {"id": 10, "head_sha": self.target, "head_branch": "master", "event": "push",
                    "status": "completed", "conclusion": "success"}
        self.jobs = [{"name": name, "status": "completed", "conclusion": "success"}
                     for name in ["Run pytest", "Build documentation"]]

    def verify(self, runs=None, jobs=None, truncated=False):
        runs = [self.run] if runs is None else runs
        jobs = self.jobs if jobs is None else jobs
        replies = [{"total_count": len(runs) + int(truncated), "workflow_runs": runs},
                   {"total_count": len(jobs), "jobs": jobs}]
        with patch.dict(os.environ, {"GH_TOKEN": "test-only-token"}), \
                patch.object(docs, "read_json", side_effect=replies):
            docs.require_successful_ci(self.target)

    def test_both_jobs_must_pass_on_the_exact_master_push(self):
        self.verify()

    def test_ci_on_another_commit_branch_or_event_does_not_count(self):
        for field, value in [("head_sha", "b" * 40), ("head_branch", "dev"), ("event", "pull_request")]:
            with self.subTest(field=field), self.assertRaisesRegex(docs.PublicationError, "No push CI"):
                self.verify([{**self.run, field: value}])

    def test_a_newer_failed_or_running_attempt_overrides_an_old_success(self):
        for status, conclusion in [("completed", "failure"), ("in_progress", None)]:
            with self.subTest(status=status), self.assertRaisesRegex(docs.PublicationError, "has not succeeded"):
                self.verify([self.run, {**self.run, "id": 11, "status": status, "conclusion": conclusion}])

    def test_skipped_or_missing_jobs_do_not_count_as_success(self):
        for jobs in [self.jobs[:1], [self.jobs[0], {**self.jobs[1], "conclusion": "skipped"}]]:
            with self.subTest(jobs=jobs), self.assertRaisesRegex(docs.PublicationError, "Both tests"):
                self.verify(jobs=jobs)

    def test_truncated_metadata_does_not_count_as_complete_ci(self):
        with self.assertRaisesRegex(docs.PublicationError, "truncated"):
            self.verify(truncated=True)


class MetadataTests(unittest.TestCase):
    def test_only_published_non_yanked_stable_releases_are_used(self):
        data = {"releases": {"0.7.0": [{"yanked": False}], "0.8.0": [],
                             "0.9.0": [{"yanked": True}], "0.10.0rc1": [{"yanked": False}]}}
        with patch.object(docs, "read_json", return_value=data):
            self.assertEqual(docs.published_versions(), {V7})

    def test_github_authentication_cannot_be_sent_to_pypi(self):
        with self.assertRaisesRegex(docs.PublicationError, "restricted"):
            docs.read_json(docs.PYPI_URL, token="test-only-token")

    def test_manual_publication_requires_master_and_manual_dispatch(self):
        env = {"GITHUB_REPOSITORY": docs.REPOSITORY, "GITHUB_SHA": "a" * 40,
               "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": "refs/heads/dev"}
        with patch.dict(os.environ, env), patch.object(sys, "argv", ["docs_release.py", "publish-docs"]), \
                patch.object(docs.Git, "resolve", return_value="a" * 40), \
                patch.object(docs, "require_successful_ci") as ci:
            with self.assertRaisesRegex(docs.PublicationError, "Branch: master"):
                docs.main()
            ci.assert_not_called()


class RebuildTests(unittest.TestCase):
    def setUp(self):
        self.url = "https://app.readthedocs.org/api/v2/webhook/scikit-uplift/123/"
        self.token = "rtd-test+only&token=value/ü"
        env = patch.dict(os.environ, {"READTHEDOCS_WEBHOOK_URL": self.url,
                                      "READTHEDOCS_WEBHOOK_TOKEN": self.token,
                                      "READTHEDOCS_TOKEN": "legacy-personal-test-only",
                                      "GH_TOKEN": "github-test-only"})
        env.start()
        self.addCleanup(env.stop)
        opener = patch.object(docs, "build_opener")
        self.factory = opener.start()
        self.addCleanup(opener.stop)
        self.open = self.factory.return_value.open
        self.response = self.open.return_value.__enter__.return_value
        self.response.status = 200
        self.success = {"build_triggered": True, "project": "scikit-uplift", "versions": ["latest"]}
        self.response.read.return_value = json.dumps(self.success).encode()

    def test_latest_is_requested_with_the_project_integration_token_in_the_body(self):
        docs.rebuild_latest()
        request = self.open.call_args.args[0]
        self.assertEqual(request.full_url, self.url)
        self.assertEqual(request.get_method(), "POST")
        self.assertIsNone(request.get_header("Authorization"))
        self.assertEqual(request.get_header("Content-type"), "application/x-www-form-urlencoded")
        self.assertEqual(parse_qs(request.data.decode()), {"branches": ["docs-release"], "token": [self.token]})
        self.assertEqual(self.open.call_args.kwargs["timeout"], 30)

    def test_missing_integration_settings_fail_before_making_a_request(self):
        for name in ["READTHEDOCS_WEBHOOK_URL", "READTHEDOCS_WEBHOOK_TOKEN"]:
            with self.subTest(name=name), patch.dict(os.environ, {name: ""}):
                with self.assertRaisesRegex(docs.PublicationError, name):
                    docs.rebuild_latest()
        self.open.assert_not_called()

    def test_a_personal_api_token_cannot_replace_the_integration_token(self):
        with patch.dict(os.environ, {"READTHEDOCS_WEBHOOK_TOKEN": ""}):
            with self.assertRaisesRegex(docs.PublicationError, "READTHEDOCS_WEBHOOK_TOKEN"):
                docs.rebuild_latest()
        self.open.assert_not_called()

    def test_only_this_projects_canonical_webhook_url_is_allowed(self):
        urls = [self.url.replace("scikit-uplift", "another-project"),
                self.url.replace("app.readthedocs.org", "example.invalid"),
                self.url.replace("https://", "http://"),
                self.url.replace("https://", "https://user:password@"),
                self.url + "?token=unexpected", self.url.replace("123", "not-an-id"),
                self.url.replace("123/", "123/../456/"), self.url.rstrip("/")]
        for url in urls:
            with self.subTest(url=url), patch.dict(os.environ, {"READTHEDOCS_WEBHOOK_URL": url}):
                with self.assertRaisesRegex(docs.PublicationError, "READTHEDOCS_WEBHOOK_URL"):
                    docs.rebuild_latest()
        self.open.assert_not_called()

    def test_only_an_accepted_build_request_counts_as_success(self):
        for status in [202, 204]:
            with self.subTest(status=status):
                self.response.status = status
                with self.assertRaisesRegex(docs.PublicationError, "did not accept"):
                    docs.rebuild_latest()

    def test_http_success_without_a_latest_build_is_rejected(self):
        results = [{**self.success, "build_triggered": False},
                   {**self.success, "build_triggered": "true"},
                   {**self.success, "project": "another-project"},
                   {**self.success, "versions": ["docs-release"]},
                   {**self.success, "versions": None}, {}, None, []]
        for result in results:
            with self.subTest(result=result):
                self.response.read.return_value = json.dumps(result).encode()
                with self.assertRaisesRegex(docs.PublicationError, "did not trigger"):
                    docs.rebuild_latest()

    def test_invalid_or_oversized_responses_are_rejected(self):
        for body in [b"not JSON", b" " * 65_537]:
            with self.subTest(size=len(body)):
                self.response.read.return_value = body
                with self.assertRaisesRegex(docs.PublicationError, "Could not request"):
                    docs.rebuild_latest()
        self.response.read.assert_called_with(65_537)

    def test_network_and_api_errors_fail_without_logging_secrets(self):
        for error in [URLError(self.token), HTTPError(self.url, 403, self.token, {}, None)]:
            with self.subTest(error=type(error).__name__):
                self.open.side_effect = error
                with self.assertRaises(docs.PublicationError) as caught:
                    docs.rebuild_latest()
                self.assertIn("retry the documentation job", str(caught.exception))
                self.assertNotIn(self.token, str(caught.exception))

    def test_redirects_do_not_forward_the_integration_token(self):
        self.factory.side_effect = build_opener
        for status in [301, 302, 303, 307, 308]:
            headers = Message()
            headers["Location"] = "https://example.invalid/collect"
            response = addinfourl(BytesIO(b""), headers, self.url, code=status)
            response.msg = "Redirect"
            with self.subTest(status=status), \
                    patch.object(HTTPSHandler, "https_open", return_value=response) as transport:
                with self.assertRaisesRegex(docs.PublicationError, "Could not request"):
                    docs.rebuild_latest()
                transport.assert_called_once()


if __name__ == "__main__":
    unittest.main()
