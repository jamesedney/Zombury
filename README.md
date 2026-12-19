# Zombury updates

Zombury checks this repository each time it starts and installs new content
without a reinstall.

## How it works

1. The game fetches `updates/manifest.json` from this repository.
2. If the manifest lists a newer version than the one installed, the game
   downloads the pack it names (`updates/zombury-N.pck`).
3. It checks the pack's size, SHA-256 hash and RSA signature against a public
   key built into the APK. A pack that fails any check is discarded.
4. It loads the pack over the game's own files and starts the game. Offline,
   it starts with the last pack it installed.
5. If a new pack fails to keep the game running for 12 seconds on three
   launches in a row, the game goes back to the previous pack and skips that
   version.

Packs can change art, shaders, scripts and scenes. Engine or Android changes
(permissions, app icon, Godot version) still need a new APK.

## Publishing an update

```
python3 tools/publish_update.py --repo . \
  --godot /path/to/Godot_v4.7.2-stable \
  --key /safe/place/update-signing-key.pem \
  --base-assets /path/to/unzipped-apk/assets \
  --files changed.json --notes "What changed"
git add updates && git commit -m "Update N" && git push
```

`changed.json` maps `res://` paths to files on disk. It must list **every**
file that differs from the APK players installed, not only the latest
changes, because players go straight from whatever they have to the newest
pack.

## Keys

The update-signing key and the APK signing keystore are **not** in this
repository and must never be committed. Without the update key no one can
publish an update the game will accept; without the APK keystore a new APK
cannot be installed over the current one.
