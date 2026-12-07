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
when the release has a higher version than the published release in its history and
its tagged commit descends from the current `docs-release` commit. Documentation-only
commits may follow a release tag on this branch. Merging into `master` alone leaves
the public guide unchanged.

Release publication and manual documentation publication share a concurrency group.
Up to 100 pending jobs are queued instead of replacing the waiting publication.
Both reject a push if another process has moved `docs-release` since the check. Rerun
the job to check its latest state. Repeating a release keeps documentation that already
includes that release or a newer one. When the branch already contains the release,
the job explicitly requests a rebuild of `/en/latest/` so that a new tag on an
already-published commit updates the displayed package version too. Repeating an
older release leaves documentation for the newer release alone.

For these rebuilds, configure a dedicated integration for this project:

1. Open the [scikit-uplift project on Read the Docs](https://app.readthedocs.org/projects/scikit-uplift/)
   with a maintainer account. Go to **Settings → Integrations → Add integration**,
   select **Generic API incoming webhook**, and save it. Keep the existing GitHub
   integration for ordinary branch updates.
2. Open the new integration's details and copy its **Webhook URL** and **Token**.
   The URL must have the form
   `https://app.readthedocs.org/api/v2/webhook/scikit-uplift/<id>/`.
3. In GitHub, open **Settings → Secrets and variables → Actions** for this repository.
   Under [Variables](https://github.com/maks-sh/scikit-uplift/settings/variables/actions),
   add `READTHEDOCS_WEBHOOK_URL` with the webhook URL. Under
   [Secrets](https://github.com/maks-sh/scikit-uplift/settings/secrets/actions), add
   `READTHEDOCS_WEBHOOK_TOKEN` with the integration's token.

This integration token can trigger builds only for `scikit-uplift`. The workflow
sends it in the POST body to that project's webhook, rejects redirects, and verifies
that the response confirms a build of `latest`. It does not use a personal API token
or the earlier `READTHEDOCS_TOKEN` secret. See the
[generic integration documentation](https://docs.readthedocs.com/platform/stable/guides/setup/git-repo-manual.html#using-the-generic-api-integration).

These settings are used only for an explicit rebuild when no branch push is needed;
ordinary branch updates use the existing Git integration. Missing settings or a failed
rebuild request fail the documentation job and can be retried after fixing access.
An accepted request starts a separate RTD build; check its outcome on Read the Docs.

If the two histories have diverged, reconcile
them on `master` before publishing again; retrying the same commit cannot resolve
the divergence.

Continue development on `dev` after the release.

### Publishing documentation without a package release

Merge the documentation changes into `dev` and then `master`. If `dev` also contains
unreleased library changes, prepare a documentation-only fix from `master` and merge
it into both branches instead.

Once the tests and documentation build pass on the resulting `master` commit:

1. Open [Actions](https://github.com/maks-sh/scikit-uplift/actions).
2. Select **Publish documentation**.
3. Click **Run workflow**, select **Branch: master**, then click **Run workflow**.

This workflow is manual only. Its button becomes available after the workflow file
is merged into `master`. It verifies the latest push CI run on the exact commit and
compares the changes with the latest non-yanked stable version published on PyPI.
Pages, assets, notebooks, citation metadata and the documentation publishing tools
are allowed. Package implementation, dependencies and packaging changes require a
package release. If CI is pending or `master` has moved since the run was started,
wait for the current commit's checks and run the workflow again.

The workflow advances `docs-release` without creating a tag or uploading to PyPI.
Read the Docs rebuilds `/en/latest/` through its existing integration. When building
this branch, the package is installed with the version of the published release in
its history, so documentation updates for `0.7.0` still display `0.7.0` rather than a
development version. Unreleased package code is rejected during that installation
too. Tag builds and pull request builds retain their normal source-derived versions;
tag builds can start before the corresponding PyPI upload completes.

Documentation under a versioned tag URL, such as `/en/v0.7.0/`, remains a snapshot
of that tag. Check the Read the Docs build and the public `/en/latest/` pages after
the workflow succeeds; moving the branch starts that separate build.

### Styleguides

#### Python

We follow the PEP8 style guide for Python. Docstrings follow google style.

#### Git Commit Messages

* Use the present tense ("Add feature" not "Added feature")
* Use the imperative mood ("Move cursor to..." not "Moves cursor to...")
* Limit the first line to 72 characters or less
* Reference issues and pull requests liberally after the first line
