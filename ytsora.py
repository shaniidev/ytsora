#!/usr/bin/env python3
"""Entry point script for YouTube Data Scraper CLI."""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from src.main import app

if __name__ == "__main__":
    app()

