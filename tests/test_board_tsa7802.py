"""The TSA7802B as data (board_tsa7802.py): checked against TinySine's datasheet (p. 10: 105 x 75 mm, holes 95 x 65, height 22)."""
import board_tsa7802 as b


def test_holes_95_by_65_round_the_centre():
    us = sorted({u for u, _ in b.HOLES}); vs = sorted({v for _, v in b.HOLES})
    assert (us[1] - us[0], vs[1] - vs[0]) == (95.0, 65.0) and sum(us) == 0.0 and sum(vs) == 0.0 and len(b.HOLES) == 4


def test_parts_on_the_board():
    """every box within the outline, except the parts known to stand out past its edge"""
    hu, hv = b.SIZE[0] / 2, b.SIZE[1] / 2
    for n, u0, u1, v0, v1, w0, w1 in b.PARTS:
        o = b.OVERHANG.get(n, 0.0)
        assert -hu - o <= u0 < u1 <= hu + o and -hv - o <= v0 < v1 <= hv + o and w0 < w1, n


def test_heights_cover_the_published_size():
    """22 mm overall: the tallest boxes reach 22 - 1.6 above the top face, so nothing of the real board can be taller"""
    assert max(p[6] for p in b.PARTS) >= 22.0 - b.T


def test_each_access_zone_reaches_out_from_the_board():
    """plugs and wires come in from outside the board's edge; buttons and sockets from above their parts"""
    hu, hv = b.SIZE[0] / 2, b.SIZE[1] / 2
    for n, u0, u1, v0, v1, w0, w1 in b.ACCESS:
        assert u1 > hu + 20 or u0 < -hu - 20 or v1 > hv + 20 or v0 < -hv - 20 or w0 > 0.0, n


def test_place_in_the_bay():
    """the middle of the room found on 2026-12-18 (centre X -16 to -8, Y 232 to 246)"""
    assert (b.U0, b.Y) == (12.0, 239.0)
