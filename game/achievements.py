"""Achievement tracking for advanced player progression."""

from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Dict, List, Optional
import json
import os


@dataclass
class Achievement:
    id: str
    title: str
    description: str
    unlocked: bool = False
    unlocked_at: Optional[str] = None


class AchievementTracker:
    """Tracks and persists achievement unlocks across sessions."""

    def __init__(self, filepath: str = "./tickets/achievements.json"):
        self.filepath = filepath
        self.achievements: Dict[str, Achievement] = {
            "first_win": Achievement(
                id="first_win",
                title="First Win",
                description="Win at least one hand in a session.",
            ),
            "hot_streak": Achievement(
                id="hot_streak",
                title="Hot Streak",
                description="Reach a 3-hand winning streak.",
            ),
            "profitable_session": Achievement(
                id="profitable_session",
                title="In The Black",
                description="Finish a session with net profit.",
            ),
            "high_roller": Achievement(
                id="high_roller",
                title="High Roller",
                description="Wager at least 500 credits in one session.",
            ),
            "royal_flush": Achievement(
                id="royal_flush",
                title="Royalty",
                description="Hit a Royal Flush.",
            ),
            "marathon": Achievement(
                id="marathon",
                title="Marathon",
                description="Play at least 100 hands in one session.",
            ),
        }
        self.load_from_file()

    def _unlock(self, achievement_id: str) -> Optional[Achievement]:
        achievement = self.achievements.get(achievement_id)
        if not achievement or achievement.unlocked:
            return None

        achievement.unlocked = True
        achievement.unlocked_at = datetime.now().isoformat()
        return achievement

    def evaluate_session(self, session_summary: Dict) -> List[Achievement]:
        """Evaluate a completed session and return newly unlocked achievements."""
        unlocked_now: List[Achievement] = []

        if session_summary.get("hands_won", 0) > 0:
            unlocked = self._unlock("first_win")
            if unlocked:
                unlocked_now.append(unlocked)

        if session_summary.get("longest_streak", 0) >= 3:
            unlocked = self._unlock("hot_streak")
            if unlocked:
                unlocked_now.append(unlocked)

        if session_summary.get("net_result", 0) > 0:
            unlocked = self._unlock("profitable_session")
            if unlocked:
                unlocked_now.append(unlocked)

        if session_summary.get("total_wagered", 0) >= 500:
            unlocked = self._unlock("high_roller")
            if unlocked:
                unlocked_now.append(unlocked)

        best_hand = str(session_summary.get("best_hand", ""))
        if "Royal Flush" in best_hand:
            unlocked = self._unlock("royal_flush")
            if unlocked:
                unlocked_now.append(unlocked)

        if session_summary.get("hands_played", 0) >= 100:
            unlocked = self._unlock("marathon")
            if unlocked:
                unlocked_now.append(unlocked)

        if unlocked_now:
            self.save_to_file()

        return unlocked_now

    def get_unlocked(self) -> List[Achievement]:
        return [a for a in self.achievements.values() if a.unlocked]

    def get_progress(self) -> Dict[str, int]:
        unlocked = len(self.get_unlocked())
        total = len(self.achievements)
        return {"unlocked": unlocked, "total": total}

    def save_to_file(self) -> bool:
        try:
            os.makedirs(os.path.dirname(self.filepath), exist_ok=True)
            payload = {k: asdict(v) for k, v in self.achievements.items()}
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
            return True
        except Exception as exc:
            print(f"Error saving achievements: {exc}")
            return False

    def load_from_file(self) -> bool:
        try:
            if not os.path.exists(self.filepath):
                return True
            with open(self.filepath, "r", encoding="utf-8") as f:
                payload = json.load(f)
            for achievement_id, item in payload.items():
                if achievement_id in self.achievements:
                    self.achievements[achievement_id].unlocked = bool(item.get("unlocked", False))
                    self.achievements[achievement_id].unlocked_at = item.get("unlocked_at")
            return True
        except Exception as exc:
            print(f"Error loading achievements: {exc}")
            return False
