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
BOT = user(policy.CODERABBIT_BOT_ID, "reviewer", "Bot")
OTHER_BOT = user(4, "different-bot", "Bot")


def pull(author, number=1):
    return {
        "number": number, "user": author, "state": "open", "mergeable": True,
        "html_url": f"https://example.org/pull/{number}",
        "head": {"sha": "head", "repo": {"owner": author}},
        "base": {"ref": "dev", "repo": {"owner": OWNER}}, "merge_commit_sha": f"merge-{number}",
    }


def vote(actor, state="APPROVED", sha="head", order=1):
    return {"id": order, "user": actor, "state": state, "commit_id": sha}


class ReviewPolicyTest(unittest.TestCase):
    def test_votes(self):
        cases = [
            (OWNER, [vote(BOT)], []),
            (user(OWNER["id"], "renamed-owner"), [vote(BOT)], []),
            (OWNER, [vote(MEMBER)], ["CodeRabbit"]),
            (GUEST, [vote(BOT)], ["a maintainer"]),
            (GUEST, [vote(MEMBER)], ["CodeRabbit"]),
            (GUEST, [vote(BOT), vote(MEMBER)], []),
            (GUEST, [vote(OWNER), vote(MEMBER)], ["CodeRabbit"]),
            (MEMBER, [vote(BOT), vote(MEMBER)], ["a maintainer"]),
            (GUEST, [vote(BOT), vote(user(5, "reader"))], ["a maintainer"]),
            (GUEST, [vote(BOT), vote(OTHER_BOT)], ["a maintainer"]),
            (OWNER, [vote(OTHER_BOT)], ["CodeRabbit"]),
            (GUEST, [vote(BOT), vote(MEMBER), vote(MEMBER, "DISMISSED", order=2)], ["a maintainer"]),
            (OWNER, [vote(BOT), vote(BOT, "CHANGES_REQUESTED", order=2)], ["CodeRabbit"]),
            (GUEST, [vote(BOT), vote(MEMBER), vote(MEMBER, "COMMENTED", order=2)], []),
            (OWNER, [vote(BOT, sha="old")], ["CodeRabbit"]),
            (GUEST, [vote(BOT), vote(MEMBER, sha="old")], ["a maintainer"]),
        ]
        for author, reviews, expected in cases:
            with self.subTest(author=author, reviews=reviews):
                self.assertEqual(policy.missing_approvals(
                    pull(author), reviews, {"owner", "member"}.__contains__,
                ), expected)

    def test_same_head_on_two_prs(self):
        with patch.object(policy, "api", side_effect=[
            [pull(OWNER, 1), pull(GUEST, 2)], pull(OWNER, 1), [vote(BOT)], pull(GUEST, 2), [vote(BOT)],
        ]), patch.object(policy, "publish_status") as publish:
            policy.reconcile("owner/repo", publish=True)
        states = {call.args[1]: call.args[2] for call in publish.call_args_list if not call.kwargs["withdraw_only"]}
        self.assertEqual(states, {"merge-1": "success", "merge-2": "pending"})

    def test_owner_approval_is_only_published_on_the_test_merge_commit(self):
        for merge_sha in ["merge-1", None, "head"]:
            with self.subTest(merge_sha=merge_sha):
                pr = dict(pull(OWNER), merge_commit_sha=merge_sha)
                with patch.object(policy, "api", side_effect=[[pr], pr, [vote(BOT)]]), \
                     patch.object(policy, "publish_status") as publish:
                    policy.reconcile("owner/repo", publish=True)
                states = {call.args[1]: call.args[2] for call in publish.call_args_list if not call.kwargs["withdraw_only"]}
                self.assertNotIn("head", states)
                self.assertEqual({sha for sha, state in states.items() if state == "success"},
                                 {"merge-1"} if merge_sha == "merge-1" else set())

    def test_waits_for_github_to_compute_a_merge(self):
        listed = pull(OWNER)
        for mergeable in (None, False, True):
            with self.subTest(mergeable=mergeable):
                current = dict(listed, mergeable=mergeable, merge_commit_sha="fresh-merge")
                with patch.object(policy, "api", side_effect=[[listed], current, [vote(BOT)]]) as api, \
                     patch.object(policy, "publish_status") as publish:
                    policy.reconcile("owner/repo", publish=True)
                api.assert_any_call("repos/owner/repo/pulls/1")
                states = {c.args[1]: c.args[2] for c in publish.call_args_list}
                self.assertEqual(states[listed["merge_commit_sha"]], "pending")
                self.assertEqual(states["fresh-merge"], "success" if mergeable else "pending")
                passing = {c.args[1] for c in publish.call_args_list if c.args[2] == "success"}
                self.assertEqual(passing, {"fresh-merge"} if mergeable else set())

    def test_revokes_success_while_mergeability_is_unknown(self):
        pr = dict(pull(GUEST), mergeable=None)
        with patch.object(policy, "api", side_effect=[[pr], pr, [vote(BOT)]]), \
             patch.object(policy, "publish_status") as publish:
            policy.reconcile("owner/repo", publish=True)
        states = {c.args[1]: c.args[2] for c in publish.call_args_list if not c.kwargs["withdraw_only"]}
        self.assertEqual(states, {"merge-1": "pending"})

    def test_withdraws_a_closed_prs_pass_from_a_reused_head(self):
        pr = dict(pull(GUEST), mergeable=None, merge_commit_sha=None)
        for previous in ([], [{"context": policy.STATUS, "state": "success",
                                "description": "Earlier PR approved", "target_url": "old"}]):
            with self.subTest(previous=previous):
                responses = [[pr], pr, [vote(BOT)], {"statuses": previous}, {}]
                with patch.object(policy, "api", side_effect=responses) as api:
                    policy.reconcile("owner/repo", publish=True)
                writes = [c for c in api.call_args_list if "fields" in c.kwargs]
                self.assertEqual(len(writes), int(bool(previous)))
                if writes:
                    self.assertEqual(writes[0].args[0], "repos/owner/repo/statuses/head")
                    self.assertEqual(writes[0].kwargs["fields"]["state"], "pending")

    def test_withdraws_a_passing_status_on_a_later_page(self):
        first_page = {"statuses": [{"context": f"ci-{n}"} for n in range(100)]}
        second_page = {"statuses": [{"context": policy.STATUS, "state": "success",
                                     "description": "Earlier PR approved", "target_url": "old"}]}
        with patch.object(policy, "api", side_effect=[first_page, second_page, {}]) as api:
            policy.publish_status("owner/repo", "head", "pending", "Rechecking", "pr", withdraw_only=True)
        self.assertEqual(api.call_args_list[1].args[0], "repos/owner/repo/commits/head/status?per_page=100&page=2")
        self.assertEqual(api.call_args_list[-1].kwargs["fields"]["state"], "pending")
