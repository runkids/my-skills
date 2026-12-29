"""Run with python3 -I -B tests/test_worktree.py. Only temporary repos are used."""
import importlib.util
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

WT = Path(__file__).resolve().parents[1] / 'scripts' / 'worktree.sh'


class WorktreeTest(unittest.TestCase):
    def command(self, cwd, *args, code=0):
        env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, LC_ALL='C')
        p = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True)
        self.assertEqual(p.returncode, code, (args, p.stdout, p.stderr))
        return p.stdout + p.stderr

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='cow-test-')
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.repo = self.base / 'source'
        self.task = self.base / 'worker one'
        self.command(self.base, 'git', 'init', '-q', '-b', 'main', self.repo)
        for name, content in {'.gitignore': 'node_modules/\n.env\n*.sqlite*\nnotes/\n',
                              'package.json': '{}', 'package-lock.json': '{}',
                              'tracked': 'original'}.items():
            (self.repo / name).write_text(content)
        self.command(self.repo, 'git', 'add', '.')
        self.commit(self.repo)
        self.command(self.repo, 'bash', WT, 'create', 'worker', self.task, 'main')

    def commit(self, root):
        self.command(root, 'git', '-c', 'user.name=Test', '-c', 'user.email=test@example.org',
                     'commit', '-qam', 'fixture')

    def remove(self, code):
        head = self.command(self.task, 'git', 'rev-parse', 'HEAD').strip()
        return self.command(self.repo, 'bash', WT, 'remove', self.task, 'worker', head,
                            'refs/heads/main', '--agent-done', code=code)

    def test_clean_status_hides_private_files(self):
        paths = ['.env', 'state.sqlite', 'state.sqlite-wal', 'notes/my notes.md',
                 'node_modules/pkg/cache.bin', 'node_modules/pkg/unknown', 'notes/a\nb']
        for name in paths:
            p = self.task / name
            p.parent.mkdir(exist_ok=True, parents=True)
            p.write_text('private fixture')
        outside = self.base / 'outside'
        outside.write_text('untouched')
        (self.task / 'notes/link').symlink_to(outside)
        self.assertEqual(self.command(self.task, 'git', 'status', '--porcelain'), '')
        blocked = self.remove(1)
        self.assertEqual(outside.read_text(), 'untouched')
        for name in paths:
            self.assertEqual((self.task / name).read_text(), 'private fixture')
        listed = self.command(self.task, 'bash', WT, 'inventory')
        for report in (blocked, listed):
            for name in ['.env', 'state.sqlite-wal', 'notes/my', 'notes/link',
                         'node_modules/pkg/cache.bin', 'node_modules/pkg/unknown', r'a\nb']:
                self.assertIn(name, report)
            self.assertNotIn('private fixture', report)

    def test_local_exclude_alone_blocks_removal(self):
        exclude = self.repo / '.git/info/exclude'
        exclude.parent.mkdir(exist_ok=True)
        exclude.write_text('private-data/\n')
        path = self.task / 'private-data/unknown'
        path.parent.mkdir()
        path.write_text('mine')
        self.assertEqual(self.command(self.task, 'git', 'status', '--porcelain'), '')
        self.assertIn('private-data/unknown', self.remove(1))
        self.assertEqual(path.read_text(), 'mine')

    def test_cache_name_is_not_approval(self):
        cache = self.task / 'node_modules'
        cache.mkdir()
        (cache / 'data').write_text('generated')
        self.remove(1)
        cache.rename(self.base / 'held')
        self.remove(0)
        self.assertFalse(self.task.exists())
        self.command(self.repo, 'git', 'show-ref', '--verify', 'refs/heads/worker')

    def test_dirty_and_unmerged(self):
        (self.task / 'tracked').write_text('edit')
        self.remove(1)
        self.commit(self.task)
        self.remove(1)
        self.assertEqual((self.repo / 'tracked').read_text(), 'original')

    def cache_helper(self):
        spec = importlib.util.spec_from_file_location('cow_cache', WT.with_name('cache.py'))
        cache = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cache)
        return cache

    @unittest.skipUnless(sys.platform == 'darwin', 'APFS clone IDs require macOS')
    def test_plain_copy_is_not_a_clone(self):
        first, second = self.base / 'first', self.base / 'second'
        first.write_bytes(os.urandom(65536))
        second.write_bytes(first.read_bytes())
        with self.assertRaises(ValueError):
            self.cache_helper().verify(first, second)

    def test_cross_volume_refused_before_clone(self):
        # Simulate different device IDs without writing to an external disk.
        cache = self.cache_helper()
        src = self.repo / 'node_modules'
        src.mkdir()
        dst = self.task / 'node_modules'
        original = Path.stat

        def stat(path, *args, **kwargs):
            result = original(path, *args, **kwargs)
            if path == src:
                fields = list(result)
                fields[2] = result.st_dev + 1
                return os.stat_result(fields)
            return result

        with patch.object(cache, 'apfs'), patch.object(Path, 'stat', stat):
            with self.assertRaisesRegex(ValueError, 'different volumes'):
                cache.clone(src, dst, [], None, None, None)
        self.assertFalse(dst.exists())

    def test_seed(self):
        cache = self.repo / 'node_modules'
        cache.mkdir()
        def available():
            return int(self.command(self.repo, 'df', '-Pk', '.').splitlines()[1].split()[3])

        data = os.urandom(16 * 1024 * 1024)
        before = available()
        with (cache / 'payload').open('wb') as output:
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        baseline = before - available()
        print(f'Fresh random write: {baseline} KiB net used')
        profile = 'node@22.1.0+npm@10.0.0+fixture'
        if sys.platform != 'darwin':
            self.command(self.task, 'bash', WT, 'seed', 'npm', '.', profile, self.repo,
                         'unused', code=2)
            self.assertFalse((self.task / 'node_modules').exists())
            return
        seal = self.command(self.repo, 'bash', WT, 'seal', 'npm', '.', profile).strip()
        report = self.command(self.task, 'bash', WT, 'seed', 'npm', '.', profile, self.repo, seal)
        print(report)
        fields = dict(re.findall(r'(df_\w+|logical_bytes)=(-?\d+)', report))
        delta = int(fields['df_used_delta_kib'])
        self.assertEqual(delta, int(fields['df_available_before_kib']) - int(fields['df_available_after_kib']))
        self.assertEqual(int(fields['logical_bytes']), len(data))
        if not 0 <= delta < baseline:
            print('df comparison inconclusive. Do not claim space savings.')
        target = self.task / 'node_modules/payload'
        self.assertEqual(target.read_bytes(), data)
        self.assertFalse(target.samefile(cache / 'payload'))
        target.write_bytes(b'changed')
        self.assertEqual((cache / 'payload').read_bytes(), data)


if __name__ == '__main__':
    unittest.main(verbosity=2)
