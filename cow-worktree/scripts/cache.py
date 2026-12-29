"""Optional, fail-closed macOS cache seeding. Use worktree.sh as the entry point."""
import ctypes as C
import hashlib
import os
from pathlib import Path
import re
import stat
import struct
import sys
import tempfile

LIB = C.CDLL(None, use_errno=True)
EXCLUDED = {'.git', '.npmrc', '.netrc', '.pypirc', '.ssh', '.aws', '.gnupg', '.docker',
            '.cache', '.vite', '.next', '.turbo', '.pnpm-store', '.venv', '.ds_store'}
PRIVATE = re.compile(r'(^\.env($|\.)|'
                     r'^(credentials?|secrets?|id_rsa|id_ed25519)(\.|$)|\.(pem|key|pfx|p12|db|db3|sqlite[0-9]*)(-.*)?$)', re.I)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def apfs(path):
    # Darwin statfs64, f_fstypename at byte 72. Unknown layouts fail closed.
    require(sys.platform == 'darwin', 'requires macOS APFS')
    buf = C.create_string_buffer(4096)
    statfs = getattr(LIB, 'statfs$INODE64', LIB.statfs)
    require(statfs(os.fsencode(path), buf) == 0 and buf.raw[72:77] == b'apfs\0',
            'not a confirmed APFS mount')


def clone_id(path):
    # Darwin ATTR_CMNEXT_CLONEID with FSOPT_ATTR_CMN_EXTENDED.
    attrs = struct.pack('=HHIIIII', 5, 0, 0, 0, 0, 0, 0x100)
    out = C.create_string_buffer(12)
    require(LIB.getattrlist(os.fsencode(path), attrs, out, 12, 0x20) == 0, 'clone ID unavailable')
    length, value = struct.unpack('=IQ', out.raw)
    require(length == 12 and value, 'unknown clone ID')
    return value


def verify(src, dst):
    require(src.stat().st_ino != dst.stat().st_ino and clone_id(src) == clone_id(dst),
            'CoW verification failed')


def candidate(root, sub, folder):
    require(folder in ('node_modules', '.go-build') and not sub.is_absolute()
            and '..' not in sub.parts, 'invalid candidate')
    base = root / sub
    require(base.resolve(strict=True) == base and base.is_dir(), 'linked project directory')
    path = base / folder
    require(not path.is_symlink(), 'linked cache path')
    return path


def profile(root, kind, sub, versions, manifest, lock, folder):
    require(re.fullmatch(r'[A-Za-z0-9_.+/@=-]+', versions), 'invalid environment profile')
    fields = versions.split('+')
    for tool in (('go',) if kind == 'go' else ('node', kind)):
        require(any(re.fullmatch(tool + r'@\d+\.\d+\.\d+[-.a-zA-Z0-9]*', f) for f in fields),
                'supply exact versions for ' + tool)
    path = candidate(root, Path(sub), folder)
    base = path.parent
    digest = hashlib.sha256()
    for value in (str(sub), kind, versions, os.uname().machine, os.uname().release):
        digest.update(os.fsencode(value) + b'\0')
    for name in (manifest, lock):
        p = base / name
        require(p.is_file() and not p.is_symlink(), 'missing or linked manifest/lockfile')
        digest.update(hashlib.sha256(p.read_bytes()).digest())
    return path, digest


