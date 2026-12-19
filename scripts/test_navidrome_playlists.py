import contextlib
import io
import unittest
from navidrome_playlists import plan, execute


class FakeApi:
    user = "test"

    def __init__(self):
        self.playlists = {"Piano": ["old"]}
        self.songs = [
            {"id": "a", "artist": "Artist", "title": "Tune"},
            {"id": "b", "artist": "Another", "title": "l'espe\u0301rance"},
        ]
        self.writes = []

    def call(self, endpoint, **p):
        if endpoint == "getPlaylists":
            return {"playlists": {"playlist": [{"name": n, "owner": self.user, "id": n} for n in self.playlists]}}
        if endpoint == "getPlaylist":
            return {"playlist": {"entry": [{"id": s} for s in self.playlists[p["id"]]]}}
        if endpoint == "search3":
            return {"searchResult3": {"song": self.songs}}
        self.writes.append(endpoint)
        if endpoint == "createPlaylist":
            self.playlists[p["name"]] = list(p["songId"])
        elif endpoint == "updatePlaylist":
            self.playlists[p["playlistId"]].extend(p["songIdToAdd"])
        else:
            raise AssertionError(endpoint)
        return {}


MANIFEST = [
    {"name": "Ambient", "create": True, "tracks": [["Another", "l'espérance"]]},
    {"name": "Piano", "create": False, "tracks": [["Artist", "Tune"]]},
]


class PlaylistTests(unittest.TestCase):
    def setUp(self):
        self.api = FakeApi()
        self.output = contextlib.redirect_stdout(io.StringIO())
        self.output.__enter__()
        self.addCleanup(self.output.__exit__, None, None, None)

    def test_dry_run(self):
        execute(self.api, plan(self.api, MANIFEST))
        self.assertEqual(self.api.writes, [])

    def test_create_append_and_repeat(self):
        execute(self.api, plan(self.api, MANIFEST), True)
        self.assertEqual(self.api.playlists, {"Piano": ["old", "a"], "Ambient": ["b"]})
        execute(self.api, plan(self.api, MANIFEST), True)
        self.assertEqual(self.api.writes, ["createPlaylist", "updatePlaylist"])

    def test_missing_track_blocks_all(self):
        self.api.songs.pop(0)
        with self.assertRaises(RuntimeError):
            plan(self.api, MANIFEST)
        self.assertEqual(self.api.writes, [])

    def test_ambiguous_track_blocks_all(self):
        self.api.songs.append({"id": "c", "artist": "Artist", "title": "Tune"})
        with self.assertRaises(RuntimeError):
            plan(self.api, MANIFEST)
        self.assertEqual(self.api.writes, [])

    def test_missing_required_playlist(self):
        self.api.playlists.clear()
        with self.assertRaises(RuntimeError):
            plan(self.api, MANIFEST)
        self.assertEqual(self.api.writes, [])

    def test_concurrent_change_blocks_write(self):
        prepared = plan(self.api, MANIFEST)
        self.api.playlists["Ambient"] = ["other"]
        with self.assertRaises(RuntimeError):
            execute(self.api, prepared, True)
        self.assertEqual(self.api.writes, [])


if __name__ == "__main__":
    unittest.main()
