import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from src.renamebatch import build_plan, main


class EmptyDirectoryTests(unittest.TestCase):
    def test_plan_is_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(build_plan(Path(tmp), 'trip-'), [])

    def test_main_previews_empty_plan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output = StringIO()
            with redirect_stdout(output):
                code = main([tmp, '--prefix', 'trip-', '--dry-run'])
            self.assertEqual(code, 0)
            self.assertIn('no files matched', output.getvalue())


if __name__ == '__main__':
    unittest.main()
