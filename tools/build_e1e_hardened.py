#!/usr/bin/env python3
"""Supported E1E NTSC build wrapper; legacy generators remain untouched.
Linux amd64, Python >=3.10, Git and exact shared-kit DASM. No release authority.
"""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

COMMITS = {'D': '8d148ba71b1b0721105506314d11e62ed9c4ce01', 'E': 'fa385d6e0305617c3cde27898a1934daf0b956a3'}
TREES = {'D': '75e95be152227b01601218b2dd8ae51d1b74ba25', 'E': '5b3da97dffdba6ed0f574ac967e8c88b17ca27fe'}
ROM = {'D': '37254135026e805cc74bf8e66bfb513312f929e23054eb8e00e55a7ba62c4a28', 'E': '8435d13aa2ceef24733deab9974bba06ae34a84e977f93c8858f9b41e1a63d2b'}
BANK = {
    'D': ['01f3f118b751313bbd79dc1bfcb9de0d5020f1337b6b8a8b1d4b5ca21de4e924', '0ed85d30b14746964e641321b216a589265a6cfc839cfedcddd38200754027a0', '4b1c13960614d1ed80eff86d9fa7ec69e945208e3da6d1588829085674fb6d3a', 'f8968e2f1df2ed4d5c6049f0ae10819588b3582f75384a925562a47dd576076e'],
    'E': ['01f3f118b751313bbd79dc1bfcb9de0d5020f1337b6b8a8b1d4b5ca21de4e924', '6675c8e632cf88ee77570884f8e9c0d878d83ea1ab2f88bc73abe59eb27a128e', 'fe2dbc920178a221ff1de05513e68a7d25d01b66eac19d593734dff6058cf2b1', '6af5badcc9beb5286a3a279c72dc62a830879cdb93ac77c112cc9b9464d88fd7']}
ASM_SYM = {'D': '9b72cfc74d12b0724389b75ac3ec5bdc1a9932a2622894c419addedbb36c9d7a', 'E': 'd7e1f3908348b6d159ef6adbbd2c2aa555bbb1a6a76dd3778b392836e3a9ec0e'}
LISTING = {'D': '1051964ef8d071bcd78fa9fe11fd5a469ee6a53df525ac3add70acfdaf1d81a5', 'E': '126e6e1157d128d7691af371c1a66d96ad08d2df58ce25417cb51b22fbfac3bd'}
DASM = 'cfb23732297a4fe1c8d4a78d44206037d97733aedb2772503bbf029a4aa91291'
KIT = 'b33c322b4671e0b8343373d859f60b34105e1941a2d64c29c8a41dd44e36794b'
RANGES = [[], [(0x52a, 0x545), (0x55e, 0x565), (0x950, 0x982)], [(0x2bf, 0x2e7)], [(0, 0x185)]]
NAMES = {'D': 'SLUICE_PANIC_NTSC.bin', 'E': 'FISH_SLUICE_RC5_E1E_NTSC.bin'}

class GateError(RuntimeError):
    pass

def require(ok: bool, message: str) -> None:
    if not ok:
        raise GateError(message)

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def digest(path: Path) -> str:
    return sha(path.read_bytes())

def interpreter() -> None:
    require(sys.flags.optimize == 0 and __debug__ and not os.environ.get('PYTHONOPTIMIZE'), 'optimized Python/PYTHONOPTIMIZE forbidden')
    require(sys.version_info >= (3, 10) and sys.platform == 'linux' and platform.machine() == 'x86_64', 'unsupported host')

def absent(path: Path) -> None:
    require(not os.path.lexists(path), 'output exists: ' + str(path))

def run(cmd, cwd: Path, env: dict, log: Path | None = None) -> str:
    result = subprocess.run([str(x) for x in cmd], cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180, text=True, errors='replace')
    if log is not None:
        log.write_text(result.stdout)
    require(result.returncode == 0, f'child exit {result.returncode}: {cmd[0]}\n{result.stdout[-3000:]}')
    return result.stdout.strip()

