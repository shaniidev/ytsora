"""API quota tracking and management for YouTube Data API v3."""

import json
from datetime import datetime, date
from pathlib import Path
from typing import Dict, Optional


class QuotaTracker:
    """Tracks YouTube Data API v3 quota usage."""

    DAILY_QUOTA_LIMIT = 10000
    QUOTA_FILE = Path("data/quota.json")

    # Quota costs per operation
    SEARCH_COST = 100  # per search request
    VIDEO_COST = 1     # per video
    CHANNEL_COST = 1   # per channel

    def __init__(self):
        """Initialize the quota tracker."""
        self.quota_file = self.QUOTA_FILE
        self.quota_file.parent.mkdir(parents=True, exist_ok=True)
        self._data = self._load_quota()

    def _load_quota(self) -> Dict:
        """Load quota data from file.

        Returns:
            Dictionary with quota data
        """
        if not self.quota_file.exists():
            return {
                "last_reset": str(date.today()),
                "used_today": 0,
                "history": []
            }

        try:
            with open(self.quota_file, 'r') as f:
                data = json.load(f)
            
            # Reset if it's a new day (check if last_reset date is different from today)
            last_reset_str = data.get("last_reset", str(date.today()))
            try:
                last_reset = datetime.fromisoformat(last_reset_str).date()
            except (ValueError, AttributeError):
                # If date parsing fails, try just the date string
                try:
                    last_reset = date.fromisoformat(last_reset_str)
                except (ValueError, AttributeError):
                    # If still fails, reset to today
                    last_reset = date.today()
            
            today = date.today()
            # Only reset if last_reset is NOT today (different day)
            if last_reset != today:
                data["used_today"] = 0
                data["last_reset"] = str(today)
                data["history"] = []
                self._save_quota(data)
            
            return data
        except Exception:
            return {
                "last_reset": str(date.today()),
                "used_today": 0,
                "history": []
            }

    def _save_quota(self, data: Dict):
        """Save quota data to file.

        Args:
            data: Quota data dictionary
        """
        with open(self.quota_file, 'w') as f:
            json.dump(data, f, indent=2)

    def calculate_search_quota(self, max_results: int) -> int:
        """Calculate quota cost for search operation.

        Args:
            max_results: Number of results to fetch

        Returns:
            Quota units needed
        """
        search_requests = (max_results + 49) // 50
        return search_requests * self.SEARCH_COST

    def calculate_video_quota(self, video_count: int) -> int:
        """Calculate quota cost for video metadata.

        Args:
            video_count: Number of videos

        Returns:
            Quota units needed
        """
        return video_count * self.VIDEO_COST

    def calculate_channel_quota(self, channel_count: int) -> int:
        """Calculate quota cost for channel data.

        Args:
            channel_count: Number of channels

        Returns:
            Quota units needed
        """
        return channel_count * self.CHANNEL_COST

    def calculate_total_quota(self, max_results: int) -> int:
        """Calculate total quota needed for a complete operation.

        Args:
            max_results: Number of videos to fetch

        Returns:
            Total quota units needed
        """
        search_cost = self.calculate_search_quota(max_results)
        video_cost = self.calculate_video_quota(max_results)
        channel_cost = self.calculate_channel_quota(max_results)
        return search_cost + video_cost + channel_cost

    def get_remaining_quota(self) -> int:
        """Get remaining quota for today.

        Returns:
            Remaining quota units
        """
        self._data = self._load_quota()
        used = self._data.get("used_today", 0)
        return max(0, self.DAILY_QUOTA_LIMIT - used)

    def get_used_quota(self) -> int:
        """Get used quota for today.

        Returns:
            Used quota units
        """
        self._data = self._load_quota()
        return self._data.get("used_today", 0)

    def record_usage(self, search_count: int, video_count: int, channel_count: int, description: str = ""):
        """Record quota usage.

        Args:
            search_count: Number of search requests
            video_count: Number of videos fetched
            channel_count: Number of channels fetched
            description: Optional description of the operation
        """
        self._data = self._load_quota()
        
        search_cost = search_count * self.SEARCH_COST
        video_cost = video_count * self.VIDEO_COST
        channel_cost = channel_count * self.CHANNEL_COST
        total_cost = search_cost + video_cost + channel_cost

        self._data["used_today"] = self._data.get("used_today", 0) + total_cost
        self._data["last_reset"] = str(date.today())

        if "history" not in self._data:
            self._data["history"] = []

        self._data["history"].append({
            "timestamp": datetime.now().isoformat(),
            "search_requests": search_count,
            "videos": video_count,
            "channels": channel_count,
            "quota_used": total_cost,
            "description": description
        })

        if len(self._data["history"]) > 100:
            self._data["history"] = self._data["history"][-100:]

        self._save_quota(self._data)

    def can_perform_operation(self, max_results: int) -> tuple:
        """Check if operation can be performed with current quota.

        Args:
            max_results: Number of videos to fetch

        Returns:
            Tuple of (can_perform, needed_quota, remaining_quota)
        """
        needed = self.calculate_total_quota(max_results)
        remaining = self.get_remaining_quota()
        can_perform = needed <= remaining
        return can_perform, needed, remaining

