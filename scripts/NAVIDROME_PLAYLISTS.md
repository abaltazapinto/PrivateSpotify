# Navidrome playlist automation

Run from the root of the PrivateSpotify repository on a trusted device connected
to the server (for example via Tailscale). Python 3 is the only dependency.

1. Copy legally obtained music into the correct server folders and let Navidrome
   scan them.
2. Update the JSON batch file with the exact artist/title tags and playlist names.
   Set `create: true` only when creating a missing playlist is intended.
3. Preview (replace SERVER_URL with your local Navidrome base URL):

   ```bash
   python3 scripts/navidrome_playlists.py --url SERVER_URL --manifest scripts/jamendo-playlists.json
   ```

4. If the preview is correct, apply:

   ```bash
   python3 scripts/navidrome_playlists.py --url SERVER_URL --manifest scripts/jamendo-playlists.json --apply
   ```

Use the same Navidrome account that owns your existing playlists. The script asks
for the username and password locally; it does not save either in Git or files.
Use HTTPS or your trusted encrypted VPN. Never expose the server directly.

The script resolves tracks by exact normalized artist/title, refuses missing or
ambiguous tracks and ambiguous or non-owned playlists, and plans the entire
batch before writing. It creates only explicitly permitted missing playlists and
appends missing track IDs to existing playlists using the Subsonic API; it never
deletes songs, playlists or existing entries, and does not reorder them.
It checks each playlist again before writing and verifies the result afterwards.
Repeated executions do not append duplicate IDs. The batch is not transactional:
if a later request fails, earlier successful changes remain. Rerun the preview
before trying again. Existing duplicate entries or audio files are not removed.

This does not change browser selections, transfer audio or force server scans.
The current Jamendo manifest contains seven Ambient tracks and two Piano tracks.

Local simulated tests:
```bash
python3 -m unittest discover -s scripts -v
```

API references: https://www.navidrome.org/docs/developers/subsonic-api/ and
https://subsonic.org/pages/api.jsp .
