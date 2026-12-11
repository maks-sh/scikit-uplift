# Working on scikit-uplift

Start ordinary work from a freshly fetched `origin/dev`. Use a local task branch in a separate
worktree and leave the owner's checkout and other worktrees alone. Keep changes within the request.
Pushes, pull requests, merges, tags, releases, workflow dispatches, settings changes and external
comments require an explicit request. Keep private data, credentials and machine paths out of commits.

## Where to start

Read the guides for every area the task touches, including when starting from the repository root.
Commands in these guides assume the repository root unless they specify another directory.

| Task | Read |
| --- | --- |
| Add or change a model, metric or plot | [Library](sklift/AGENTS.md) and [documentation](docs/AGENTS.md) |
| Add or change a dataset loader | [Library](sklift/AGENTS.md), [dataset loaders](sklift/datasets/AGENTS.md) and [documentation](docs/AGENTS.md) |
| Edit the User Guide, API reference or Sphinx build | [Documentation](docs/AGENTS.md) |
| Add or change a tutorial | [Notebooks](notebooks/AGENTS.md) and [documentation](docs/AGENTS.md) |
| Change packaging or CI, or prepare a release | [CI and releases](.github/AGENTS.md) and [contributing guide](.github/CONTRIBUTING.md) |

## What belongs in the change

For a new public method, metric or loader, ship a test through its public import, an API entry and
an update to the relevant User Guide chapter in the same change. The guide should explain when to
use the feature, its assumptions and how to interpret a small example. Apply the same rule when
existing results change meaning. Add a notebook when a worked example needs several steps.

For a bug fix, cover the failing case and correct any affected examples or promises in the docs.
Choose checks that exercise the changed behavior. Report the commands you ran and any gaps.

Ordinary PRs target `dev`. Release preparation includes the changelog and a PR into `master`.
Publication begins with an explicitly authorized version tag after CI passes on the final commit.
