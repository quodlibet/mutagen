
import io
import os
import struct

from mutagen.smf import SMF, SMFError
from tests import TestCase, DATA_DIR


class TSMF(TestCase):

    def setUp(self):
        self.audio = SMF(os.path.join(DATA_DIR, "sample.mid"))

    def test_length(self):
        self.failUnlessAlmostEqual(self.audio.info.length, 127.997, 2)

    def test_not_my_file(self):
        self.failUnlessRaises(
            SMFError, SMF, os.path.join(DATA_DIR, "empty.ogg"))

    def test_truncated_track_event(self):
        def make(track):
            return io.BytesIO(
                b"MThd" + struct.pack(">I", 6) + struct.pack(">HHH", 0, 1, 480)
                + b"MTrk" + struct.pack(">I", len(track)) + track
            )

        # delta time with no event, and a meta event with no meta type
        for track in (b"\x00", b"\x00\xff"):
            self.failUnlessRaises(SMFError, SMF, fileobj=make(track))

    def test_zero_division(self):
        track = b"\x00\xff\x2f\x00"
        fileobj = io.BytesIO(
            b"MThd" + struct.pack(">I", 6) + struct.pack(">HHH", 0, 1, 0)
            + b"MTrk" + struct.pack(">I", len(track)) + track
        )
        self.failUnlessRaises(SMFError, SMF, fileobj=fileobj)

    def test_no_track_chunk(self):
        # no MTrk chunk at all, and a non-MTrk chunk in its place
        for ntracks, chunks in (
                (0, b""),
                (1, b"XXXX" + struct.pack(">I", 4) + b"abcd")):
            fileobj = io.BytesIO(
                b"MThd" + struct.pack(">I", 6)
                + struct.pack(">HHH", 0, ntracks, 480) + chunks
            )
            self.failUnlessRaises(SMFError, SMF, fileobj=fileobj)

    def test_pprint(self):
        self.audio.pprint()
        self.audio.info.pprint()

    def test_mime(self):
        self.assertTrue("audio/x-midi" in self.audio.mime)
        self.assertTrue("audio/midi" in self.audio.mime)
