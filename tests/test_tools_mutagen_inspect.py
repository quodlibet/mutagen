
import os
import glob

from tests import DATA_DIR
from tests.test_tools import _TTools


class TMutagenInspect(_TTools):

    TOOL_NAME = u"mutagen-inspect"

    def test_compatibility_flags_leave_filenames_untouched(self):
        first = os.path.join(DATA_DIR, "silence-44-s.mp3")
        second = os.path.join(DATA_DIR, "silence-44-s.flac")
        expected = self.call2(first, second)
        self.assertEqual(expected[0], 0)
        self.assertEqual(expected[2], "")
        for option in ("--no-flac", "--no-mp3", "--no-apev2"):
            for args in ((option, first, second), (first, option, second)):
                with self.subTest(args=args):
                    self.assertEqual(self.call2(*args), expected)

    def test_basic(self):
        base = os.path.join('tests', 'data')
        self.paths = glob.glob(os.path.join(base, "empty*"))
        self.paths += glob.glob(os.path.join(base, "silence-*"))

        for path in self.paths:
            res, out = self.call(path)
            self.failIf(res)
            self.failUnless(out.strip())
            self.failIf("Unknown file type" in out)
            self.failIf("Errno" in out)
