"""Build, make the BPS patch, verify it and zip it with the README:  python -X utf8 tools/release.py 1.0-beta

Writes release/Animal_Breeder_3_EN_v<version>.zip. Publishes nothing.
The zipped README gets web links, as the pictures and docs are not in the zip."""
import re, subprocess, sys, zipfile, zlib
from hashlib import md5, sha1
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORIG, BUILT = ROOT / 'rom/animalbreeder3.gbc', ROOT / 'build/Animal Breeder 3 EN.gbc'
stem = f'Animal_Breeder_3_EN_v{sys.argv[1]}'
out = ROOT / 'release'; out.mkdir(exist_ok=True); bps = out / f'{stem}.bps'
run = lambda *a: subprocess.run([sys.executable, '-X', 'utf8', *map(str, a)], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
run('tools/build.py')
run('tools/bps.py', 'make', ORIG, BUILT, bps)
check = out / 'check.gbc'; run('tools/bps.py', 'apply', ORIG, bps, check)
d = BUILT.read_bytes(); assert check.read_bytes() == d, 'patch does not reproduce the build'
check.unlink()
readme = (ROOT / 'README.md').read_text('utf8')
for s in ('%08X' % zlib.crc32(d), md5(d).hexdigest(), sha1(d).hexdigest(), f'{stem}.bps'): assert s in readme, f'README lacks {s}'
REPO, TAG = 'Ashnard/animal-breeder-3-english', f'v{sys.argv[1]}'
readme = re.sub(r'(\]\(|src=")preview/', rf'\1https://raw.githubusercontent.com/{REPO}/{TAG}/preview/', readme)
readme = readme.replace('](docs/', f'](https://github.com/{REPO}/blob/{TAG}/docs/')
assert not re.search(r'(\]\(|src=")(?!https://)', readme), 'relative link left in the zipped README'
with zipfile.ZipFile(out / f'{stem}.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(bps, bps.name); z.writestr('README.md', readme)
print(out / f'{stem}.zip', sha1(d).hexdigest())
