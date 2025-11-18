# Quick Usage Guide

## Installation

### Option 1: pipx (Recommended - Global Installation)

```bash
pipx install .
```

After installation, use directly:
```bash
ytsora search "query"
ytsora quota
ytsora list-db
```

### Option 2: pip (Development)

```bash
pip install -r requirements.txt
python ytsora.py search "query"
```

## Setup API Key

1. Get your YouTube Data API v3 key from [Google Cloud Console](https://console.cloud.google.com/)
2. Create a `.env` file in the project root:
   ```bash
   YOUTUBE_API_KEY=your_api_key_here
   ```
   
   **Note:** If using pipx, create `.env` in the directory where you run the command, or set it as an environment variable.

## Basic Commands

### Interactive Mode (Easiest!)

Just run the search command and you'll be prompted for everything:

```bash
# With pipx installation
ytsora search

# Or with pip installation
python ytsora.py search
```

You'll be asked for:
- Search query
- Number of results
- Output filename
- Database storage option

### Command-Line Mode

Provide all arguments directly:

```bash
# Basic search (pipx)
ytsora search "your search query"

# Or with pip
python ytsora.py search "your search query"

# Get multiple results
ytsora search "Python tutorial" --max 100

# Custom output file
ytsora search "Machine Learning" --output results.json

# Skip database
ytsora search "Tutorial" --no-db
```

### View database

```bash
ytsora list-db
# or: python ytsora.py list-db
```

## Output

- **JSON files**: Saved in `data/` directory
- **Database**: SQLite database at `data/videos.db`

## API Quota Tracking

The tool automatically tracks your daily quota (10,000 units/day):

- **Before operation**: Shows current quota and estimated usage
- **After operation**: Displays updated quota and remaining units
- **Quota costs**:
  - Search: 100 units per request (up to 50 results)
  - Video metadata: 1 unit per video
  - Channel data: 1 unit per channel

**Examples:**
- 1 video: ~102 units → Remaining: 9,898
- 10 videos: ~120 units → Remaining: 9,880
- 500 videos: ~2,000 units → Remaining: 8,000

Quota data is stored in `data/quota.json` and resets daily.

