"""Obsidian Local REST API client (https://localhost:27124).

All vault access goes through this module — no direct file I/O anywhere.
"""
import os
import re
import warnings
from urllib.parse import quote

import requests

# Suppress InsecureRequestWarning for the self-signed cert
warnings.filterwarnings("ignore", message="Unverified HTTPS request")


class ObsidianClient:
    def __init__(self, url: str = None, api_key: str = None):
        self.url = (url or os.getenv("OBSIDIAN_URL", "https://localhost:27124")).rstrip("/")
        self.api_key = api_key or os.getenv("OBSIDIAN_API_KEY", "")
        self._session = requests.Session()
        self._session.headers["Authorization"] = f"Bearer {self.api_key}"
        self._session.verify = False

    def search(self, query: str, context_length: int = 300) -> list[dict]:
        """Full-text search across the entire vault.

        Returns list of {filename, score, matches: [{context, match}]}.
        """
        resp = self._session.post(
            f"{self.url}/search/simple/",
            params={"query": query, "contextLength": context_length},
        )
        resp.raise_for_status()
        return resp.json()

    def read(self, path: str) -> str:
        """Read a vault note by vault-relative path (e.g. '30_Daily/Context Log - 2026-06-15.md').

        Returns note content as a string, or '' if not found.
        """
        encoded = quote(path, safe="/")
        resp = self._session.get(
            f"{self.url}/vault/{encoded}",
            headers={"Accept": "text/markdown"},
        )
        if resp.status_code == 404:
            return ""
        resp.raise_for_status()
        return resp.text

    def write(self, path: str, content: str) -> None:
        """Create or overwrite a vault note. Creates parent folders automatically."""
        encoded = quote(path, safe="/")
        resp = self._session.put(
            f"{self.url}/vault/{encoded}",
            data=content.encode("utf-8"),
            headers={"Content-Type": "text/markdown"},
        )
        resp.raise_for_status()

    def traverse_graph(self, seed_contents: list[str], depth: int = 2) -> list[str]:
        """Follow [[wikilinks]] in seed note contents for up to `depth` hops.

        Resolves wikilink titles via search, fetches full note content.
        Returns all unique note contents gathered (including seeds).
        """
        all_contents = list(seed_contents)
        seen_links: set[str] = set()
        current_layer = list(seed_contents)

        for _ in range(depth):
            next_layer = []
            links_this_hop: list[str] = []
            for content in current_layer:
                for link in re.findall(r"\[\[([^\]|#\n]+)", content):
                    if link not in seen_links:
                        seen_links.add(link)
                        links_this_hop.append(link)

            for link_title in links_this_hop[:6]:  # cap at 6 per hop
                results = self.search(f'"{link_title}"', context_length=100)
                for r in results[:1]:  # take best match only
                    fname = r.get("filename", "")
                    if fname:
                        note = self.read(fname)
                        if note:
                            all_contents.append(note)
                            next_layer.append(note)

            current_layer = next_layer

        return all_contents
