import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import review_policy as policy


def user(user_id, login, kind="User"):
    return {"id": user_id, "login": login, "type": kind}


OWNER = user(1, "owner")
MEMBER = user(2, "member")
GUEST = user(3, "guest")
BOT = user(6, "reviewer", "Bot")
OTHER_BOT = user(4, "different-bot", "Bot")


def pull(author, number=1):
    return {
        "number": number, "changed_files": 0, "user": author, "state": "open", "mergeable": True,
        "html_url": f"https://example.org/pull/{number}",
        "head": {"sha": "head", "repo": {"owner": author}},
        "base": {"ref": "dev", "repo": {"owner": OWNER}}, "merge_commit_sha": f"merge-{number}",
    }


def vote(actor, state="APPROVED", sha="head", order=1):
    return {"id": order, "user": actor, "state": state, "commit_id": sha}


class ReviewPolicyTest(unittest.TestCase):
    def test_votes(self):
        cases = [
            (OWNER, [], "success"),
            (user(OWNER["id"], "renamed-owner"), [], "success"),
            (OWNER, [vote(BOT, "CHANGES_REQUESTED")], "success"),
            (GUEST, [], "pending"),
            (GUEST, [vote(BOT), vote(OTHER_BOT)], "pending"),
            (GUEST, [vote(MEMBER)], "success"),
            (GUEST, [vote(OWNER), vote(BOT, "CHANGES_REQUESTED")], "success"),
            (MEMBER, [vote(MEMBER)], "pending"),
            (GUEST, [vote(user(5, "reader"))], "pending"),
            (GUEST, [vote(MEMBER), vote(MEMBER, "DISMISSED", order=2)], "pending"),
            (GUEST, [vote(MEMBER), vote(MEMBER, "CHANGES_REQUESTED", order=2)], "pending"),
            (GUEST, [vote(MEMBER), vote(MEMBER, "COMMENTED", order=2)], "success"),
            (GUEST, [vote(MEMBER, sha="old")], "pending"),
        ]
        for author, reviews, expected in cases:
            with self.subTest(author=author, reviews=reviews), patch.object(policy, "api", return_value=reviews) as api:
                state, _ = policy.review_decision("owner/repo", pull(author), {"owner", "member"}.__contains__)
                self.assertEqual(state, expected)
                if author["id"] == OWNER["id"]:
                    api.assert_not_called()

    def test_package_paths_match_the_workflow(self):
        workflow = (Path(__file__).resolve().parents[1] / "workflows/PyPi_upload.yml").read_text()
        paths = workflow.split("    paths:\n", 1)[1].split("\n\n", 1)[0].splitlines()
        self.assertEqual({item.strip().removeprefix("- ").strip("'") for item in paths}, policy.PACKAGE_PATHS)

    def test_package_build(self):
        pr = dict(pull(OWNER), changed_files=1)
        def run(conclusion, app_id=15368, run_id=1):
            return {"id": run_id, "status": "completed" if conclusion else "in_progress",
                    "app": {"id": app_id}, "name": "Build and check distributions", "conclusion": conclusion}
        for file, runs, expected in [
            ({"filename": "docs/example.rst"}, [], None),
            ({"filename": "setup.py"}, [], "pending"),
            ({"filename": "moved", "previous_filename": "setup.py"}, [run("failure")], "failure"),
            ({"filename": "setup.py"}, [run("success", app_id=123)], "pending"),
            ({"filename": "setup.py"}, [run("success"), run(None, run_id=2)], "pending"),
            ({"filename": "setup.py"}, [run("success")], None),
        ]:
            with self.subTest(file=file, runs=runs), patch.object(policy, "api", side_effect=[[file], {"check_runs": runs}]):
                decision = policy.package_decision("owner/repo", pr)
                self.assertEqual(decision[0] if decision else None, expected)

    def test_squash_uses_the_current_head_even_if_github_recreates_the_merge(self):
        for merge_sha in ("first-test-merge", "replacement", None):
            with self.subTest(merge_sha=merge_sha):
                pr = dict(pull(OWNER), merge_commit_sha=merge_sha, mergeable=None)
                with patch.object(policy, "api", side_effect=[[pr], pr, [], []]), patch.object(policy, "publish_status") as publish:
                    policy.reconcile("owner/repo", publish=True)
                publish.assert_called_once_with("owner/repo", "head", "success",
                                                "#1: PR authored by the repository owner", pr["html_url"])

    def test_same_head_needs_every_open_pr_to_pass(self):
        owner, guest = pull(OWNER, 1), pull(GUEST, 2)
        guest["base"]["ref"] = "master"
        for prs in ([owner, guest], [guest, owner]):
            with self.subTest(prs=prs):
                replies = [prs]
                for pr in prs:
                    replies.extend([pr, []])
                replies.append([])
                with patch.object(policy, "api", side_effect=replies), patch.object(policy, "publish_status") as publish:
                    policy.reconcile("owner/repo", publish=True)
                publish.assert_called_once_with("owner/repo", "head", "pending",
                                                "#2: Waiting for a maintainer to approve this revision", guest["html_url"])

    def test_distinct_heads_receive_independent_results(self):
        owner, guest = pull(OWNER, 1), pull(GUEST, 2)
        guest["head"]["sha"] = "contributor-head"
        with patch.object(policy, "api", side_effect=[[owner, guest], owner, [], guest, [], []]), \
             patch.object(policy, "publish_status") as publish:
            policy.reconcile("owner/repo", publish=True)
        self.assertEqual({c.args[1]: c.args[2] for c in publish.call_args_list},
                         {"head": "success", "contributor-head": "pending"})

    def test_revoke_only_an_inactive_head(self):
        closed = dict(pull(OWNER), updated_at="9999-01-01T00:00:00Z")
        active = pull(OWNER, 2)
        for open_prs in ([], [active]):
            replies = [open_prs, active, [], [closed]] if open_prs else [[], [closed]]
            with self.subTest(open_prs=open_prs), patch.object(policy, "api", side_effect=replies), \
                 patch.object(policy, "publish_status") as publish:
                policy.reconcile("owner/repo", publish=True)
                self.assertEqual(publish.call_count, 1)
                self.assertEqual(publish.call_args.args[2], "success" if open_prs else "pending")
                self.assertEqual(publish.call_args.kwargs.get("withdraw_only", False), not open_prs)

    def test_withdraws_a_passing_status_on_a_later_page(self):
        first_page = {"statuses": [{"context": f"ci-{n}"} for n in range(100)]}
        second_page = {"statuses": [{"context": policy.STATUS, "state": "success",
                                     "description": "Earlier PR approved", "target_url": "old"}]}
        with patch.object(policy, "api", side_effect=[first_page, second_page, {}]) as api:
            policy.publish_status("owner/repo", "head", "pending", "Rechecking", "pr", withdraw_only=True)
        self.assertEqual(api.call_args_list[1].args[0], "repos/owner/repo/commits/head/status?per_page=100&page=2")
        self.assertEqual(api.call_args_list[-1].kwargs["fields"]["state"], "pending")
