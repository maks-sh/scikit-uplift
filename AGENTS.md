# Working on scikit-uplift

Start ordinary work from a fresh fetch of the project's `dev` branch (`upstream/dev` in a fork).
Use a local task branch in a separate worktree. Leave the owner's checkout and other worktrees
alone and keep changes within the request.
Pushes, pull requests, merges, tags, releases, workflow dispatches, settings changes and external
comments require an explicit request. Keep private data, credentials and machine paths out of commits.

## Design goal

Make uplift modeling easy for people who already use scikit-learn. Prefer familiar estimator
and scoring interfaces so users can reuse their preprocessing pipelines, cross-validation and
parameter searches. Show how treatment assignment fits into those workflows.

## Where to start

Read the guides for every area the task touches, including when starting from the repository root.
Commands in these guides assume the repository root unless they specify another directory.

| Task | Read |
| --- | --- |
| Open a contributor PR into `dev` or write its release note | [Contributing](.github/CONTRIBUTING.md#how-to-contribute) and [changelog rules](.github/CONTRIBUTING.md#writing-a-changelog-entry) |
| Add or change a model, metric or plot | [Library](sklift/AGENTS.md) and [documentation](docs/AGENTS.md) |
| Add or change a dataset loader | [Library](sklift/AGENTS.md), [dataset loaders](sklift/datasets/AGENTS.md) and [documentation](docs/AGENTS.md) |
| Edit the User Guide, API reference or Sphinx build | [Documentation](docs/AGENTS.md) |
| Add or change a tutorial | [Notebooks](notebooks/AGENTS.md) and [documentation](docs/AGENTS.md) |
| Change packaging or CI | [CI and distribution checks](.github/AGENTS.md#which-check-to-use) |
| Review a release PR into `master` | [Maintainer release guide](.github/guides/release.md#review-the-release-candidate) and [wheel checks](.github/guides/verify-wheel.md) |
| Publish or bring `master` back into `dev` | [Tag the verified commit](.github/guides/release.md#tag-the-verified-master-commit), [publish the GitHub Release](.github/guides/release.md#publish-the-github-release) and [sync after publication](.github/guides/release.md#sync-master-back-into-dev) |

## What belongs in the change

Ship each new public model, metric or dataset with a test through its public import, an API
entry, User Guide coverage and a runnable [notebook example](notebooks/AGENTS.md) in the same
change. Extend an existing tutorial when the example fits, or add one for a distinct use case.
For a dataset, the example is an exploratory data analysis (EDA) using the public loader.

Link the guide to the API and the rendered tutorial. When an existing feature changes how users
fit a model, call a metric or interpret a result, update the affected guide and notebook examples.

For a bug fix, cover the failing case and correct any affected examples or promises in the docs.
Choose checks that exercise the changed behavior. Report the commands you ran and any gaps.
