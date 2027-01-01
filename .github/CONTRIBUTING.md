# Contributing to scikit-uplift

Open contributor pull requests against `dev` in [maks-sh/scikit-uplift](https://github.com/maks-sh/scikit-uplift).
Maintainers handle release PRs into `master` and publication to PyPI.

## Submitting a bug report or a feature request

Use [GitHub Issues](https://github.com/maks-sh/scikit-uplift/issues). For a bug, include a small
example, the package version, and the expected and observed behavior.

## Contributing code

### How to contribute

Fork the project and clone your fork, replacing `YOUR-USERNAME` with your GitHub username.
In this checkout, `origin` points to your fork and `upstream` to the project.

```sh
git clone https://github.com/YOUR-USERNAME/scikit-uplift.git
cd scikit-uplift
git remote add upstream https://github.com/maks-sh/scikit-uplift.git
git fetch upstream dev && git switch --no-track -c feature/my-change upstream/dev
```

Use a descriptive branch name. Before opening the PR, check the parts of the project you changed.

- For a fix, add a regression test that exercises the failing behavior and update affected examples.
- For a new public model, metric or dataset, include a public API test and reference entry,
  a User Guide section or page, and a runnable example in a new or existing notebook. Link the
  guide to the API and tutorial. For a dataset, include an exploratory data analysis (EDA) using the public loader.
  Exercise scikit-learn pipelines for new models, parameter search for tunable models and cross-validation
  for metrics intended for model selection. See the [library](../sklift/AGENTS.md),
  [dataset](../sklift/datasets/AGENTS.md) and [notebook](../notebooks/AGENTS.md) guides.
- In a fresh Python environment, reproduce the checkout tests with `python -m pip install . -r test_requirements.txt`
  and `python -m pytest`. For changes to documentation or notebooks, follow the
  [HTML build and tutorial checks](../docs/AGENTS.md#check-the-built-site) and open the affected pages.

Stage the files for your change, commit, and push your topic branch to your fork
(`git push -u origin feature/my-change` in the example). Open the PR with base `maks-sh/scikit-uplift:dev`.
Describe the behavior change, link the issue if applicable, record what you tested, and include a
[release note](#writing-a-changelog-entry) for user-visible changes.

### Merging pull requests

On every PR into `dev` or `master`, GitHub requires **Run pytest**, **Build documentation** and
**Build and check distributions**. CodeRabbit supplies review feedback. A reviewer with write
access can approve the PR. The owner can bypass the approval requirement when merging manually.
The three CI checks still apply.

The [coverage comment](workflows/coverage-comment.yml) identifies the tested merge, head and base
revisions. It may show an older run or be absent, including for fork runs that GitHub cannot match
to the PR. Use the required checks on the current revision to judge merge readiness.

## Writing a changelog entry

For a user-visible change, write one sentence under **Release note** in the
[PR template](pull_request_template.md). Name the affected API or workflow and say what a user
can now do or what behavior changed. For a breaking change or deprecation, say who is affected
and how to adapt their code. Omit the release note section for internal changes with no user impact.

When preparing a release on `dev`, the maintainer compares the previous published tag with the
candidate and checks the release notes of the included PRs. Add `## Version X.Y.Z` immediately
below the [changelog legend](../docs/changelog.md#legend-for-changelogs). Group related changes
under the affected module, User Guide, Tutorials or Miscellaneous. Start each bullet with the
symbol from the legend, link its PRs, and link an API or guide page when it helps readers use the change.
Keep earlier versions and their links intact.

## Styleguides

### Python

Follow [PEP 8](https://peps.python.org/pep-0008/) and use Google-style docstrings for public
functions and classes. Keep code within 99 characters and aim for 72 in comments and docstring
prose. CI runs Ruff's stable pycodestyle rules on Python files. Line length (E501) remains
a review guideline while existing long lines are wrapped incrementally.

Run the same check from the repository root. Ruff skips notebook files.

```sh
python -m pip install ruff==0.17.8
ruff check .
```

### Git Commit Messages

Write an imperative, present-tense subject of at most 72 characters. Put issue and PR references in the body.

## Publishing a release

Maintainers follow the [release guide](guides/release.md). Before merging a release PR into
`master`, rebuild and test the wheel from its final head SHA. Build the HTML locally from that
same revision with Sphinx warnings treated as errors, check tutorial links, and give the reviewer
the rendered site and a list of changed pages to inspect. Repeat these checks when the candidate changes.
