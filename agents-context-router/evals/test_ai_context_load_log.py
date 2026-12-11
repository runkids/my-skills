"""Opt-in AI_CONTEXT_LOG: one JSON line per requested topic, never at the cost of output."""
import copy
import json
import test_ai_context_mounts as mounts
from fixture_helpers import run_router


class LoadLogTests(mounts.MountFixture):
    def run_logged(self, log, *args):
        return run_router(mounts.SCRIPT, *args, overrides={
            'AI_CONTEXT_ROOT': str(self.root),
            'AI_CONTEXT_CONFIG': str(self.root / 'wiki/ai-context.json'),
            'AI_CONTEXT_LOG': str(log)})

    def records(self, log):
        return [json.loads(line) for line in log.read_text(encoding='utf-8').splitlines()]

    def test_unset_and_empty_change_nothing(self):
        plain = self.cli('guide')
        result = self.run_logged('', 'guide')
        self.assertEqual((result.returncode, result.stderr, result.stdout),
                         (plain.returncode, plain.stderr, plain.stdout))

    def test_local_and_mounted_topics(self):
        self.write('wiki/guide.md', '# Guide\nLocal 中文.\n')
        plain = self.cli('guide')
        log = self.parent / 'logs' / 'loads.jsonl'
        log.parent.mkdir()
        logged = self.run_logged(log, 'guide', 'kb/guide')
        self.assertEqual((logged.returncode, logged.stderr), (0, ''))
        self.assertEqual(logged.stdout, plain.stdout.rstrip('\n') + '\n\n' + self.cli('kb/guide').stdout)
        self.run_logged(log, 'guide')
        rows = self.records(log)
        self.assertEqual([row['topic'] for row in rows], ['guide', 'kb/guide', 'guide'])
        for row in rows:
            self.assertEqual(set(row), {'time', 'root', 'topic', 'bytes'})
            self.assertEqual(row['root'], str(self.root))
            self.assertRegex(row['time'], r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$')
        self.assertEqual(rows[0]['bytes'], len(plain.stdout.rstrip('\n').encode()))
        self.assertEqual(rows[1]['bytes'], len(self.cli('kb/guide').stdout.rstrip('\n').encode()))
        relative = run_router(mounts.SCRIPT, 'guide', overrides={
            'AI_CONTEXT_ROOT': str(self.root),
            'AI_CONTEXT_CONFIG': str(self.root / 'wiki/ai-context.json'),
            'AI_CONTEXT_LOG': 'rel.jsonl'}, cwd=self.parent)
        self.assertEqual(relative.returncode, 0)
        self.assertEqual(self.records(self.parent / 'rel.jsonl')[0]['topic'], 'guide')

    def test_dedupe_records_zero(self):
        self.cfg['topics']['second'] = copy.deepcopy(self.cfg['topics']['guide'])
        self.save_configs()
        log = self.parent / 'loads.jsonl'
        self.run_logged(log, '--dedupe', 'guide', 'second')
        first, second = self.records(log)
        self.assertGreater(first['bytes'], 0)
        self.assertEqual((second['topic'], second['bytes']), ('second', 0))

    def test_failed_request_and_other_commands_write_nothing(self):
        log = self.parent / 'loads.jsonl'
        self.cfg['topics']['late'] = {'description': 'late', 'sources': [{'path': 'wiki/missing.md'}]}
        self.save_configs()
        for args in [('guide', 'missing'), ('guide', 'late'), ('list',), ('check',), ('--version',)]:
            self.run_logged(log, *args)
            self.assertFalse(log.exists(), args)

    def test_unwritable_path_still_prints(self):
        plain = self.cli('guide')
        result = self.run_logged(self.parent, 'guide')
        self.assertEqual((result.returncode, result.stdout), (0, plain.stdout))
        self.assertEqual(len(result.stderr.splitlines()), 1)
        self.assertIn('AI_CONTEXT_LOG', result.stderr)
        result = self.run_logged(self.parent / 'missing' / 'loads.jsonl', 'guide')
        self.assertEqual((result.returncode, result.stdout), (0, plain.stdout))
        self.assertEqual(len(result.stderr.splitlines()), 1)


if __name__ == '__main__':
    mounts.unittest.main()
