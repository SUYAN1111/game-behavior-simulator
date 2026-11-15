"""Disk end-to-end reproducibility and failure isolation checks."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from game_behavior_simulator.storage import generate, PairedWriter, file_hash
from game_behavior_simulator.validation import validate


class BatchTests(unittest.TestCase):
    """Check real files, corruption rejection, interruption and old-batch protection."""

    def test_reproducibility_independent_reread_and_protection(self):
        with tempfile.TemporaryDirectory() as output:
            result = generate(50, 101, '2026-11-02', 'first', output)
            generate(50, 101, '2026-11-02', 'repeat', output)
            generate(50, 202, '2026-11-02', 'different', output)
            first = Path(output)/'first'
            repeat = Path(output)/'repeat'
            self.assertEqual(file_hash(first/'events.jsonl'), file_hash(repeat/'events.jsonl'))
            self.assertNotEqual(file_hash(first/'events.jsonl'), file_hash(Path(output)/'different/events.jsonl'))
            self.assertEqual(validate(first)['events'], result['events'])
            before = file_hash(first/'events.jsonl')
            with self.assertRaises(FileExistsError):
                generate(50, 101, '2026-11-02', 'first', output)
            self.assertEqual(before, file_hash(first/'events.jsonl'))
            with self.assertRaises(ValueError):
                validate(first, formal=True)
            with (first/'raw_events.csv').open('a', encoding='utf-8') as file:
                file.write('corrupt\n')
            with self.assertRaises(ValueError):
                validate(first)

    def test_write_failure_and_retry(self):
        with tempfile.TemporaryDirectory() as output:
            with patch.object(PairedWriter, 'write', side_effect=OSError('injected disk failure')):
                with self.assertRaises(OSError):
                    generate(2, 101, '2026-11-02', 'failed', output)
            self.assertFalse((Path(output)/'failed').exists())
            failure = json.loads((Path(output)/'.failed.staging/failure.json').read_text('utf-8'))
            self.assertEqual(failure['error_type'], 'OSError')
            self.assertEqual(generate(2, 101, '2026-11-02', 'retry', output)['status'], 'passed')

    def test_interruption(self):
        with tempfile.TemporaryDirectory() as output:
            with patch.object(PairedWriter, 'write', side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    generate(2, 101, '2026-11-02', 'interrupted', output)
            self.assertFalse((Path(output)/'interrupted').exists())
            self.assertTrue((Path(output)/'.interrupted.staging/failure.json').is_file())

    def test_concurrent_same_id_publishes_once(self):
        with tempfile.TemporaryDirectory() as output:
            def attempt():
                try:
                    return generate(2, 101, '2026-11-02', 'shared', output)['status']
                except FileExistsError:
                    return 'conflict'
            with ThreadPoolExecutor(max_workers=2) as executor:
                outcomes = list(executor.map(lambda index: attempt(), range(2)))
            self.assertEqual(sorted(outcomes), ['conflict', 'passed'])
            self.assertEqual(validate(Path(output)/'shared')['roles'], 2)


if __name__ == '__main__':
    unittest.main()
