#!/usr/bin/env python3
"""Add manifest tracks to Navidrome playlists (dry-run by default).

Python 3 standard library only. Run on a machine connected to your Navidrome.
Usage: python3 scripts/navidrome_playlists.py --url URL --manifest FILE [--apply]
"""
import argparse
import getpass
import hashlib
import json
import secrets
import sys
import unicodedata
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


def normalized(value):
    return " ".join(unicodedata.normalize("NFC", value).replace("_", " ").casefold().split())


class Api:
    def __init__(self, url, user, password):
        parsed = urlsplit(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Provide the server base URL, without credentials or query.")
        self.url = url.rstrip("/")
        self.user = user
        self.password = password

    def call(self, endpoint, **params):
        salt = secrets.token_hex(16)
        token = hashlib.md5((self.password + salt).encode()).hexdigest()
        body = urlencode(dict(u=self.user, t=token, s=salt, v="1.16.1",
                              c="PrivateSpotify", f="json", **params), doseq=True).encode()
        request = Request(self.url + "/rest/" + endpoint + ".view", data=body)
        with urlopen(request, timeout=20) as response:
            result = json.load(response)["subsonic-response"]
        if result.get("status") != "ok":
            raise RuntimeError(f"{endpoint}: API error {result.get('error', {}).get('code', '?')}")
        return result


def find_track(api, artist, title):
    matches = {}
    for query in (artist.replace("_", " "), title):
        offset = 0
        while True:
            songs = api.call("search3", query=query, artistCount=0, albumCount=0,
                             songCount=100, songOffset=offset).get("searchResult3", {}).get("song", [])
            for song in songs:
                if normalized(song.get("artist", "")) == normalized(artist) and normalized(song.get("title", "")) == normalized(title):
                    matches[song["id"]] = song
            if len(songs) < 100:
                break
            offset += len(songs)
            if offset >= 10000:
                raise RuntimeError("Too many search results; refine the manifest.")
    if len(matches) != 1:
        raise RuntimeError(f"{artist} — {title}: {len(matches)} exact matches; expected 1.")
    return next(iter(matches))


def playlist_state(api, name):
    playlists = api.call("getPlaylists").get("playlists", {}).get("playlist", [])
    matches = [p for p in playlists if p.get("name") == name]
    if not matches:
        return None, []
    if len(matches) != 1 or matches[0].get("owner") != api.user:
        raise RuntimeError(f"{name}: ambiguous playlist or not owned by this user.")
    pid = matches[0]["id"]
    details = api.call("getPlaylist", id=pid)["playlist"]
    return pid, [song["id"] for song in details.get("entry", [])]


def plan(api, manifest):
    plans = []
    names = set()
    for item in manifest:
        name = item["name"]
        if not name or name in names or not item["tracks"]:
            raise ValueError("Playlist names must be unique and each must have tracks.")
        names.add(name)
        pid, before = playlist_state(api, name)
        if pid is None and not item.get("create", False):
            raise RuntimeError(f"{name}: existing playlist not found.")
        ids = []
        for artist, title in item["tracks"]:
            sid = find_track(api, artist, title)
            if sid not in ids:
                ids.append(sid)
        missing = [sid for sid in ids if sid not in before]
        plans.append((name, pid, before, missing))
    return plans


def execute(api, plans, apply=False):
    for name, pid, before, missing in plans:
        action = "create" if pid is None else "append"
        print(f"{name}: {len(before)} existing, {len(missing)} new ({action})")
    if not apply:
        print("DRY RUN — no changes made.")
        return
    for name, pid, before, missing in plans:
        if not missing:
            continue
        if playlist_state(api, name) != (pid, before):
            raise RuntimeError(f"{name}: changed since planning; rerun.")
        if pid is None:
            api.call("createPlaylist", name=name, songId=missing)
        else:
            api.call("updatePlaylist", playlistId=pid, songIdToAdd=missing)
        actual_pid, actual = playlist_state(api, name)
        if actual_pid is None or (pid is not None and actual_pid != pid) or actual != before + missing:
            raise RuntimeError(f"{name}: unexpected result; inspect before retrying.")
        print(f"Verified {name}: {len(actual)} tracks.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--user")
    parser.add_argument("--apply", action="store_true", help="Actually write playlists")
    args = parser.parse_args()
    try:
        with open(args.manifest, encoding="utf-8") as file:
            manifest = json.load(file)
        if not isinstance(manifest, list) or not manifest:
            raise ValueError("Manifest must be a non-empty list.")
        user = args.user or input("Navidrome username: ").strip()
        password = getpass.getpass("Navidrome password: ")
        api = Api(args.url, user, password)
        api.call("ping")
        execute(api, plan(api, manifest), args.apply)
    except (OSError, ValueError, RuntimeError, KeyError) as error:
        print(f"Stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
