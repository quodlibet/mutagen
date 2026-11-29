from io import BytesIO

import pytest

from mutagen.id3 import CHAP, CTOC, EQU2, ID3, RVA2, SIGN, TDEN, TIT2


def _make_frames():
    return [
        TIT2(encoding=0, text=["title"]),
        RVA2(desc="track", channel=1, gain=-3.5, peak=0.5),
        RVA2(desc="album", channel=1, gain=-2.0, peak=0.5),
        EQU2(method=1, desc="track", adjustments=[(100.0, 1.0)]),
        EQU2(method=1, desc="album", adjustments=[(200.0, 2.0)]),
        SIGN(group=1, sig=b"signature"),
        TDEN(encoding=0, text=["2026"]),
    ]


@pytest.mark.parametrize("location", ["tag", "chapter", "toc"])
@pytest.mark.parametrize("roundtrip", [False, True])
def test_v23_removes_all_v24_frame_keys(location, roundtrip):
    tags = ID3()
    frames = _make_frames()
    if location == "tag":
        for frame in frames:
            tags.add(frame)
    elif location == "chapter":
        tags.add(CHAP(element_id="chapter", start_time=0, end_time=1000,
                      start_offset=0, end_offset=0, sub_frames=frames))
    else:
        tags.add(CTOC(element_id="toc", flags=3, child_element_ids=[],
                      sub_frames=frames))

    tags.update_to_v23()
    if roundtrip:
        stream = BytesIO()
        tags.save(stream, v2_version=3)
        stream.seek(0)
        tags = ID3(stream, translate=False)
        assert tags.version == (2, 3, 0)

    if location == "chapter":
        converted = tags["CHAP:chapter"].sub_frames
    elif location == "toc":
        converted = tags["CTOC:toc"].sub_frames
    else:
        converted = tags
    assert sorted(converted.keys()) == ["TIT2"]
    assert converted["TIT2"].text == ["title"]
    tags.update_to_v23()
    assert sorted(converted.keys()) == ["TIT2"]


def test_v24_conversion_keeps_v24_frames():
    tags = ID3()
    for frame in _make_frames():
        tags.add(frame)
    original_keys = sorted(tags.keys())
    tags.update_to_v24()
    assert sorted(tags.keys()) == original_keys
