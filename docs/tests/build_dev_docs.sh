#!/usr/bin/env bash
# Build the same two editions as RTD with independent outputs and shared doctrees per format pair.
set -euo pipefail
out=${1:?Supply a temporary build directory}
export READTHEDOCS_GIT_COMMIT_HASH="$(git rev-parse HEAD)"
export READTHEDOCS=True READTHEDOCS_VERSION=dev READTHEDOCS_GIT_IDENTIFIER=dev READTHEDOCS_VERSION_TYPE=branch
for lang in en zh-cn; do
  export READTHEDOCS_LANGUAGE="$lang" READTHEDOCS_PROJECT=scikit-uplift
  if [ "$lang" = zh-cn ]; then export READTHEDOCS_PROJECT=scikit-uplift-zh-cn; fi
  export READTHEDOCS_CANONICAL_URL="https://www.uplift-modeling.com/$lang/dev/"
  html="$out/dev/$lang/dev"
  archive="$out/zip/$lang"
  cache="$out/dev-doctrees/$lang"
  python -m sphinx -W -b html -d "$cache" docs "$html"
  python -m sphinx -W -b singlehtml -d "$cache" docs "$archive"
  python docs/tests/check_dev_docs.py "$html" "$archive" refs/remotes/origin/docs-release
done
python docs/tests/check_internal_links.py --dev "$out/dev/en/dev" "$out/dev/zh-cn/dev"