def extract(archive: Path, dest: Path, version: str, env: dict) -> None:
    dest.mkdir()
    seen = set()
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None, 'source ZIP CRC')
        for entry in z.infolist():
            name = PurePosixPath(entry.filename)
            require(not name.is_absolute() and '..' not in name.parts and '.git' not in name.parts and '\\' not in entry.filename and name.parts, 'unsafe ZIP path')
            if entry.is_dir():
                continue
            mode = entry.external_attr >> 16
            require(stat.S_IFMT(mode) in (0, stat.S_IFREG) and name not in seen, 'nonregular/duplicate ZIP entry')
            seen.add(name)
            target = dest.joinpath(*name.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(z.read(entry))
            target.chmod(0o755 if mode & 0o111 else 0o644)
    run(['git', 'init', '-q'], dest, env)
    run(['git', '-c', 'core.filemode=true', '-c', 'core.autocrlf=false', 'add', '-f', '.'], dest, env)
    tree = run(['git', 'write-tree'], dest, env)
    require(tree == TREES[version], f'{version} source tree mismatch: {tree}')

def tool(path: Path) -> None:
    require(path.is_file() and digest(path) == DASM and os.access(path, os.X_OK), 'DASM identity/executable mismatch')

def normalized_listing(path: Path) -> bytes:
    return re.sub(rb'(?m)^(------- FILE ).*?(/bank[0-3]\.asm LEVEL )', rb'\1ROOT\2', path.read_bytes())

def read_version(root: Path, version: str) -> list[bytes]:
    rom = (root / NAMES[version]).read_bytes()
    require(len(rom) == 16384 and sha(rom) == ROM[version], version + ' full ROM identity')
    banks = [(root / f'NTSC_bank{i}.bin').read_bytes() for i in range(4)]
    require(all(len(b) == 4096 for b in banks), version + ' bank size')
    require([sha(b) for b in banks] == BANK[version] and b''.join(banks) == rom, version + ' bank identity/order')
    require(all(b[-6:] == b'\xc0\xff' * 3 and b[0xfc0:] == banks[0][0xfc0:] for b in banks), version + ' F6 stub/vectors')
    require((root / 'SLUICE_PANIC_NTSC.bin').read_bytes() == rom, version + ' historical alias')
    generated = [root / f'bank{i}.asm' for i in range(4)] + [root / f'NTSC_bank{i}.sym' for i in range(4)]
    require(sha(b''.join(p.read_bytes() for p in generated)) == ASM_SYM[version], version + ' generated ASM/symbol identity')
    require(sha(b''.join(normalized_listing(root / f'NTSC_bank{i}.lst') for i in range(4))) == LISTING[version], version + ' listing identity')
    return banks

def identity(d: Path, e: Path) -> None:
    old, new = read_version(d, 'D'), read_version(e, 'E')
    for i, (a, b) in enumerate(zip(old, new)):
        diff = {j for j, (x, y) in enumerate(zip(a, b)) if x != y}
        allowed = {j for lo, hi in RANGES[i] for j in range(lo, hi)}
        require(diff == allowed and all(b[j] == 255 for j in diff) and a[0xfc0:] == b[0xfc0:], f'bank {i} exact FF-only diff/stub')

def inventory(root: Path) -> dict:
    items = sorted(root.rglob('*'))
    require(all(not p.is_symlink() and (p.is_file() or p.is_dir()) for p in items), 'nonregular delivery item')
    return {p.relative_to(root).as_posix(): digest(p) for p in items if p.is_file() and p != root / 'manifest.json'}

def verify(root: Path) -> None:
    identity(root / 'D', root / 'E')
    receipt = json.loads((root / 'receipt.json').read_text())
    expected_receipt = {'status': 'VALIDATED_NTSC_BUILD', 'rom': ROM, 'trees': TREES, 'commits': COMMITS, 'dasm_sha256': DASM, 'bank_sha256': BANK, 'asm_symbols_sha256': ASM_SYM, 'normalized_listings_sha256': LISTING, 'diff_counts': [0,84,40,389], 'approved_kit_sha256': KIT, 'optimize': 0, 'wrapper_sha256': digest(Path(__file__))}
    require(all(receipt.get(k) == v for k, v in expected_receipt.items()), 'receipt identity')
    files = inventory(root)
    expected_files = {'D-build.log', 'E-build.log', 'receipt.json', 'D/bank_report.json', 'E/diff.json', 'E/FISH_SLUICE_RC5_E1E_NTSC.bin'}
    for v in ['D', 'E']:
        expected_files.update({v+'/SLUICE_PANIC_NTSC.bin', v+'/NTSC.sym'})
        expected_files.update(v+f'/bank{i}.asm' for i in range(4))
        expected_files.update(v+f'/NTSC_bank{i}.{ext}' for i in range(4) for ext in ['bin','sym','lst'])
        require((root/v/'NTSC.sym').read_bytes() == (root/v/'NTSC_bank0.sym').read_bytes(), v+' symbol alias identity')
    expected_files.update(f'D/NTSC_bank{i}.log' for i in range(4))
    require(set(files) == expected_files, 'unexpected/missing delivery files')
    require(json.loads((root / 'manifest.json').read_text()) == files, 'manifest/inventory mismatch')

def publish(stage: Path, output: Path) -> None:
    verify(stage)
    absent(output)
    # Linux atomic rename with RENAME_NOREPLACE; never overwrite another build.
    libc = ctypes.CDLL(None, use_errno=True)
    fn = libc.renameat2
    fn.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    fn.restype = ctypes.c_int
    if fn(-100, os.fsencode(stage), -100, os.fsencode(output), 1) != 0:
        raise OSError(ctypes.get_errno(), 'atomic no-replace publish failed')

def build(dzip: Path, ezip: Path, dasm: Path, output: Path) -> None:
    interpreter()
    absent(output)
    tool(dasm)
    require(output.parent.is_dir(), 'output parent must exist')
    with tempfile.TemporaryDirectory(prefix='.e1e-unvalidated-', dir=output.parent) as tmp:
        work = Path(tmp)
        (work / 'bin').mkdir()
        (work / 'home').mkdir()
        executable = work / 'bin' / 'dasm'
        shutil.copy2(dasm, executable)
        tool(executable)
        env = {'PATH': str(work / 'bin') + ':/usr/bin:/bin', 'HOME': str(work / 'home'), 'LC_ALL': 'C.UTF-8', 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null', 'PYTHONHASHSEED': '0'}
        stage = work / 'validated'
        stage.mkdir()
        source_hashes = []
        generator_hashes = {}
        for version, archive, generator in [('D', dzip, 'build_rc5_e1d.py'), ('E', ezip, 'build_rc5_e1e.py')]:
            source = work / ('source' + version)
            snapshot = work / ('input' + version + '.zip')
            shutil.copyfile(archive, snapshot)
            source_hashes.append(digest(snapshot))
            extract(snapshot, source, version, env)
            generator_hashes[version] = {str(f.relative_to(source)): digest(f) for f in [source/'src/main.asm', source/'graphics/V1/asm/graphics_data.inc', source/'tools/build_rc2.py', source/'tools/build_rc5_a1.py', source/'tools/build_rc5_e1d.py', source/'tools'/generator]}
            run([sys.executable, '-I', '-c', 'import sys; sys.exit(0 if __debug__ and sys.flags.optimize == 0 else 1)'], source, env)
            dest = work / ('native' + version)
            run([sys.executable, '-I', 'tools/' + generator, str(dest)], source, env, stage / (version + '-build.log'))
            read_version(dest, version)
            copy = stage / version
            copy.mkdir()
            for path in sorted(dest.iterdir()):
                if path.is_file() and (path.name.startswith(('NTSC', 'bank', 'diff')) or path.name in NAMES.values()):
                    shutil.copy2(path, copy / path.name)
        read_version(work / 'nativeE_baseline', 'D')
        identity(stage / 'D', stage / 'E')
        tool(executable)
        receipt = {'status': 'VALIDATED_NTSC_BUILD', 'commits': COMMITS, 'trees': TREES, 'rom': ROM, 'bank_sha256': BANK, 'asm_symbols_sha256': ASM_SYM, 'normalized_listings_sha256': LISTING, 'diff_counts': [0,84,40,389], 'dasm_sha256': DASM, 'dasm_version': '2.20.14.1 (pinned binary)', 'approved_kit_sha256': KIT, 'python': sys.version, 'optimize': sys.flags.optimize, 'git': run(['git','--version'], work, env), 'wrapper_sha256': digest(Path(__file__)), 'infrastructure_commit_ci': os.environ.get('GITHUB_SHA'), 'ci_run_id': os.environ.get('GITHUB_RUN_ID'), 'commands': ['python -I tools/build_rc5_e1d.py <fresh D>', 'python -I tools/build_rc5_e1e.py <fresh E>'], 'source_zip_sha256': source_hashes, 'generator_inputs_sha256': generator_hashes, 'result': 'all mandatory local gates passed; not product promotion'}
        (stage / 'receipt.json').write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n')
        (stage / 'manifest.json').write_text(json.dumps(inventory(stage), indent=2, sort_keys=True) + '\n')
        publish(stage, output)

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    b = sub.add_parser('build')
    for name in ['dzip', 'ezip', 'dasm', 'output']:
        b.add_argument('--' + name, type=Path, required=True)
    v = sub.add_parser('verify')
    v.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        interpreter()
        if args.command == 'build':
            build(args.dzip.resolve(), args.ezip.resolve(), args.dasm.resolve(), args.output.absolute())
        else:
            verify(args.output)
        print('VALIDATED_NTSC_BUILD: exact E1D/E1E identity; no product promotion')
        return 0
    except (GateError, OSError, ValueError, KeyError, TypeError, AttributeError, zipfile.BadZipFile, subprocess.SubprocessError) as exc:
        print('REJECTED: ' + str(exc), file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
