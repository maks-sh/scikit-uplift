# Working on scikit-uplift

Start ordinary work from a freshly fetched `origin/dev`. Use a local task branch in a separate
worktree and leave the owner's checkout and other worktrees alone. Keep changes within the request.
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
| Add or change a model, metric or plot | [Library](sklift/AGENTS.md) and [documentation](docs/AGENTS.md) |
| Add or change a dataset loader | [Library](sklift/AGENTS.md), [dataset loaders](sklift/datasets/AGENTS.md) and [documentation](docs/AGENTS.md) |
| Edit the User Guide, API reference or Sphinx build | [Documentation](docs/AGENTS.md) |
| Add or change a tutorial | [Notebooks](notebooks/AGENTS.md) and [documentation](docs/AGENTS.md) |
| Change packaging or CI | [CI and distribution checks](.github/AGENTS.md#which-check-to-use) |
| Prepare a release or sync `dev` after publication | [Release sequence](.github/AGENTS.md#release-sequence) and [Publishing a release](.github/CONTRIBUTING.md#publishing-a-release) |

## What belongs in the change

Ship each new public model, metric or dataset with a test through its public import, an API
entry, User Guide coverage and a runnable [notebook example](notebooks/AGENTS.md) in the same
change. Extend an existing tutorial when the example fits, or add one for a distinct use case.
For a dataset, the example is an exploratory data analysis (EDA) using the public loader.

Link the guide to the API and the rendered tutorial. When an existing feature changes how users
fit a model, call a metric or interpret a result, update the affected guide and notebook examples.

For a bug fix, cover the failing case and correct any affected examples or promises in the docs.
Choose checks that exercise the changed behavior. Report the commands you ran and any gaps.

Ordinary PRs target `dev`. Release preparation includes the changelog and a PR into `master`.
Publication begins with an explicitly authorized version tag after CI passes on the final commit.
