"""Assemble a deterministic archive from an allow-list, excluding local and test data."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from check import check, MOD, table

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'
VERSION = '1.0.3'


def package():
    check()
    assert table('mod.toml')['version'] == 5
    DIST.mkdir(exist_ok=True)
    target = DIST / f'DirtTownG350d-v{VERSION}.zip'
    names = [MOD / n for n in ('mod.toml', 'g350d.toml', 'g350d.mesh', 'road.toml', 'engine_load.luau')]
    names += [ROOT / 'README.md', ROOT / 'LICENSE']
    contents = {p.relative_to(ROOT).as_posix(): p.read_bytes() for p in names}
    with ZipFile(target, 'w') as archive:
        for name, data in contents.items():
            info = ZipInfo(name, (2026, 12, 24, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(target) as archive:
        assert archive.testzip() is None and archive.namelist() == list(contents)
        assert all(archive.read(k) == v for k, v in contents.items())
    digest = sha256(target.read_bytes()).hexdigest()
    sums = target.with_suffix('.sha256') if '-rc.' in VERSION else DIST/'SHA256SUMS.txt'
    sums.write_bytes(f'{digest}  {target.name}\n'.encode('ascii'))
    print(f'{target.name}: {target.stat().st_size} bytes; SHA-256 {digest}')


if __name__ == '__main__':
    package()
