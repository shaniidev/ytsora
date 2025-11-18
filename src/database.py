"""SQLite database module for storing YouTube video metadata."""

import sqlite3
from pathlib import Path
from typing import Dict, List


class VideoDatabase:
    """SQLite database handler for YouTube video metadata."""

    def __init__(self, db_path: str = "data/videos.db"):
        """Initialize the database connection.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._create_table()

    def _create_table(self):
        """Create the videos table if it doesn't exist."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id TEXT UNIQUE,
                title TEXT,
                url TEXT,
                meta_description TEXT,
                keywords TEXT,
                author TEXT,
                channel_id TEXT,
                publication_date TEXT,
                video_length TEXT,
                duration_seconds INTEGER,
                views INTEGER,
                likes INTEGER,
                comments INTEGER,
                subscribers INTEGER,
                content_highlights TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        conn.commit()
        conn.close()

    def insert_videos(self, videos: List[Dict]):
        """Insert or update video metadata.

        Args:
            videos: List of video metadata dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        for video in videos:
            video_id = video['url'].split('v=')[-1].split('&')[0]
            keywords_str = ','.join(video.get('keywords', []))
            highlights_str = ','.join(video.get('content_highlights', []))

            cursor.execute('''
                INSERT OR REPLACE INTO videos (
                    video_id, title, url, meta_description, keywords,
                    author, channel_id, publication_date, video_length,
                    duration_seconds, views, likes, comments, subscribers,
                    content_highlights
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                video_id,
                video.get('title', ''),
                video.get('url', ''),
                video.get('meta_description', ''),
                keywords_str,
                video.get('author', ''),
                video.get('channel_id', ''),
                video.get('publication_date', ''),
                video.get('video_length', ''),
                video.get('duration_seconds', 0),
                video.get('user_engagement', {}).get('views', 0),
                video.get('user_engagement', {}).get('likes', 0),
                video.get('user_engagement', {}).get('comments', 0),
                video.get('user_engagement', {}).get('subscribers', 0),
                highlights_str
            ))

        conn.commit()
        conn.close()

    def get_all_videos(self) -> List[Dict]:
        """Retrieve all videos from the database.

        Returns:
            List of video dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM videos ORDER BY created_at DESC')
        rows = cursor.fetchall()

        videos = []
        for row in rows:
            video = dict(row)
            video['keywords'] = video['keywords'].split(',') if video['keywords'] else []
            video['content_highlights'] = video['content_highlights'].split(',') if video['content_highlights'] else []
            videos.append(video)

        conn.close()
        return videos

