"""
Timeline index calculation and parsing logic for ChronoLore.

TV Formula:
  timeline_index = (season * 10,000,000) + (episode * 100,000) + (minute * 100) + second
  Example: S01E09 00:45:12 -> 10,900,000

Book Formula:
  timeline_index = (volume * 10,000,000) + (chapter * 100,000) + page
  Example: Book 1 Ch 15 p23 -> 10,150,023
"""

from typing import Dict, Any, List


def tv_to_timeline_index(season: int, episode: int, minute: int = 0, second: int = 0) -> int:
    """Calculates integer timeline index for a TV episode timestamp."""
    return (season * 10_000_000) + (episode * 100_000) + (minute * 100) + second


def book_to_timeline_index(volume: int, chapter: int, page: int = 0) -> int:
    """Calculates integer timeline index for a book location."""
    return (volume * 10_000_000) + (chapter * 100_000) + page


def parse_timeline_index(index: int, work_type: str = "tv") -> Dict[str, Any]:
    """Parses integer timeline_index back into human readable components."""
    if work_type == "book":
        volume = index // 10_000_000
        rem1 = index % 10_000_000
        chapter = rem1 // 100_000
        page = rem1 % 100_000
        page_str = f", p.{page}" if (0 < page < 90000) else ""
        return {
            "work_type": "book",
            "volume": volume,
            "chapter": chapter,
            "page": page if page < 90000 else 0,
            "label": f"Book {volume}, Ch {chapter}{page_str}"
        }
    else:
        season = index // 10_000_000
        rem1 = index % 10_000_000
        episode = rem1 // 100_000
        rem2 = rem1 % 100_000
        minute = rem2 // 100
        second = rem2 % 100
        # Only show time if minute and second are valid episode minutes (< 60)
        time_str = f" {minute:02d}:{second:02d}" if (0 < minute < 60 and 0 <= second < 60) else ""
        return {
            "work_type": "tv",
            "season": season,
            "episode": episode,
            "minute": minute if minute < 60 else 0,
            "second": second if second < 60 else 0,
            "label": f"S{season:02d}E{episode:02d}{time_str}"
        }
