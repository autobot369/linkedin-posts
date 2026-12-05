"""Persistent state for pending LinkedIn proposals and post drafts.

Stored as state.json in the repo root so bot restarts don't lose pending work.

State keys:
  proposals     — list of topic dicts from propose_topics(), waiting for user to pick
  posts_pending — {topic, posts, visual} from run_linkedin_agent(), waiting for user to approve
"""
import json
import os

_STATE_FILE = os.path.join(os.path.dirname(__file__), "..", "state.json")


class LinkedInState:
    def __init__(self, path: str = None):
        self._path = os.path.abspath(path or _STATE_FILE)
        self._data: dict = self._load()

    def _load(self) -> dict:
        try:
            with open(self._path) as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _save(self) -> None:
        with open(self._path, "w") as f:
            json.dump(self._data, f, indent=2)

    # ── Proposals (topic selection) ────────────────────────────────────────────

    def set_proposals(self, topics: list[dict]) -> None:
        self._data["proposals"] = topics
        self._save()

    def has_pending_proposal(self) -> bool:
        return bool(self._data.get("proposals"))

    def get_topic(self, n: int) -> dict:
        """Return topic by 1-based index."""
        proposals = self._data.get("proposals", [])
        if 1 <= n <= len(proposals):
            return proposals[n - 1]
        raise IndexError(f"No proposal at index {n} (have {len(proposals)})")

    def clear(self) -> None:
        """Clear topic proposals only."""
        self._data.pop("proposals", None)
        self._save()

    # ── Posts pending approval (Pass 1 done, awaiting user pick) ──────────────

    def set_posts_pending(self, topic: dict, posts: list[dict], hashtags: list = None) -> None:
        """Store Pass 1 output: 3 post variations + hashtags."""
        self._data["posts_pending"] = {
            "topic": topic,
            "posts": posts,
            "hashtags": hashtags or [],
        }
        self._save()

    def has_posts_pending(self) -> bool:
        return bool(self._data.get("posts_pending"))

    def get_posts_pending(self) -> dict:
        """Return {topic, posts, hashtags}."""
        return self._data.get("posts_pending", {})

    def clear_posts_pending(self) -> None:
        self._data.pop("posts_pending", None)
        self._save()

    # ── Media type selection (post picked, awaiting format choice) ─────────────

    def set_media_pending(
        self,
        topic: dict,
        post: dict,
        angle: str,
        hashtags: list = None,
    ) -> None:
        """Store chosen post while user selects which visual format to produce."""
        self._data["media_pending"] = {
            "topic": topic,
            "post": post,
            "angle": angle,
            "hashtags": hashtags or [],
        }
        self._save()

    def has_media_pending(self) -> bool:
        return bool(self._data.get("media_pending"))

    def get_media_pending(self) -> dict:
        return self._data.get("media_pending", {})

    def clear_media_pending(self) -> None:
        self._data.pop("media_pending", None)
        self._save()

    # ── Direct post-text flow (S1: waiting for post text) ─────────────────────

    def set_waiting_direct_post(self) -> None:
        self._data["waiting_direct_post"] = True
        self._save()

    def has_waiting_direct_post(self) -> bool:
        return bool(self._data.get("waiting_direct_post"))

    def clear_waiting_direct_post(self) -> None:
        self._data.pop("waiting_direct_post", None)
        self._save()

    # ── Direct post-text flow (S2: post text saved, waiting for format) ────────

    def set_waiting_direct_media(self, post_text: str) -> None:
        self._data["waiting_direct_media"] = {"post_text": post_text}
        self._save()

    def has_waiting_direct_media(self) -> bool:
        return bool(self._data.get("waiting_direct_media"))

    def get_waiting_direct_media(self) -> dict:
        return self._data.get("waiting_direct_media", {})

    def clear_waiting_direct_media(self) -> None:
        self._data.pop("waiting_direct_media", None)
        self._save()

    # ── Direct post-text flow (S3: format chosen, waiting for theme) ───────────

    def set_waiting_direct_theme(self, post_text: str, media_type: str) -> None:
        self._data["waiting_direct_theme"] = {
            "post_text": post_text,
            "media_type": media_type,
        }
        self._save()

    def has_waiting_direct_theme(self) -> bool:
        return bool(self._data.get("waiting_direct_theme"))

    def get_waiting_direct_theme(self) -> dict:
        return self._data.get("waiting_direct_theme", {})

    def clear_waiting_direct_theme(self) -> None:
        self._data.pop("waiting_direct_theme", None)
        self._save()

    # ── Last generated (for retry flow) ───────────────────────────────────────

    def set_last_generated(self, data: dict) -> None:
        self._data["last_generated"] = data
        self._save()

    def has_last_generated(self) -> bool:
        return bool(self._data.get("last_generated"))

    def get_last_generated(self) -> dict:
        return self._data.get("last_generated", {})

    def clear_last_generated(self) -> None:
        self._data.pop("last_generated", None)
        self._save()
