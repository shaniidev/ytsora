"""YouTube Data API v3 client for searching and fetching video metadata."""

import re
from datetime import datetime, timezone
from typing import Dict, List, Optional

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


class YouTubeAPIClient:
    """Client for interacting with YouTube Data API v3."""

    def __init__(self, api_key: str):
        """Initialize the YouTube API client.

        Args:
            api_key: YouTube Data API v3 key
        """
        self.api_key = api_key
        self.youtube = build('youtube', 'v3', developerKey=api_key)

    def search_videos(self, query: str, max_results: int = 1) -> tuple[List[str], int]:
        """Search for videos and return video IDs.

        Args:
            query: Search query string
            max_results: Maximum number of results to fetch

        Returns:
            Tuple of (list of video IDs, number of search requests made)
        """
        video_ids = []
        next_page_token = None
        results_fetched = 0
        search_requests = 0

        while results_fetched < max_results:
            remaining = max_results - results_fetched
            page_size = min(50, remaining)  # API max is 50 per request

            try:
                request = self.youtube.search().list(
                    part='id',
                    q=query,
                    type='video',
                    maxResults=page_size,
                    pageToken=next_page_token
                )
                response = request.execute()
                search_requests += 1

                for item in response.get('items', []):
                    if 'videoId' in item.get('id', {}):
                        video_ids.append(item['id']['videoId'])
                        results_fetched += 1
                        if results_fetched >= max_results:
                            break

                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break

            except HttpError as e:
                raise Exception(f"API Error during search: {e}")

        return video_ids, search_requests

    def get_video_metadata(self, video_ids: List[str]) -> List[Dict]:
        """Fetch detailed metadata for video IDs.

        Args:
            video_ids: List of video IDs

        Returns:
            List of video metadata dictionaries
        """
        all_metadata = []
        batch_size = 50  # API limit

        for i in range(0, len(video_ids), batch_size):
            batch = video_ids[i:i + batch_size]

            try:
                request = self.youtube.videos().list(
                    part='snippet,contentDetails,statistics',
                    id=','.join(batch)
                )
                response = request.execute()

                for item in response.get('items', []):
                    metadata = self._parse_video_data(item)
                    all_metadata.append(metadata)

            except HttpError as e:
                raise Exception(f"API Error fetching video metadata: {e}")

        return all_metadata

    def get_channel_subscribers(self, channel_ids: List[str]) -> Dict[str, int]:
        """Fetch subscriber counts for channels.

        Args:
            channel_ids: List of channel IDs

        Returns:
            Dictionary mapping channel_id to subscriber count
        """
        subscribers = {}
        batch_size = 50

        for i in range(0, len(channel_ids), batch_size):
            batch = channel_ids[i:i + batch_size]

            try:
                request = self.youtube.channels().list(
                    part='statistics',
                    id=','.join(batch)
                )
                response = request.execute()

                for item in response.get('items', []):
                    channel_id = item['id']
                    sub_count = int(item['statistics'].get('subscriberCount', 0))
                    subscribers[channel_id] = sub_count

            except HttpError as e:
                raise Exception(f"API Error fetching channel data: {e}")

        return subscribers

    def _parse_video_data(self, item: Dict) -> Dict:
        """Parse video API response into standardized format.

        Args:
            item: Video data from API response

        Returns:
            Parsed video metadata dictionary
        """
        snippet = item.get('snippet', {})
        content_details = item.get('contentDetails', {})
        statistics = item.get('statistics', {})
        video_id = item['id']

        duration_iso = content_details.get('duration', 'PT0S')
        duration_seconds = self._parse_duration(duration_iso)
        video_length = self._format_duration(duration_seconds)

        published_at = snippet.get('publishedAt', '')
        publication_date = self._format_publication_date(published_at)

        return {
            'title': snippet.get('title', ''),
            'url': f"https://www.youtube.com/watch?v={video_id}",
            'meta_description': snippet.get('description', ''),
            'keywords': snippet.get('tags', []),
            'author': snippet.get('channelTitle', ''),
            'channel_id': snippet.get('channelId', ''),
            'publication_date': publication_date,
            'video_length': video_length,
            'duration_seconds': duration_seconds,
            'user_engagement': {
                'views': int(statistics.get('viewCount', 0)),
                'likes': int(statistics.get('likeCount', 0)),
                'comments': int(statistics.get('commentCount', 0)),
                'subscribers': 0  # Will be filled later
            },
            'content_highlights': [snippet.get('title', '')]
        }

    @staticmethod
    def _parse_duration(duration_iso: str) -> int:
        """Parse ISO 8601 duration to seconds.

        Args:
            duration_iso: ISO 8601 duration string (e.g., 'PT13M13S')

        Returns:
            Duration in seconds
        """
        pattern = re.compile(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?')
        match = pattern.match(duration_iso)

        if not match:
            return 0

        hours = int(match.group(1) or 0)
        minutes = int(match.group(2) or 0)
        seconds = int(match.group(3) or 0)

        return hours * 3600 + minutes * 60 + seconds

    @staticmethod
    def _format_duration(seconds: int) -> str:
        """Format seconds to mm:ss or hh:mm:ss.

        Args:
            seconds: Duration in seconds

        Returns:
            Formatted duration string
        """
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60

        if hours > 0:
            return f"{hours}:{minutes:02d}:{secs:02d}"
        return f"{minutes}:{secs:02d}"

    @staticmethod
    def _format_publication_date(published_at: str) -> str:
        """Format publication date to human-readable format.

        Args:
            published_at: ISO 8601 datetime string

        Returns:
            Human-readable date string (e.g., "2 years ago")
        """
        if not published_at:
            return "Unknown"

        try:
            pub_date = datetime.fromisoformat(published_at.replace('Z', '+00:00'))
            now = datetime.now(timezone.utc)

            delta = now - pub_date

            years = delta.days // 365
            months = delta.days // 30
            days = delta.days
            hours = delta.seconds // 3600

            if years > 0:
                return f"{years} year{'s' if years > 1 else ''} ago"
            elif months > 0:
                return f"{months} month{'s' if months > 1 else ''} ago"
            elif days > 0:
                return f"{days} day{'s' if days > 1 else ''} ago"
            elif hours > 0:
                return f"{hours} hour{'s' if hours > 1 else ''} ago"
            else:
                return "Just now"

        except Exception:
            return published_at

