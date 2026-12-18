"""TinySine TSA7802B (2 x 50 W Bluetooth DSP amplifier): the board as boxes, for the bay check in build_tl_v2.py and for
analysis/wifi_fit.py. Plain Python, no Blender.

Source: TinySine's datasheet, page 10 (top view, to scale). Measured on the drawing rendered at 4x: the four holes lie
95.0 x 65.0 mm apart, 12.77 px/mm both ways. No 3D model of this board is published (TinySine's product page,
Audiophonics and a web search, 2026-12-18), so the heights are estimates, made generous: the published size is
105 x 75 x 22 mm, so the tallest boxes reach 22 - 1.6 = 20.4 mm above the top face, and a little more. Check them on the
real board against the room the build reports (board / spare_above_mm).

Frame: u across the board (+u towards the speaker terminals), v front to back (+v towards the power sockets), w up from
the board's top face. Boxes are (name, u0, u1, v0, v1, w0, w1) in mm; w below -1.6 is under the board (leads, solder).
"""

T = 1.6                                   # board thickness
SIZE = (105.0, 75.0)                      # u, v
HOLES = [(-47.5, -32.5), (-47.5, 32.5), (47.5, -32.5), (47.5, 32.5)]   # M3, 95 x 65 apart

PARTS = [('board', -52.5, 52.5, -37.5, 37.5, -1.6, 0.0), ('solder side', -52.5, 52.5, -37.5, 37.5, -3.0, -1.6),
         ('small parts', -52.0, 52.0, -37.0, 37.0, 0.0, 3.5),
         ('line-in jack', -55.5, -40.5, 21.5, 29.5, -3.0, 7.0), ('LED connector', -43.5, -35.5, 30.5, 38.0, -3.0, 6.5),
         ('power terminal', -35.0, -24.0, 27.0, 38.0, -4.5, 10.5), ('power jack', -22.5, -10.5, 23.5, 38.5, -4.5, 11.5),
         ('regulator', -20.0, -5.0, 13.0, 25.0, 0.0, 6.0), ('thermistor and small parts', -12.0, 8.0, 22.5, 30.0, -3.0, 10.0),
         ('capacitors rear', 10.0, 44.5, 26.5, 37.5, -3.5, 20.5), ('capacitors front', 10.0, 44.5, -37.5, -26.5, -3.5, 20.5),
         ('heatsink', -0.5, 29.5, -15.0, 15.0, 0.0, 20.5), ('output inductors', 32.5, 43.0, -16.5, 16.0, -3.0, 9.0),
         ('speaker terminals', 41.5, 53.5, -16.5, 16.0, -4.5, 10.5), ('Bluetooth module', -51.5, -21.5, -15.0, 15.0, -3.0, 11.0),
         ('buttons', -46.0, -20.5, -24.5, -18.5, 0.0, 7.0), ('BUTTONS connector', -44.5, -31.0, -37.5, -29.0, -3.5, 7.0),
         ('POT connector', -31.0, -12.5, -37.5, -29.0, -3.5, 7.0), ('USBi header', -11.5, 9.5, -37.5, -27.5, -3.5, 9.0),
         ('pin headers', -19.5, -5.5, -25.0, -20.5, -3.0, 8.5), ('jumpers', 5.0, 18.5, -25.0, -18.0, -3.0, 8.5)]

OVERHANG = {'line-in jack': 3.0, 'speaker terminals': 1.0, 'power jack': 1.0, 'LED connector': 0.5, 'power terminal': 0.5}   # mm past the edge

# room that must stay free, to plug in and to press: the plugs and wires come in from outside, a finger and the
# programmer's plug from above
ACCESS = [('power plug, from behind', -23.0, -10.0, 38.5, 68.5, 0.0, 13.0), ('power terminal wires, from behind', -35.0, -24.0, 38.0, 68.0, 0.0, 10.5),
          ('line-in plug, from the left', -85.5, -55.5, 21.5, 29.5, 0.0, 8.0), ('speaker wires, from the right', 53.5, 83.5, -16.5, 16.0, 0.0, 10.5),
          ('buttons, from above', -46.0, -20.5, -24.5, -18.5, 7.0, 37.0), ('USBi plug, from above', -11.5, 9.5, -37.5, -27.5, 9.0, 39.0),
          ('POT plug, from above', -31.0, -12.5, -37.5, -29.0, 7.0, 20.0), ('BUTTONS plug, from above', -44.5, -31.0, -37.5, -29.0, 7.0, 20.0)]

# the line-in jack's solder pads under the board, measured on the drawing (page 10 at 4x, the middle of each oval pad;
# the rear-left hole measured within 0.15 mm of HOLES). Pads 2.4 x 1.6: (name, u, v, half u, half v). The sleeve's front
# pad lies 5.3 mm from the rear-left hole, inside its keep-out, so the build checks each pad against the posts.
PADS = [('line-in jack, sleeve front', -50.2, 27.8, 1.2, 0.8), ('line-in jack, sleeve rear', -41.8, 26.9, 1.2, 0.8),
        ('line-in jack, ring 2', -50.2, 22.35, 1.2, 0.8), ('line-in jack, ring 1', -47.3, 22.35, 1.2, 0.8),
        ('line-in jack, tip', -43.25, 22.35, 1.2, 0.8)]

# its place in the bay (speaker frame: X = u - U0, Y = Y + v): the middle of the room found on 2026-12-18, centre X -16
# to -8 and Y 232 to 246 all clear. Centred at X 0 the power plug would hit the inner left arch's rear post.
U0 = 12.0
Y = 239.0
