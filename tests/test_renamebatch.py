import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

from src.renamebatch import (
    RenameBatchError,
    apply_plan,
    build_plan,
    main,
    render_plan,
)


class RenamePlanTests(unittest.TestCase):
    def test_build_plan_sorts_and_preserves_suffixes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'b.jpg').write_text('b', encoding='utf-8')
            (root / 'a.jpg').write_text('a', encoding='utf-8')
            plan = build_plan(root, 'trip-', start=1, digits=3)
            self.assertEqual(
                [item.target.name for item in plan],
                ['trip-001.jpg', 'trip-002.jpg'],
            )
            self.assertEqual(
                [item.source.name for item in plan],
                ['a.jpg', 'b.jpg'],
            )

    def test_build_plan_rejects_existing_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.jpg').write_text('a', encoding='utf-8')
            (root / 'trip-001.jpg').write_text('taken', encoding='utf-8')
            with self.assertRaises(RenameBatchError):
                build_plan(root, 'trip-', start=1, digits=3)

    def test_build_plan_rejects_missing_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / 'missing'
            with self.assertRaises(RenameBatchError):
                build_plan(missing, 'trip-')

    def test_dry_run_keeps_files_in_place(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'a.jpg'
            source.write_text('a', encoding='utf-8')
            plan = build_plan(root, 'trip-', digits=2)
            apply_plan(plan, dry_run=True)
            self.assertTrue(source.exists())
            self.assertFalse((root / 'trip-01.jpg').exists())

    def test_apply_plan_renames_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'a.jpg'
            source.write_text('a', encoding='utf-8')
            plan = build_plan(root, 'trip-', digits=2)
            completed = apply_plan(plan)
            self.assertEqual(len(completed), 1)
            self.assertFalse(source.exists())
            self.assertTrue((root / 'trip-01.jpg').exists())

    def test_render_plan_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.jpg').write_text('a', encoding='utf-8')
            plan = build_plan(root, 'trip-', digits=2)
            payload = json.loads(render_plan(plan, as_json=True))
            self.assertEqual(payload[0]['target'], str(root / 'trip-01.jpg'))

    def test_main_dry_run_prints_preview(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'a.jpg'
            source.write_text('a', encoding='utf-8')
            output = StringIO()
            errors = StringIO()
            with redirect_stdout(output), redirect_stderr(errors):
                code = main([str(root), '--prefix', 'trip-', '--dry-run'])
            self.assertEqual(code, 0)
            self.assertIn('trip-001.jpg', output.getvalue())
            self.assertEqual(errors.getvalue(), '')
            self.assertTrue(source.exists())


if __name__ == '__main__':
    unittest.main()