def inventory(folder, root, digest):
    # An attested local install is required. These checks are additional safeguards.
    require(folder.is_dir() and not folder.is_symlink(), 'missing or linked donor')
    items = []
    device = folder.stat().st_dev
    total = 0
    for directory, dirs, files in os.walk(folder, onerror=raise_error):
        dirs.sort()
        for name in sorted(dirs + files):
            p = Path(directory) / name
            rel = p.relative_to(folder)
            st = p.lstat()
            require(st.st_dev == device and name.lower() not in EXCLUDED and not PRIVATE.search(name), 'private data, transient output or mount')
            digest.update(os.fsencode(rel) + b'\0' + str(stat.S_IFMT(st.st_mode) if stat.S_ISDIR(st.st_mode) else st.st_mode).encode() + b'\0')
            if stat.S_ISLNK(st.st_mode):
                link = os.readlink(p)
                require(not os.path.isabs(link) and folder in p.resolve(strict=True).parents,
                        'external, dangling or absolute link')
                # A relative link must stay inside even before resolving other links.
                depth = len(rel.parts) - 1
                for part in Path(link).parts:
                    depth += -1 if part == '..' else 1
                    require(depth >= 0, 'link traverses outside cache')
                digest.update(os.fsencode(link) + b'\0')
                items.append((rel, link))
            elif stat.S_ISDIR(st.st_mode):
                items.append((rel, None))
            else:
                total += st.st_size
                require(stat.S_ISREG(st.st_mode) and st.st_size <= 128 * 1024**2
                        and total <= 4 * 1024**3, 'special file or size budget exceeded')
                h = hashlib.sha256()
                with p.open('rb') as f:
                    tail = b''
                    while True:
                        data = f.read(1024 * 1024)
                        if not data:
                            break
                        h.update(data)
                        block = tail + data
                        require(not any(x in block for x in (os.fsencode(root), b'/Users/', b'/home/',
                                b'/private/tmp/', b'/Volumes/', b'/workspace/', b'-----BEGIN PRIVATE KEY',
                                b'-----BEGIN RSA PRIVATE KEY', b'_authToken=', b'SQLite format 3\x00')),
                                'embedded local path, credential or database')
                        tail = block[-max(128, len(os.fsencode(root))):]
                digest.update(h.digest())
                items.append((rel, st.st_size))
    require(total > 0, 'empty cache')
    return items, digest.hexdigest()


def raise_error(error):
    raise error


def clone(src, dst, items, expected, root, target_digest):
    apfs(src)
    apfs(dst.parent)
    require(src.stat().st_dev == dst.parent.stat().st_dev, 'different volumes')
    with tempfile.TemporaryDirectory(prefix='.cow-stage-', dir=dst.parent) as td:
        tmp = Path(td)
        stage = tmp / 'payload'
        stage.mkdir()
        verified = 0
        for rel, kind in items:
            a, b = src / rel, stage / rel
            if kind is None:
                b.mkdir(mode=0o700)
            elif isinstance(kind, str):
                b.symlink_to(kind)
            else:
                require(LIB.clonefile(os.fsencode(a), os.fsencode(b), 1) == 0,
                        'clonefile refused a file')
                if kind:
                    verify(a, b)
                    verified += 1
        require(inventory(stage, root, target_digest)[1] == expected, 'content changed')
        # RENAME_EXCL prevents replacing even an empty directory created by another agent.
        require(LIB.renamex_np(os.fsencode(stage), os.fsencode(dst), 4) == 0, 'publish refused')
    logical = sum(size for _, size in items if isinstance(size, int))
    print(f'CoW verified for {verified} nonempty files in {dst}, logical_bytes={logical}')


def main(args):
    require(sys.platform == 'darwin', 'non-macOS volume')
    action = args[0]
    dest = Path.cwd()
    if action == 'mounts':
        donor, sub, folder = args[1:]
        src = candidate(Path(donor), Path(sub), folder)
        dst = candidate(dest, Path(sub), folder)
        require(not os.path.lexists(dst), 'destination exists; leave it intact')
        apfs(src)
        apfs(dst.parent)
        require(src.stat().st_dev == dst.parent.stat().st_dev, 'different volumes')
        return
    settings = args[1:7]
    if action == 'seal':
        source, digest = profile(dest, *settings)
        apfs(source)
        print(inventory(source, dest, digest)[1])
        return
    require(action == 'seed', 'use worktree.sh')
    src, seal, probe = args[7:]
    src = Path(src)
    verify(Path(probe) / 'source', Path(probe) / 'clone')
    source, digest = profile(src, *settings)
    target, target_digest = profile(dest, *settings)
    require(not os.path.lexists(target), 'destination exists; leave it intact')
    require(digest.digest() == target_digest.digest(), 'incompatible manifests')
    items, fingerprint = inventory(source, src, digest)
    require(fingerprint == seal, 'build profile or sealed contents changed')
    clone(source, target, items, fingerprint, src, target_digest)


if __name__ == '__main__':
    try:
        main(sys.argv[1:])
    except (OSError, ValueError, RuntimeError, AttributeError, IndexError) as error:
        print(f'FALLBACK: {error}. Use project-native setup; never bulk-copy.', file=sys.stderr)
        sys.exit(2)
