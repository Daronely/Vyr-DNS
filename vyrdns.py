#!/usr/bin/env python3
"""Convenience launcher: python vyrdns.py [command ...]"""

import sys

from vyrdns.cli import main

if __name__ == "__main__":
    sys.exit(main())
