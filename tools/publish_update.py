#!/usr/bin/env python3
"""Publish a Zombury content update.

Builds a signed Godot resource pack from the files that differ from the
installed APK, writes updates/manifest.json and keeps the last two packs.

  python3 publish_update.py --repo . --godot /path/to/Godot_v4.7.2 \
      --key update-signing-key.pem --base-assets /path/to/apk/assets \
      --files changed.json --version-name 1.2.0 --notes "Sharper trees"

Versions follow MAJOR.MINOR.PATCH: PATCH for fixes, MINOR for new features,
MAJOR for big changes. The manifest also keeps a plain release counter
("version") that the game uses to tell which pack is newer.

changed.json maps res:// paths to files on disk and must list EVERY file that
differs from the APK, not only this release's changes: players skip straight
from whatever they have to the newest pack.
Scripts and scenes that the APK stores compiled get a .remap pointing at the
new text file automatically.
"""
import argparse, base64, hashlib, json, os, subprocess, sys, tempfile, time
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

ap = argparse.ArgumentParser()
ap.add_argument('--repo', required=True)
ap.add_argument('--godot', required=True)
ap.add_argument('--key', required=True)
ap.add_argument('--base-assets', required=True, help='assets/ folder unpacked from the APK players have')
ap.add_argument('--files', required=True)
ap.add_argument('--notes', required=True)
ap.add_argument('--version-name', required=True, help='MAJOR.MINOR.PATCH, higher than the last release')
ap.add_argument('--min-app', type=int, default=1)
a = ap.parse_args()

upd = os.path.join(a.repo, 'updates'); os.makedirs(upd, exist_ok=True)
man_path = os.path.join(upd, 'manifest.json')
old = json.load(open(man_path)) if os.path.exists(man_path) else {}
import re
assert re.fullmatch(r'\d+\.\d+\.\d+', a.version_name), 'version must look like 1.2.0'
semver = lambda v: tuple(int(x) for x in v.split('.'))
if old.get('version_name'): assert semver(a.version_name) > semver(old['version_name']), f"{a.version_name} is not higher than {old['version_name']}"
version = int(old.get('version', 0)) + 1
pack_name = f'zombury-{a.version_name}.pck'
files = json.load(open(a.files))

tmp = tempfile.mkdtemp()
spec = []
for res, src in sorted(files.items()):
    assert res.startswith('res://') and os.path.isfile(src), (res, src)
    spec.append({'res': res, 'src': os.path.abspath(src)})
    rel = res[len('res://'):]
    if os.path.exists(os.path.join(a.base_assets, rel + '.remap')) and res + '.remap' not in files:
        r = os.path.join(tmp, hashlib.md5(res.encode()).hexdigest() + '.remap')
        open(r, 'w').write(f'[remap]\n\npath="{res}"\n')
        spec.append({'res': res + '.remap', 'src': r})
vj = os.path.join(tmp, 'version.json')
json.dump({'name': a.version_name, 'release': version}, open(vj, 'w'))
spec.append({'res': 'res://updater/version.json', 'src': vj})
json.dump(spec, open(os.path.join(tmp, 'spec.json'), 'w'))
out = os.path.join(upd, pack_name)
here = os.path.dirname(os.path.abspath(__file__))
subprocess.run([a.godot, '--headless', '--script', os.path.join(here, 'make_pack.gd'), '--', out, os.path.join(tmp, 'spec.json')], check=True)

data = open(out, 'rb').read()
key = serialization.load_pem_private_key(open(a.key, 'rb').read(), None)
sig = key.sign(data, padding.PKCS1v15(), hashes.SHA256())
manifest = {
    'format': 1, 'version': version, 'version_name': a.version_name, 'pack': pack_name, 'size': len(data),
    'sha256': hashlib.sha256(data).hexdigest(), 'signature': base64.b64encode(sig).decode(),
    'min_app': a.min_app, 'notes': a.notes,
    'published': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
    'files': sorted(s['res'] for s in spec),
}
json.dump(manifest, open(man_path, 'w'), indent=1)
keep = {pack_name, old.get('pack')}
for f in os.listdir(upd):
    if f.endswith('.pck') and f not in keep: os.remove(os.path.join(upd, f))
cl = os.path.join(a.repo, 'CHANGELOG.md')
body = open(cl).read() if os.path.exists(cl) else '# Changelog\n'
head, _, rest = body.partition('\n')
entry = f"\n## {a.version_name} ({time.strftime('%Y-%m-%d', time.gmtime())})\n\n" + ''.join(f'- {n.strip()}\n' for n in a.notes.split(';') if n.strip())
open(cl, 'w').write(head + '\n' + entry + rest)
print(f'Published {a.version_name} (release {version}): {pack_name}, {len(data)} bytes, {len(spec)} files')
print(f'Next: git add -A && git commit -m "Release {a.version_name}" && git tag v{a.version_name} && git push --follow-tags')
