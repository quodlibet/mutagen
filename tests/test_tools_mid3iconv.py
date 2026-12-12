
import os
from pathlib import Path
from unittest.mock import patch

from mutagen.id3 import ID3, MakeID3v1, ParseID3v1, TIT2

from tests.test_tools import _TTools
from tests import DATA_DIR, get_temp_copy


AMBIGUOUS = b"\xc3\xae\xc3\xa5\xc3\xb4\xc3\xb2 \xc3\xa0\xc3\xa9\xc3\xa7\xc3" \
            b"\xa5\xc3\xa3 \xc3\xb9\xc3\xac \xc3\xab\xc3\xa5\xc3\xa5\xc3\xb8" \
            b"\xc3\xba"
CODECS = ["utf8", "latin-1", "Windows-1255", "gbk"]


class TMid3Iconv(_TTools):

    TOOL_NAME = u"mid3iconv"

    def setUp(self):
        super(TMid3Iconv, self).setUp()
        self.filename = get_temp_copy(
            os.path.join(DATA_DIR, 'silence-44-s.mp3'))

    def tearDown(self):
        super(TMid3Iconv, self).tearDown()
        os.unlink(self.filename)

    def test_noop(self):
        res, out = self.call()
        self.failIf(res)
        self.failUnless("Usage:" in out)

    def test_debug(self):
        res, out = self.call("-d", "-p", self.filename)
        self.failIf(res)
        self.assertFalse("b'" in out)
        self.failUnless("TCON=Silence" in out)

    def test_quiet(self):
        res, out = self.call("-q", self.filename)
        self.failIf(res)
        self.failIf(out)

    def test_test_data(self):
        results = set()
        for codec in CODECS:
            results.add(AMBIGUOUS.decode(codec))
        self.failUnlessEqual(len(results), len(CODECS))

    def test_conv_basic(self):
        from mutagen.id3 import TALB

        for codec in CODECS:
            f = ID3(self.filename)
            f.add(TALB(text=[AMBIGUOUS.decode("latin-1")], encoding=0))
            f.save()
            res, out = self.call(
                "-d", "-e", str(codec), self.filename)
            f = ID3(self.filename)
            self.failUnlessEqual(f["TALB"].encoding, 1)
            self.failUnlessEqual(f["TALB"].text[0], AMBIGUOUS.decode(codec))

    def test_comm(self):
        from mutagen.id3 import COMM

        for codec in CODECS:
            f = ID3(self.filename)
            frame = COMM(desc="", lang="eng", encoding=0,
                         text=[AMBIGUOUS.decode("latin-1")])
            f.add(frame)
            f.save()
            res, out = self.call(
                "-d", "-e", str(codec), self.filename)
            f = ID3(self.filename)
            new_frame = f[frame.HashKey]
            self.failUnlessEqual(new_frame.encoding, 1)
            self.failUnlessEqual(new_frame.text[0], AMBIGUOUS.decode(codec))

    def test_remove_v1(self):
        res, out = self.call("--remove-v1", self.filename)

        with open(self.filename, "rb") as h:
            h.seek(-128, 2)
            data = h.read()
            self.failUnlessEqual(len(data), 128)
            self.failIf(ParseID3v1(data))

    def _write_distinct_tag_versions(self):
        modern = ID3()
        modern.add(TIT2(encoding=3, text=["Modern title"]))
        modern.save(self.filename, v1=0)
        legacy = ID3()
        legacy.add(TIT2(encoding=0, text=["Legacy title"]))
        with open(self.filename, "ab") as handle:
            handle.write(MakeID3v1(legacy))

    def test_force_v1_dry_run_matches_write(self):
        self._write_distinct_tag_versions()
        path = Path(self.filename)
        before = path.read_bytes()
        audio = before[ID3(self.filename, load_v1=False).size:-128]
        options = ("--force-v1", "--debug", "--encoding", "latin-1")
        preview_status, preview = self.call(*options, "--dry-run", self.filename)
        self.assertEqual(path.read_bytes(), before)

        status, output = self.call(*options, self.filename)
        self.assertEqual((preview_status, status), (0, 0))
        self.assertIn("TIT2=Legacy title", output)
        self.assertEqual(preview, output)
        tags = ID3(self.filename, load_v1=False)
        self.assertEqual(tags["TIT2"].text, ["Legacy title"])
        self.assertEqual(path.read_bytes()[-128:-125], b"TAG")
        self.assertEqual(path.read_bytes()[tags.size:-128], audio)

    def test_force_v1_with_remove_v1(self):
        self._write_distinct_tag_versions()

        status, _ = self.call("--force-v1", "--remove-v1", self.filename)
        self.assertEqual(status, 0)
        tags = ID3(self.filename, load_v1=False)
        self.assertEqual(tags["TIT2"].text, ["Legacy title"])
        self.assertIsNone(ParseID3v1(Path(self.filename).read_bytes()[-128:]))

    def test_force_v1_save_failure_preserves_tags(self):
        self._write_distinct_tag_versions()
        path = Path(self.filename)
        before = path.read_bytes()
        with patch.object(ID3, "save", side_effect=OSError("save failed")):
            with self.assertRaisesRegex(OSError, "save failed"):
                self.call("--force-v1", self.filename)
        self.assertEqual(path.read_bytes(), before)

    def test_force_v1_without_v1_uses_v2(self):
        modern = ID3()
        modern.add(TIT2(encoding=3, text=["Modern title"]))
        modern.save(self.filename, v1=0)

        status, output = self.call("--force-v1", "--debug", self.filename)
        self.assertEqual(status, 0)
        self.assertIn("TIT2=Modern title", output)
