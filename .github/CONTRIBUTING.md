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

### Publishing a release

The release tag sets the version in both distributions and in `sklift.__version__`.
Before the first release, a PyPI project owner must add a GitHub Trusted Publisher in
[scikit-uplift's publishing settings](https://pypi.org/manage/project/scikit-uplift/settings/publishing/).
Use owner `maks-sh`, repository `scikit-uplift`, workflow filename `PyPi_upload.yml`
and environment `pypi`. The publishing job authenticates using GitHub OIDC.

Merge release changes into `dev`, including the entry in `docs/changelog.md`.
Open a pull request from `dev` to `master`. Once it is merged, fetch the
release commit and compare its SHA with the merged pull request.

```bash
git fetch origin master
release_commit=$(git rev-parse origin/master)
echo "$release_commit"
```

Wait for CI to pass on that SHA. Then tag that commit and push the tag.
For example, for version `0.6.0`, run in the same shell:

```bash
git tag -a v0.6.0 "$release_commit" -m "Release 0.6.0"
git push origin refs/tags/v0.6.0
```

A `vMAJOR.MINOR.PATCH` tag starts the test suite, documentation build, and package build.
Once the checks pass, GitHub Actions uploads the checked wheel and source distribution to PyPI.
Pull requests changing the packaging or release workflow also build and check the distributions.

Read the Docs builds [the public guide](https://www.uplift-modeling.com/en/latest/)
from `docs-release`. After a successful PyPI upload, the workflow advances this branch
when the release has a higher version than the latest release tag in the branch's
history and its tagged commit descends from the current `docs-release` commit.
Documentation-only commits may follow that tag. Merging into `master` alone leaves
the public guide unchanged.

If another release updates the branch during the push, rerun the failed job so it can
check the latest version. If the tagged commit and `docs-release` have diverged, the
guide stays on its previous release. A maintainer must reconcile the two histories on
`master` and publish a new release from that history. Retrying the original tag cannot
resolve the divergence.

Continue development on `dev` after the release.

### Updating documentation between releases

Merge documentation changes into `dev` and `master`. If `dev` also contains unreleased
library changes, prepare the docs-only fix from `master` and merge it into both branches.
Capture the intended `master` commit once and review its diff from the current package
tag. For 0.7.0:

```bash
git fetch origin master docs-release --tags
docs_sha=$(git rev-parse origin/master)
echo "$docs_sha"
git diff --stat v0.7.0 "$docs_sha"
```

Verify that CI passed for **that exact SHA** and that the diff contains only documentation
changes. In the same shell, advance `docs-release` with a normal fast-forward push:

```bash
if git merge-base --is-ancestor origin/docs-release "$docs_sha"; then
    git push origin "$docs_sha:refs/heads/docs-release"
fi
```

The push starts a build through the existing Read the Docs integration. To repeat a
build, open the [RTD project](https://app.readthedocs.org/projects/scikit-uplift/), select
**latest**, and click **Build version**. Verify the build's commit and the public pages.

RTD installs `docs-release` with the latest non-yanked stable package version published
on PyPI whose tag is in that commit's history. Docs-only commits after `v0.7.0` therefore
continue to display `0.7.0`. The installer rejects changes to package code, dependencies
and packaging instead of labelling unreleased code as a release. Tag and PR builds
retain their normal version behavior and can start before a PyPI upload completes.

Keep documentation commits in `master` so the next package release includes their
history. If a release job finds that `docs-release` already contains its tag, it keeps
the branch and prints the SHA and version to verify after a manual **Build version →
latest** in RTD. This also refreshes the version when a new tag points to an already
published docs commit. Tagged documentation URLs remain snapshots of their tags.

### Styleguides

#### Python

We follow the PEP8 style guide for Python. Docstrings follow google style.

#### Git Commit Messages

* Use the present tense ("Add feature" not "Added feature")
* Use the imperative mood ("Move cursor to..." not "Moves cursor to...")
* Limit the first line to 72 characters or less
* Reference issues and pull requests liberally after the first line
