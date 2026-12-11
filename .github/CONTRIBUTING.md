# Contributing to scikit-uplift

First off, thanks for taking the time to contribute! 🙌👍🎉

All development is done on GitHub: https://github.com/maks-sh/scikit-uplift.

## Submitting a bug report or a feature request

We use GitHub issues to track all bugs and feature requests.
Feel free to open an issue if you have found a bug or wish to see a feature implemented at https://github.com/maks-sh/scikit-uplift/issues.

## Contributing code

### How to contribute

The code in the master branch should meet the current release. 
So, please make a pull request to the ``dev`` branch.

1. Fork the [project repository](https://github.com/maks-sh/scikit-uplift).
2. Clone your fork of the scikit-uplift repo from your GitHub account to your local disk:
    ``` bash
    $ git clone https://github.com/YourName/scikit-uplift
    $ cd scikit-uplift
    ```
3. Add the upstream remote. This saves a reference to the main scikit-uplift repository, which you can use to keep your repository synchronized with the latest changes:
    ``` bash
    $ git remote add upstream https://github.com/maks-sh/scikit-uplift.git
    ```
4. Synchronize your ``dev`` branch with the upstream ``dev`` branch:
    ``` bash
    $ git checkout dev
    $ git pull upstream dev
    ```
5. Create a feature branch to hold your development changes:
    ``` bash
    $ git checkout -b feature/my_new_feature
    ```
    and start making changes. Always use a feature branch. It’s a good practice.
6. Develop the feature on your feature branch on your computer, using Git to do the version control. When you’re done editing, add changed files using ``git add .`` and then ``git commit``
Then push the changes to your GitHub account with:

    ``` bash
    $ git push -u origin feature/my_new_feature
    ```
7. Create a pull request from your fork into ``dev`` branch.

### Merging pull requests

Pull requests into `dev` and `master` must pass the tests, documentation build,
and distribution checks. CodeRabbit automatically reviews changes and leaves
feedback. A reviewer with write access can approve the PR. The repository
owner can also choose to bypass the approval when merging a PR manually.
The required CI checks apply in both cases.

After the test workflow finishes, a separate workflow posts a compact coverage and
test summary with a link to the full CI report. It updates the same PR comment on
subsequent runs and labels the tested merge, head and base revisions. Reports must
match GitHub's run-to-PR association and the PR revision at the publisher's final
lookup; unverifiable runs (including fork runs with no PR association) are skipped.
Report parsing uses a read-only job. A separate publisher revalidates the PR and
bounded numeric summary before writing; it does not download reports or run PR
code. Tests retain read-only permissions.

The comment is a snapshot of the displayed revision. GitHub's comment API cannot
make the write conditional on the PR revision: the PR can move after the final
lookup, during the write or later. Missing or rejected newer reports leave the
previous snapshot in place. Use the required CI checks to assess the current PR;
the coverage comment is advisory.
The comment workflow must be present on the default branch (`master`) to activate.

### Publishing a release

The release tag sets the version in both distributions and in `sklift.__version__`.
Before the first release, a PyPI project owner must add a GitHub Trusted Publisher in
[scikit-uplift's publishing settings](https://pypi.org/manage/project/scikit-uplift/settings/publishing/).
Use owner `maks-sh`, repository `scikit-uplift`, workflow filename `PyPi_upload.yml`
and environment `pypi`. The publishing job authenticates using GitHub OIDC.

Merge release changes into `dev`, including the entry in `docs/changelog.md`.
Open a pull request into `master` from `dev` or from the release branch agreed for this release.
Once it is merged, fetch the release commit and compare its SHA with the merged pull request.

```bash
git fetch origin master
release_commit=$(git rev-parse origin/master)
echo "$release_commit"
```

Wait for CI to pass on that SHA. Then tag that commit and push the tag.
For example, for version `0.6.0`, run in the same shell:

```bash
release_tag=v0.6.0
git tag -a "$release_tag" "$release_commit" -m "Release ${release_tag#v}"
git push origin "refs/tags/$release_tag"
```

A `vMAJOR.MINOR.PATCH` tag starts the test suite, documentation build, and package build.
Once the checks pass, GitHub Actions uploads the checked wheel and source distribution to PyPI.
Pull requests changing the packaging or release workflow also build and check the distributions.

Read the Docs builds [the public guide](https://www.uplift-modeling.com/en/latest/)
from `docs-release`. After a successful PyPI upload, the workflow advances this branch
when the release has a higher version and its tagged commit descends from the current
`docs-release` commit. Merging into `master` alone leaves the guide on the previous release.

If another release updates the branch during the push, rerun the failed job so it can
check the latest version. If the tagged commit and `docs-release` have diverged, the
guide stays on its previous release. A maintainer must reconcile the two histories on
`master` and publish a new release from that history. Retrying the original tag cannot
resolve the divergence.

#### Sync master back into dev

After successful PyPI publication, open a pull request with **base `dev`** and **head `master`**,
including when a release branch was used for the PR into `master`. Choose **Create a merge commit**.
Squash and rebase merges can copy the changes without preserving the tagged commit in the history of `dev`.

After the PR merges, set `release_tag` to the exact tag just published, then run:

```bash
git fetch origin refs/heads/dev:refs/remotes/origin/dev "refs/tags/${release_tag:?}:refs/tags/${release_tag}"
git merge-base --is-ancestor "refs/tags/${release_tag}^{commit}" origin/dev
```

The ancestry check exits silently with status 0 when `dev` contains the tagged commit.
Status 1 means the commit is still missing. Check the merged PR and its merge method before
marking the release complete.

### Weekly PyPI compatibility

The weekly matrix uses one selected version across Python 3.11–3.15. Each job
first downloads a compatible wheel without installing it, then checks its current
PyPI yank status and SHA-256 before installing that exact local file. A withdrawn,
unavailable or mismatched wheel fails the job instead of selecting another release.
Yanking after this final check cannot stop code already being installed or run;
cancel active compatibility runs if a release must be withdrawn immediately.

### Styleguides

#### Python

We follow the PEP8 style guide for Python. Docstrings follow google style.

#### Git Commit Messages

* Use the present tense ("Add feature" not "Added feature")
* Use the imperative mood ("Move cursor to..." not "Moves cursor to...")
* Limit the first line to 72 characters or less
* Reference issues and pull requests liberally after the first line
