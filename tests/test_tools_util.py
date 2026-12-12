
from mutagen._tools._util import SignalHandler, split_escape

from tests import TestCase


class Tsplit_escape(TestCase):
    def test_split_escape(self):
        inout = [
            (("", ":"), [""]),
            ((":", ":"), ["", ""]),
            ((":", ":", 0), [":"]),
            ((":b:c:", ":", 0), [":b:c:"]),
            ((":b:c:", ":", 1), ["", "b:c:"]),
            ((":b:c:", ":", 2), ["", "b", "c:"]),
            ((":b:c:", ":", 3), ["", "b", "c", ""]),
            (("a\\:b:c", ":"), ["a:b", "c"]),
            (("a\\\\:b:c", ":"), ["a\\", "b", "c"]),
            (("a\\\\\\:b:c\\:", ":"), ["a\\:b", "c:"]),
            (("\\", ":"), [""]),
            (("\\\\", ":"), ["\\"]),
            (("\\\\a\\b", ":"), ["\\a\\b"]),
        ]

        for inargs, out in inout:
            self.assertEqual(split_escape(*inargs), out)

    def test_types(self):
        parts = split_escape(b"\xff:\xff", b":")
        self.assertEqual(parts, [b"\xff", b"\xff"])
        self.assertTrue(isinstance(parts[0], bytes))

        parts = split_escape(b"", b":")
        self.assertEqual(parts, [b""])
        self.assertTrue(isinstance(parts[0], bytes))

        parts = split_escape(u"a:b", u":")
        self.assertEqual(parts, [u"a", u"b"])
        self.assertTrue(all(isinstance(p, str) for p in parts))

        parts = split_escape(u"", u":")
        self.assertEqual(parts, [u""])
        self.assertTrue(all(isinstance(p, str) for p in parts))

        parts = split_escape(u":", u":")
        self.assertEqual(parts, [u"", u""])
        self.assertTrue(all(isinstance(p, str) for p in parts))


class TSignalHandler(TestCase):

    def test_exception_restores_signal_handling(self):
        handler = SignalHandler()
        with self.assertRaises(OSError):
            with handler.block():
                raise OSError("write failed")
        with self.assertRaises(SystemExit):
            handler._handler(None, None)

    def test_nested_blocks_defer_until_outer_exit(self):
        handler = SignalHandler()
        finished = False
        with self.assertRaises(SystemExit):
            with handler.block():
                with handler.block():
                    handler._handler(None, None)
                finished = True
        self.assertTrue(finished)

    def test_pending_signal_preserves_exception(self):
        handler = SignalHandler()
        with self.assertRaises(OSError):
            with handler.block():
                handler._handler(None, None)
                raise OSError("write failed")
