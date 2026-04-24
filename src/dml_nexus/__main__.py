"""Entry point for python -m dml_nexus."""

from __future__ import annotations

import sys

from dml_nexus.cli.app import main

if __name__ == "__main__":
    sys.exit(main())
