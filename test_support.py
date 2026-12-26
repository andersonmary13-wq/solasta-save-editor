"""Shared command-line fixture parsing for directly runnable test modules."""

import os
from pathlib import Path
import sys


def path_argument(default=None, required=False):
    configured = os.environ.get("SOLASTA_TEST_PATH")
    if configured:
        return Path(configured)

    for index, value in enumerate(sys.argv[1:], 1):
        if value.startswith("-"):
            continue
        path = Path(value)
        if path.suffix.lower() == ".py":
            continue
        if path.is_file() and path.suffix.lower() != ".sav":
            continue
        if path.exists():
            del sys.argv[index]
            return path

    if required:
        raise ValueError(
            "Pass a .sav file/directory or set SOLASTA_TEST_PATH; "
            "unittest options such as -v are not fixture paths."
        )
    return default
