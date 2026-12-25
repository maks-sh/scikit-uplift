# Working on scikit-uplift

Start ordinary work from a fresh fetch of the project's `dev` branch (`upstream/dev` in a fork).
Use a local task branch in a separate worktree. Leave the owner's checkout and other worktrees
alone and keep changes within the request.
Pushes, pull requests, merges, tags, releases, workflow dispatches, settings changes and external
comments require an explicit request. Keep private data, credentials and machine paths out of commits.

## Keep the API familiar

Keep the API simple and compatible with scikit-learn. Reuse existing estimator and scoring
interfaces. Check cloning, pipelines and parameter search with treatment passed to each fit.
Preserve public imports, signatures, defaults, fitted attributes and deprecation warnings.

Check each estimator's prediction shape. For example, `SLearner` and `TLearner` predict uplift
in `treatment_labels_` order, with shape `(n_samples, 1)` for one active treatment.
Legacy `SoloModel` and `TwoModels` return `(n_samples,)`.

## Where to start

Read the guides for every area the task touches, including when starting from the repository root.
Commands in these guides assume the repository root unless they specify another directory.

| Task | Read |
| --- | --- |
| Open a contributor PR into `dev` or write its release note | [Contributing](.github/CONTRIBUTING.md#how-to-contribute) and [changelog rules](.github/CONTRIBUTING.md#writing-a-changelog-entry) |
| Add or change a model, metric or plot | [Library](sklift/AGENTS.md) and [documentation](docs/AGENTS.md) |
| Add or change a dataset loader | [Library](sklift/AGENTS.md), [dataset loaders](sklift/datasets/AGENTS.md) and [documentation](docs/AGENTS.md) |
| Edit the User Guide, API reference or Sphinx build | [HTML and tutorial checks](docs/AGENTS.md#check-the-built-site) and [English and Simplified Chinese link checks](docs/AGENTS.md#check-internal-links-in-both-languages) |
| Add or change a tutorial | [Notebooks](notebooks/AGENTS.md) and [documentation](docs/AGENTS.md) |
| Change packaging, installed resources or CI | [CI checks](.github/AGENTS.md#which-check-to-use) and [wheel tests outside the checkout](.github/guides/verify-wheel.md) |
| Review a release PR into `master` | [Maintainer release guide](.github/guides/release.md#review-the-release-candidate) and [wheel checks](.github/guides/verify-wheel.md) |
| Publish or bring `master` back into `dev` | [Tag the verified commit](.github/guides/release.md#tag-the-verified-master-commit), [publish the GitHub Release](.github/guides/release.md#publish-the-github-release) and [sync after publication](.github/guides/release.md#sync-master-back-into-dev) |

## What belongs in the change

Ship each new public model, metric or dataset with a test through its public import, an API
entry, User Guide coverage and a runnable [notebook example](notebooks/AGENTS.md) in the same
change. Extend an existing tutorial when the example fits, or add one for a distinct use case.
For a dataset, the example is an exploratory data analysis (EDA) using the public loader.

Write the [User Guide](docs/user_guide/index.rst) as a textbook. Start with a practical question,
explain the assumptions and interpret a worked example. Link to the API and rendered tutorial.
Keep the guide and notebook examples current when usage or interpretation changes.

Prevent [data leakage](docs/user_guide/metrics/validation.rst). Use pre-treatment features and
keep rows aligned with assignments and outcomes. Fit preprocessing and models on training rows
within each fold. Tune on validation data and reserve the test set for final evaluation.
Run changed notebooks in a fresh kernel and verify the numbers, plots and conclusions against
the outputs. Sphinx renders saved outputs without executing cells.

For a bug fix, cover the failing case and correct any affected examples or promises in the docs.

## Check the change

Choose checks that exercise the change. For Python tests, use a fresh environment and run
`python -m pip install . -r test_requirements.txt` from the repository root. Start with the
affected tests under `sklift/tests/`. The full suite (`python -m pytest`) can download datasets.
Follow the [Python style guide](.github/CONTRIBUTING.md#python). [CI](.github/workflows/ci-test.yml)
has no separate Python lint step.

Report the commands you ran, their results and any gaps.
