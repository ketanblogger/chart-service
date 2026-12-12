#!/usr/bin/env python3
"""The paths the published candidate must not contain.

WHY THE LIST IS NOT IN THIS FILE, OR ANYWHERE IN THE REPOSITORY. Two of those filenames contain the
proprietor's given name. A file enumerating them is published with everything else, so writing them
down here would publish the name that the exclusion list exists to keep out - the same reasoning
that already keeps the private-names list outside the tree, and the reason
test_no_published_file_points_at_an_excluded_document refuses a published file that even names one
of those documents.

So the list lives beside the token, outside every tree the publish script pushes:

    printf '%s\\n' 'docs/SOME_PRIVATE_DOC.md' 'another/one.md' \\
        > ~/.rashikundli-publish-excludes && chmod 600 ~/.rashikundli-publish-excludes

A MISSING LIST IS A REFUSAL, not a pass: `paths()` raises Missing, and a caller that treats that as
"nothing to exclude" would publish everything. The test that uses it skips, which is right, because
there is nothing it can check; the publish script stops, which is also right.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

DEFAULT_LIST = Path(os.environ.get("PUBLISH_EXCLUDES_FILE",
                                   Path.home() / ".rashikundli-publish-excludes"))


class Missing(FileNotFoundError):
    """The list is not on this machine."""


def paths(list_file: Path | None = None) -> list[str]:
    """Every path the candidate must not contain, in the order the list gives them.

    Blank lines and `#` comments are ignored so the file can explain itself.
    """
    source = Path(list_file or DEFAULT_LIST)
    if not source.exists():
        raise Missing(
            f"no exclusion list at {source}. Create it (see this module's docstring) or set "
            f"PUBLISH_EXCLUDES_FILE. An empty list is not the same as no list.")

    found: list[str] = []
    for line in source.read_text(encoding="utf-8").splitlines():
        entry = line.split("#", 1)[0].strip()
        if entry and entry not in found:
            found.append(entry)
    if not found:
        raise ValueError(f"{source} exists but lists nothing - that is not the same as no list")
    return found


if __name__ == "__main__":
    # The count is safe to paste into a report. The names are not, which is why they need asking
    # for, and why --names is not the default.
    try:
        entries = paths()
    except Missing as exc:
        print(exc, file=sys.stderr)
        raise SystemExit(2) from exc
    print(f"{len(entries)} excluded paths")
    if "--names" in sys.argv[1:]:
        for entry in entries:
            print(f"  {entry}")
