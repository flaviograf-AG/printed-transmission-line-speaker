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


def test_line_in_pads_lie_under_the_jack_and_one_is_near_a_hole():
    """the jack's five solder pads (measured on the drawing) sit under its box, and the sleeve's front pad lies inside
    the hole keep-out, where the box check excuses everything: that is why the build checks the pads one by one"""
    jack = next(p for p in b.PARTS if p[0] == 'line-in jack')
    assert len(b.PADS) == 5
    for name, u, v, hu, hv in b.PADS:
        assert name.startswith('line-in jack') and jack[1] <= u - hu < u + hu <= jack[2] and jack[3] <= v - hv < v + hv <= jack[4], name
    near = min(((u - hx) ** 2 + (v - hy) ** 2) ** 0.5 - max(hu, hv) for _, u, v, hu, hv in b.PADS for hx, hy in b.HOLES)
    assert near < 5.0


def test_button_port_plug_reachable_from_above():
    """the external buttons port (datasheet 6.4: Play/Pause, VOL-, VOL+, the same as S1-S3) is the way round
    buttons that are hard to press with the board in place: its plug needs room from above"""
    conn = next(p for p in b.PARTS if p[0] == 'BUTTONS connector')
    zone = next(a for a in b.ACCESS if a[0] == 'BUTTONS plug, from above')
    assert zone[1:5] == conn[1:5] and zone[5] == conn[6] and zone[6] > zone[5]
