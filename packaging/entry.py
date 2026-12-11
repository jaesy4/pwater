"""Entry point for the stand-alone executable (PyInstaller)."""
import sys

from pwater.cli import main

if __name__ == "__main__":
    sys.exit(main())
