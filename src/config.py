"""Configuration management for API keys and settings."""

import os
from pathlib import Path

from dotenv import load_dotenv


def get_api_key() -> str:
    """Load YouTube Data API v3 key from environment variable or .env file.

    Returns:
        API key string

    Raises:
        FileNotFoundError: If .env file doesn't exist and env var not set
        ValueError: If API key is empty or not set
    """
    api_key = os.getenv("YOUTUBE_API_KEY")
    if api_key and api_key.strip():
        return api_key.strip()
    
    env_path = Path(".env")
    if env_path.exists():
        load_dotenv(env_path)
        api_key = os.getenv("YOUTUBE_API_KEY")
        if api_key and api_key.strip():
            return api_key.strip()
    
    raise FileNotFoundError(
        "API key not found!\n\n"
        "Please set your YouTube Data API v3 key in one of these ways:\n"
        "1. Set environment variable: export YOUTUBE_API_KEY=your_key_here\n"
        "2. Create a .env file with: YOUTUBE_API_KEY=your_api_key_here\n\n"
        "Get your API key from: https://console.cloud.google.com/"
    )

