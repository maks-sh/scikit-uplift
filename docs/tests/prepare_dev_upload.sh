#!/bin/sh
# RTD post_build. Release versions keep all configured download formats.
set -eu
if [ "$READTHEDOCS_VERSION" = dev ]; then
    python docs/tests/check_dev_docs.py "$READTHEDOCS_OUTPUT/html" "$READTHEDOCS_OUTPUT/htmlzip"
    # RTD skips a missing format directory but rejects an empty one.
    scratch=$(mktemp -d)
    mv "$READTHEDOCS_OUTPUT/htmlzip" "$scratch/htmlzip"
    test ! -e "$READTHEDOCS_OUTPUT/htmlzip"
fi
