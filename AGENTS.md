# Working on scikit-uplift

Start from a fresh fetch of `dev` (`upstream/dev` in a fork) on a task branch in a separate
worktree. Leave other checkouts alone. Keep credentials, private data and local paths out of
commits. Pushes, PRs, external comments, merges, tags, releases, workflow dispatches and
settings changes require an explicit request.

Follow scikit-learn's design philosophy and API so uplift modeling feels familiar to its users.
Keep estimator and scoring interfaces simple. Favor `fit(X, y, treatment)` and `predict(X)`.
Reuse preprocessing, pipelines, `clone`, cross-validation and parameter search where supported.
Preserve backward compatibility and avoid unnecessary abstractions.

For a new public model, metric or dataset, include a public import test, API entry, User Guide
explanation and runnable notebook example. Link them together. Teach the reasoning in the
guide and update the Simplified Chinese translation alongside the English source.
For fixes, cover the failing case and correct affected examples.

## Keep the project descriptions consistent

GitHub and PyPI share [README.md](README.md). [setup.py](setup.py) reads it directly
when building the package. Use absolute links and image URLs so they work on both sites.
When you edit the README or the [documentation home page](docs/index.rst), review both
in the same change.

Check that installation commands, model names, feature claims in **Why sklift**, examples
and links still agree. Update any stale information. Each page can use different wording
and examples for its audience.

## Find the right instructions

Read each relevant section, even when starting at the root. Run commands from the repository
root unless the guide says otherwise.

| Task | Instructions |
| --- | --- |
| Change a model, metric or plot | [Test selection](sklift/AGENTS.md#choose-the-relevant-tests) and [silent regressions](sklift/AGENTS.md#check-for-silent-regressions) |
| Change a dataset loader | [Loader checks and EDA](sklift/datasets/AGENTS.md) |
| Install and test the checkout | [Python tests and style](sklift/AGENTS.md#run-the-tests) |
| Write the User Guide | [Chapter structure and teaching order](docs/AGENTS.md#write-the-user-guide) |
| Write API documentation | [Docstrings and reference pages](docs/AGENTS.md#write-the-api-reference) |
| Update Simplified Chinese | [English source, gettext and PO files](docs/AGENTS.md#update-simplified-chinese) |
| Write a notebook | [Structure and writing](notebooks/AGENTS.md#structure-and-writing) |
| Translate a notebook | [Chinese notebooks and saved outputs](notebooks/AGENTS.md#translate-a-notebook) |
| Verify a notebook | [Execution, outputs and rendered tutorial](notebooks/AGENTS.md#verify-a-notebook) |
| Check documentation | [Build HTML](docs/AGENTS.md#check-the-built-site) and [check both languages](docs/AGENTS.md#check-internal-links-in-both-languages) |
| Change packaging or CI | [CI checks](.github/AGENTS.md#which-check-to-use) and [wheel tests](.github/guides/verify-wheel.md) |
| Open a PR into `dev` | [Contributing](.github/CONTRIBUTING.md#how-to-contribute) and [release notes](.github/CONTRIBUTING.md#writing-a-changelog-entry) |
| Review or update a PR | [Dependencies, base branch and review checks](.github/AGENTS.md#review-a-pull-request) |
| Review or publish a release | [Release sequence](.github/AGENTS.md#release-sequence) and [maintainer guide](.github/guides/release.md) |

Choose checks that exercise the change. Report what you ran, the results and any gaps.
