# ytsora

> A modern Python CLI tool for fetching YouTube video metadata using the official YouTube Data API v3.

![Python](https://img.shields.io/badge/python-3.11%2B-blue?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)
![Version](https://img.shields.io/badge/version-1.0.0-blue?style=flat-square)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey?style=flat-square)
![Docker](https://img.shields.io/badge/docker-supported-blue?style=flat-square&logo=docker)

## Features

- Search-based video discovery (no direct URLs needed)
- Comprehensive metadata extraction (title, description, tags, engagement metrics)
- Dual storage (JSON + SQLite database)
- Interactive CLI with progress tracking
- API quota management and tracking
- Docker support

## Installation

### Prerequisites

- Python 3.11+ (3.13 recommended)
- YouTube Data API v3 key ([Get one here](https://console.cloud.google.com/))

### Option 1: pipx (Recommended)

```bash
pipx install git+https://github.com/shaniidev/ytsora.git
```

### Option 2: Docker

```bash
# Build
docker build -t ytsora .

# Run
docker run --rm -v $(pwd)/data:/app/data -v $(pwd)/.env:/app/.env:ro ytsora search "query"
```

Or with docker-compose:

```bash
docker-compose run --rm ytsora search "query"
```

### Option 3: pip (Development)

```bash
git clone https://github.com/shaniidev/ytsora.git
cd ytsora
pip install -r requirements.txt
python ytsora.py search "query"
```

## Configuration

Create a `.env` file in the project root:

```bash
YOUTUBE_API_KEY=your_api_key_here
```

For Docker, you can also pass it as an environment variable:

```bash
docker run --rm -e YOUTUBE_API_KEY=your_key -v $(pwd)/data:/app/data ytsora search "query"
```

## Usage

### Interactive Mode

```bash
ytsora search
# or
python ytsora.py search
```

Prompts for query, number of results, output filename, and database storage.

### Command Line

```bash
# Basic search
ytsora search "How to get good at coding"

# Multiple results
ytsora search "Python tutorials" --max 50

# Custom output file
ytsora search "Machine Learning" --output ml_videos.json

# Skip database
ytsora search "Tutorial" --no-db

# Non-interactive
ytsora search "Query" --no-interactive
```

### Other Commands

```bash
# View quota status
ytsora quota

# List database contents
ytsora list-db

# Show version
ytsora version
```

## Output Format

Results are saved as JSON in `data/` directory:

```json
[
  {
    "title": "Video Title",
    "url": "https://www.youtube.com/watch?v=...",
    "meta_description": "Video description...",
    "keywords": ["tag1", "tag2"],
    "author": "Channel Name",
    "publication_date": "2 years ago",
    "video_length": "13:13",
    "duration_seconds": 793,
    "user_engagement": {
      "views": 1900000,
      "likes": 37427,
      "comments": 1132,
      "subscribers": 1180000
    },
    "content_highlights": ["Video Title"]
  }
]
```

## API Quota

YouTube Data API v3 has a **daily limit of 10,000 units**:

| Operation | Cost |
|-----------|------|
| Search request | 100 units (up to 50 results) |
| Video metadata | 1 unit per video |
| Channel data | 1 unit per channel |

**Examples:**
- 1 video: ~102 units
- 10 videos: ~120 units
- 500 videos: ~2,000 units

Quota usage is tracked locally in `data/quota.json` and resets daily.

## Project Structure

```
ytsora/
├── src/
│   ├── __init__.py
│   ├── main.py          # CLI application
│   ├── api_client.py    # YouTube API client
│   ├── database.py      # SQLite handler
│   ├── config.py        # Configuration
│   ├── quota_tracker.py # Quota management
│   └── banner.py        # CLI branding
├── data/                # Output directory
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── requirements.txt
└── README.md
```

## Requirements

- `google-api-python-client>=2.150.0`
- `typer>=0.12.0`
- `rich>=13.7.0`
- `python-dotenv>=1.0.0`

## License

MIT

## Author

**shaniidev** - [GitHub](https://github.com/shaniidev)
