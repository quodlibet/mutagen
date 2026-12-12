
import os
from unittest.mock import patch

from tests.test_tools import _TTools


class TMutagenPony(_TTools):

    TOOL_NAME = u"mutagen-pony"

    def test_basic(self):
        base = os.path.join('tests', 'data')
        res, out = self.call(base)
        self.failIf(res)
        self.failUnless("Report for %s" % base in out)

    def test_report_with_different_exception_types(self):
        errors = [ValueError("bad tag"), OSError("cannot read"),
                  ValueError("another bad tag")]
        entries = [("music", [], ["a.mp3", "b.mp3", "c.mp3"])]
        with patch("mutagen._tools.mutagen_pony.os.walk",
                   return_value=entries), patch("mutagen.mp3.MP3",
                                                side_effect=errors):
            res, out = self.call("music")

        self.assertEqual(res, 0)
        self.assertIn("Loaded 0/3 files (0%)", out)
        self.assertIn("OSError             \t1", out)
        self.assertIn("ValueError          \t2", out)
        self.assertLess(out.index("OSError "), out.index("ValueError "))
        for name in ("a.mp3", "b.mp3", "c.mp3"):
            self.assertIn("Reading %s:" % os.path.join("music", name), out)
