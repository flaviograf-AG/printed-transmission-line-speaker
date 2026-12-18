"""build_tl_v2.py - transmission line enclosure, version 2 (head, body, rear cap).

Run headless, from the project folder:
  "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python build_tl_v2.py

Writes tl_v2.blend and tl_v2_report.json next to this script. Never opens an existing .blend.
Design: docs/design-decisions.md.

Units are millimetres. X = width, Y = depth (front is -Y), Z = up, body floor at Z = 0.

Prior art checked: the earlier scripts of this project, not published (piecewise booleans on separate objects, voxel
remesh - rejected, they blocked the air path and let coordinates drift; their lessons are applied:
one script, one coordinate system, hollow from the first operation, audit the air path);
Blender's Solidify modifier (rejected: touching runs would get overlapping walls); Blender boolean
solvers (used: MANIFOLD, fallback EXACT). No maintained parametric transmission-line enclosure
generator was found, so the geometry is written here.

How it is built
  Head      : one closed wall profile in (y, r), revolved about the driver axis; radii are clipped
              towards the body so the bulb follows run 3 with a 1 mm gap. Cage, ribs: unions. Behind the
              flare the profile runs down a 45-degree cone, so that space is solid (see BACK_FILL).
  Body, cap : (union of outer sweeps) minus (one air sweep). Cross-sections are superellipses,
              |x/a|^n + |h/b|^n = 1. Straight runs slide the section; bends rotate it about the tip
              of the wall between two runs (tip radius R0), so a hairpin never self-intersects.
"""
import bpy, bmesh, sys, os, json, math, bisect
import numpy as np
from math import pi, sin, cos, sqrt, gamma, copysign, radians, hypot, atan2
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ornament                                            # noqa: E402  (the engraved pattern)
import es_profile as es                                    # noqa: E402  (the waveguide's curve, 2026-12-17)
import board_tsa7802 as amp                                # noqa: E402  (the amplifier board, TSA7802B, 2026-12-18)

# ============================== parameters ==============================
WALL, FLOOR = 6.0, 8.0
# waveguide (decided 2026-12-17): one ES curve, from the top edge of the driver's frame along the cone's own line and slope, landing
# flat at the petal tips. Its formula and the driver's numbers are in es_profile.py. From r 75 to the seam at r 95 it is a separate
# ring (TL2_Ring) that hides the driver's screws; the head carries it from the seam outwards. The seat does not move.
YM = -187.0                      # mouth plane of the line (unchanged; since 2026-12-17 the flower's tips lie about 25 mm behind it)
# petal rim (2026-12-13): the round edge sent its echo back all at once, a hole near 2.3 kHz straight in front. Four petals on the
# diagonals spread the edge's distance from the driver over 80 mm, and the edge is bent back so that the sound leaves it gently
# (docs/calculations.md, "The waveguide"). The ES curve is unchanged up to RIM_BEND_W inside the outline.
RIM_LO, RIM_HI = 160.0, 240.0    # outline: radius in the gaps (up, down, left, right) and at the tips of the petals
RIM_BEND_W, RIM_BEND_R = 45.0, 50.0   # width of the bent edge, square to the outline, and its radius
RIM_T, RIM_SLOPE = 5.0, 2.0      # thickness of the edge along Y; from there the back falls away this steeply (63 degrees)
# driver seat, from the SICA Z004102 datasheet drawing: flange Ø175; 6.5 mm from the driver's front to the back
# of its flange; cut-out Ø143, basket Ø142; 8 holes Ø5.5 on Ø164.2 in four pairs, 30 deg apart within a pair,
# 60 deg between pairs (traced on the drawing 2026-12-07)
RB = 87.5                        # bore radius of the round line
FLANGE_DEPTH = 6.5               # recess depth = driver front to back of flange, so the driver's front is flush
RECESS_R = es.LEDGE_R0           # Ø176: 0.5 mm clearance on the Ø175 flange
# the driver's front, flush with the recess edge (2026-12-07). Since 2026-12-17 the head's surface ends at the seam (es.R_SEAM):
# a wall goes back from the curve to a flat ledge at the driver's front, and the ring rests on the ledge and the flange.
RECESS_FRONT = es.DRIVER_FRONT_Y
Y_SEAT = RECESS_FRONT + FLANGE_DEPTH   # seat face: the back of the flange rests here
OPEN_R = 72.0                    # Ø144 opening for the Ø142 basket
# behind the seat face the ring opens into the bulb along a round (2026-12-08: free air flow towards
# the back of the driver, while the ring stays thick enough to hold it rigidly): an arc of SEAT_ROUND_R from the seat face's
# inner edge out to 45 degrees (the head prints mouth-up, so 45 is the most the inside may overhang), a straight
# 45-degree run, and a small concave round into the bulb's first knot. The arc was the largest opening that kept
# HOLE_WALL_MIN round the first (M8-outer) inserts; with the M6-outer inserts of 2026-12-08 it leaves about 3.1 mm.
# It replaces a 12 mm cylinder at Ø144 and a 43-degree chamfer.
SEAT_ROUND_R = 30.0
SEAT_OUT_R = 102.0
HOLE_PCR = es.HOLE_PCR
# blind holes for self-tapping threaded inserts, M4 inside and M6 outside, for M4 screws (2026-12-08; SICA's 2023 sheet gives the driver's
# holes as Ø4.2, which an M5 screw does not pass). Hole Ø5.0: the 5 mm drill, the standard tap drill for M6 x 1.0.
# Replaces M5/M8 x 1.25 inserts in Ø7.3 holes (2026-12-07). At least 10 deep; 14 leaves room below the insert.
# Printed holes come out a little small: test-print the seat and set one insert before printing the head.
INSERT_OD, HOLE_R, HOLE_DEPTH, HOLE_CHAMFER, HOLE_WALL_MIN = 6.0, 2.5, 14.0, 0.5, 2.0
HOLE_AZ = (30.0, 60.0, 120.0, 150.0, 210.0, 240.0, 300.0, 330.0)   # deg from "towards body": 60 deg gaps centred
# seat groove (2026-12-17): the silicone bead goes into a groove in the seat face between the opening and the insert holes,
# so the flange lands on plastic and the driver's front stays exactly at RECESS_FRONT (docs/sealing.md, section 3)
SEAT_BEAD_D = 1.5                # the bead, as applied
SEAT_GROOVE_W, SEAT_GROOVE_DEPTH = 2.5, 1.0     # holds 1.4 times the bead
SEAT_GROOVE_REPORT = {}
# bulb: inner radius knots (y, r), from the measured area profile of the old model
BULB = [(-87.5, 87.5), (-78.0, 90.6), (-59.5, 101.4), (-40.9, 116.9), (-22.4, 134.0), (-3.8, 148.6),
        (14.7, 157.4), (33.3, 159.1), (51.8, 156.4), (70.4, 150.6), (88.9, 142.5), (107.5, 132.4),
        (126.0, 121.7), (144.6, 111.0), (163.1, 101.6), (178.0, 93.5), (190.0, 88.3), (196.0, 87.5), (206.0, 87.5)]
Y_CLIP0 = -88.0                  # clearance towards the body applies behind this y
# rear joint
# GASKET: the gap between the cap's face and the head's and body's faces. 0.2 since 2026-12-08 (liquid gasket
# in a groove): Henkel's liquid-gasketing design guide allows a flange gap of at most 0.3 mm for RTV silicone.
JOINT_Y, GASKET = 205.0, 0.2
YJ = JOINT_Y - GASKET / 2        # rear faces of head and body
YJC = JOINT_Y + GASKET / 2       # front face of the cap flange
COLLAR_R, COLLAR_Y0 = 114.0, 195.0
FLANGE_T = 8.0
GAP = 1.0                        # air between head and body
D_AX = 2 * (RB + WALL) + GAP     # 188: distance between head axis and run 3 axis
# cage. Version 3 (2026-12-12): 25 mm deeper (point at Y 95, was 70) and its hooks on the widest hoop instead of the middle
# one, so it takes about three times the rockwool. The open ring between wool and wall stays wider than the mouth. The ribs
# reach to Y 192 because their lower edge may lean 45 degrees at most in print.
Y_CAGE_BASE, Y_APEX, Y_RIB_ANCHOR = -38.0, 95.0, 192.0
RIB_T, BAR_T, HOOP_FR = 3.0, 2.5, (0.26, 0.51, 0.76)
# cage hooks, with a hole for nylon thread since 2026-12-10: each arrowhead now carries a diamond eye, so it grew from 7 x 10.5 x 2 mm to 10.8 x 16 x 2.4 mm.
HOOK_T, HOOK_EYE, HOOK_MIN_WEB = 2.4, (2.2, 2.0), 2.0   # thickness; the eye's half-diagonals along Y and radially; plastic round it
HOOK_REPORT = {}
# behind the flare (2026-12-10, for printing): the space between the flare's back and a 45-degree cone from the lip
# down to the bulb belongs to the solid. Printed mouth-up, nothing behind the flare overhangs more than 45 degrees,
# so it needs no supports (before: 790 to 1 130 cm2 of flare over supports up to 384 mm tall). The slicer fills
# the space with sparse infill, which carries the acoustic surface. It replaces the 12 fins of 2026-12-08.
# 2026-12-17: the ES flower is shallower, so both cones moved back by as much as the edge above them did (17.6 mm at the gaps,
# 24.9 at the tips). Each keeps its 2026-12-10 place behind the edge; check_flare_back() holds BACK_WALL_MIN everywhere.
WAIST_C = 46.3                   # y + r of the cone that widens from the waist, as with the round head (28.7 until 2026-12-16)
RIB_FOOT = (-14.1, 125.9)        # (y, r) of the point of the 45-degree cone under each petal (-39.0 until 2026-12-16). It lies inside the
                                 # bulb, so the rib grows out of the bulb's skin (5 mm outside, as first drawn, each rib began in the air in print)
BACK_SMOOTH, BACK_ROUND = 5.0, 12.0   # rounding between cone, rib and edge slope; length of the round into the bulb on either side
Y_FIX = -3.0                     # bulb outside: the same points at every azimuth behind this y (-28 until 2026-12-16: moved with the ribs)
FRONT_N, BACK_N = 64, 52         # points from the throat to the outline, and from the bulb to the outline
BACK_WALL_MIN = 4.0              # least plastic between the flower's surface and its back (2026-12-10 model: 4.07, at the tips' edge)
BACK_FILL = 0.25                 # share of that space counted as plastic in the mass: 15 % infill plus the cone's skin
# the head's underside (2026-12-07): the bulb's own round shape, trimmed only where it would come closer than
# GAP to the body below (run 3, then the front bend), so its underbelly follows the pipe and the rest stays the bulb.
TRIM_K = 6.0                     # smooth-min radius rounding the trim edge (mm); a sharp edge zig-zags across the mesh
PROFILE_DY_FAIR = 2.0            # bulb profile step along Y: 6 mm left a row of teeth where the bulb's edge runs over the pipe
# joint bolts (2026-12-07): M5 x 30 button head (ISO 7380), A2, nyloc nut (DIN 985). Since 2026-12-10 a
# washer under the head only: the nut sits in a slot (below).
BOLT_L, BOLT_HOLE_R, WASHER_T, NUT_H = 30.0, 2.75, 1.0, 5.0
# nut slots (2026-12-10, for printing): under each rear collar a 45-degree ring replaces the flat ledge the nuts sat
# on. With the body printed mouth-down that ledge hung in mid-air 382 mm up (114 cm2). Each nut now slides into a
# radial slot from outside the collar's rim; the slot's walls hold it against turning, so no spanner and no washer
# on that side. The slot is closed towards the front, so nothing of it shows from below in the print.
NUT_AC = 9.24                    # M5 nut across corners (8 across flats)
NUT_SLOT_W, NUT_SLOT_H = 8.4, 5.4   # across flats + 0.4; nut height + 0.4
COLLAR_BAND = NUT_SLOT_H + 1.2   # the collar's rim is carried this far forward: the slot keeps a floor to its end
NUT_FILM = 0.4                   # body only: the bolt hole starts this far behind the nut's seat, so the seat prints as
                                 # a closed bridge 8.4 mm wide; the bolt is pushed through the film
TIP_HOLE_R, TIP_HOLE_DEPTH = 3.0, 7.0   # blind room for the bolt's end beyond the nut
NUT_GATE = 0.5                   # body only (slicer check, 2026-12-10): each nut slot stops this far inside the collar's
                                 # rim, so a thin film closes its opening. Left open, the slicer stood a 380 mm support
                                 # tree under every opening it could reach. The film is pushed in with the nut.
# print film (2026-12-10): a loose plate printed inside the mouth, not joined to the body. It closes the mouth at the
# bed, so a slicer set to 'supports on build plate only' cannot stand supports inside the line. Thrown away.
PRINT_FILM_T, PRINT_FILM_GAP = 0.6, 0.8
BOLT_PCR = 104.0                 # round each rear opening, between the bore wall (93.5) and the flange edge (114)
# 7 per opening, 14 in all (2026-12-07: tighter clamping against air leaks), evenly over the arc a hex key can
# reach: within 65 deg of the other opening the cap's bend sits right behind the flange (probed: 60 blocked, 65 clear)
BOLT_AZ_MIN, BOLT_N = 65.0, 7
BOLT_AZ = tuple(BOLT_AZ_MIN + (360.0 - 2 * BOLT_AZ_MIN) * i / (BOLT_N - 1) for i in range(BOLT_N))   # deg from the other opening
# rear joint seal (2026-12-08: a groove for liquid gasket). Henkel, Loctite liquid-gasketing design guide p.27:
# a semicircular groove 3.0 wide x 1.5 deep, 2 to 3 mm from the bolt holes. One closed ring round each opening, each
# wholly on its own collar's face, so no ring crosses the head-body seam (where three surfaces meet, the hardest spot
# to seal). Both are cut in the cap's face, which spans both collars.
GROOVE_R = 1.5                   # semicircle radius: 3.0 wide, 1.5 deep
GROOVE_PCR = 97.25               # centre line round each opening: its outer edge 2.5 mm inside the bolt holes (101.25)
GROOVE_K = 4.0                   # smooth-min radius where the straight part meets the circle
# speaker cables (2026-12-10; replaces the route of 2026-12-08, two holes in the rear bend's back wall and 1.1 m of
# cable fished blind through the line, which was too hard to reach). Two flat 14 AWG pairs ("zip cord": two round insulated conductors side by
# side), one for each driver of the coaxial unit, rise in free air from the amplifier's speaker terminals to two short
# upright pipes under the rear cap's lower leg, just behind its flange, on the terminals' side. Inside they run
# through the cap and the bulb to the driver, all within reach with the cap off. Sealed with glue in the pipes.
# Each bore is an oval (two half-rounds joined by flats) just large enough for the cable, its long side along Y.
# Sized for the thickest common 14 AWG zip cord: a 1.85 mm 19-strand conductor (Liberty 14-2C-P data sheet) in up to
# 1.07 mm of PVC (Southwire 14-2 CL2 zip, 3.99 mm per conductor), so 4.0 x 8.0 mm; thinner hi-fi zip cords (2.6 to
# 3.5 mm per conductor) pass too, with more glue. Measure the cable before printing the cap and set CABLE_LOBE_D and
# CABLE_PITCH. The two pipes are one boss that stands on the back of the flange (the cap prints flange-down, so the
# boss grows straight up from it and each bore is a level tunnel 4.7 mm wide with a round roof) and runs up into the
# leg's wall; its foot is as low as the flange's edge allows. It sits between two joint bolts, clear of their nuts.
# Prior art checked: cable glands (PG7 / M12, the usual sealed cable entry) - rejected: round, for round cable, and a
# threaded hole in a printed wall, where printed oval pipes are wanted.
CABLE_LOBE_D, CABLE_PITCH = 4.0, 4.0             # one insulated conductor's diameter; spacing of the two (touching)
CABLE_CLEAR = 0.35                               # clearance all round
CABLE_BORE_L = CABLE_PITCH + CABLE_LOBE_D + 2 * CABLE_CLEAR      # 8.7 long (along Y)
CABLE_BORE_W = CABLE_LOBE_D + 2 * CABLE_CLEAR                     # 4.7 wide (along X)
CABLE_PIPE_X = 40.0                              # centre of the pair (the speaker terminals are at X 46 to 66)
CABLE_PIPE_WEB, CABLE_PIPE_WALL = 3.0, 2.5       # plastic between the two bores, and round them
CABLE_BOSS_H = 45.0                              # the boss is built this tall: it ends in the leg's air, which trims it
CABLE_BOLT_CLEAR = 12.0                          # boss to the nearest joint bolt's axis, at least (washer 5, fillet 4, 3 spare)
# gel pads between head and body (2026-12-07): oval 32 x 25, 2 mm thick, in 1 mm pockets in the body's top
PAD_L, PAD_W, PAD_T, PAD_POCKET, PAD_CLEAR = 32.0, 25.0, 2.0, 1.0, 0.25
HEAD_PADS = ((-30.0, 5.0), (30.0, 5.0), (0.0, 165.0))   # (x, y): two towards the front, one on top towards the rear; the front pair 2 mm inside the area where the head follows the bend 1 mm clear
PAD_SQUEEZE = 0.5               # the head's seat sits this far into the pad's 1 mm of free height: it presses each pad
# wool holders (2026-12-08): they hold the absorbing material and serve as anchors for nylon thread. Rings ("gates") of small fins standing out of the wall at the ends of the fill
# zone the stuffing study chose (s = 0.32 to 0.65 m from the seat, docs/calculations.md): one ring in each leg of
# the rear cap just inside the joint, and one in run 3 at s = 0.65 m. Each fin is a one-way catch: its long ramp faces
# away from the stuffed zone, so wool pushed in slides over it, and the hook at its tip points into the zone, so wool
# that would leave it (or fall out of the cap while the cap is off) catches in the hook. A diamond eye near the root
# takes a knotted nylon thread; the hook's notch holds a thread pulled across the pipe, so a thread laced from fin to
# fin makes a net across the pipe. Prior art: the cleat and the barbed clip (a hook that lets a line in and holds it
# under load); the bulb's double hooks (2026-12-07) are the same idea on the cage. Print: each fin's plane holds the
# print direction (+Y for cap and body alike); its ramp rises 33.7 deg from vertical in world terms and every other
# downward face is steeper (checked per fin). No fin on the cap's outer side (it overhangs in print, and the cable's
# loop lies there).
WOOL_T, WOOL_H, WOOL_RAMP = 3.0, 15.0, 1.5      # thickness; height above the wall; ramp rise along Y per mm inwards
WOOL_S_END = 650.0                                # the fill zone ends here (mm from the seat)
WOOL_CAP_U0 = 12.0                                # cap gates: the fins' lowest point this far inside the joint face
WOOL_EYE = (3.0, 2.5)                             # eye: half-diagonals along Y and inwards (a 6 x 5 mm diamond)
WOOL_MIN_WEB = 2.5                                # plastic round the eye, at least
# (part, leg, outer side, fin azimuths). The cap gets no fin on its inner (crotch) side either: the cap is a half-torus
# whose inner radius is only 6.5 mm, so just inside the joint the two legs' air meets round the pivot and there is no
# wall at x = 0 to stand on (found by the build's own ray, 2026-12-08).
# Dome of the cap (2026-12-10): three more
# pairs, on the two side walls where the bend has turned 55, 90 and 125 degrees ('bend<angle>'). Only the side walls
# take them: they stay upright in print all round the bend, while the dome's outer wall is a ceiling there and the
# inner side is the 6.5 mm pivot. Their hooks point at the dome's crown, like the leg fins'. Version 3: two more pairs, at
# 72 and 108 degrees, so that the thread can be laced crosswise over five pairs, like a shoe.
WOOL_GATES = (('cap', 'head_leg', 90.0, (150.0, 210.0, 330.0, 30.0)),
              ('cap', 'body_leg', -90.0, (-30.0, 30.0, 150.0, 210.0)),
              ('cap', 'bend55', None, (0.0, 180.0)),
              ('cap', 'bend72', None, (0.0, 180.0)),
              ('cap', 'bend90', None, (0.0, 180.0)),
              ('cap', 'bend108', None, (0.0, 180.0)),
              ('cap', 'bend125', None, (0.0, 180.0)),
              ('body', 'run3', None, (-90.0, -30.0, 30.0, 90.0, 150.0, 210.0)),
              ('head', 'neck', None, (-90.0, -18.0, 54.0, 126.0, 198.0)))
# Version 3 (2026-12-12): five fins in the bulb's neck, half-way between the cage's five ribs, for loose wool in the last
# 5 cm before the rear joint. The head prints mouth-up, so these fins are the mirror image of the others: the ramp
# faces the joint (the wool is pushed in over it from there) and the hook points at the driver.
WOOL_NECK_S = 272.0                               # the neck's thread net (the fins' eyes) and so its wool starts here, mm from the seat
WOOL_NECK_H = 18.0                                # height of these fins above the wall, which falls away from them
# two plain thread eyes on the dome's outer wall, on the centre line, where the bend has turned 20 and 75 degrees (2026-12-13): low
# rounded ears with a hole across, no hook. The first leans 42 degrees at most in print and needs nothing under it: its lower ramp is
# long for that. At 75 degrees the wall is a ceiling in print; that eye stands on the same supports from the bed as the crown round it.
CROWN_EYES = (20.0, 75.0)
CROWN_EYE, CROWN_WEB, CROWN_T = (4.0, 3.5), 3.0, 4.0     # hole: half-diagonals along Y (print direction) and across; plastic round it; thickness
CROWN_FOOT, CROWN_LEAN = 20.0, 42.0                # from the hole's centre to a foot along the wall; steepest lean in print where it can be kept
WOOL_REPORT = []
PAD_BOSS_TOP = 4.0              # the seat is built from the body's surface up to here, inside the head's wall
# body
A_W = 87.5                       # inner half width of run 3 and the front bend
# Version 3 (2026-12-12): the line hardly tapers any more. Its lower half is made wider instead of lower, which tunes
# the same 1.50 m line to about 43 Hz (version 2: 38). The width grows slowly and without a step, so that the whole
# speaker keeps one flowing shape (the rest must follow the wider pipe harmoniously): one curve
# from A_W in the upper bend, over A_BEND at its end and A_REAR at the end of the rear bend, to A_MOUTH, like the
# waveguide's flare above it, while the roof of run 1 comes down a little as it did in version 2. The levels of all runs
# stay, so the head, the rear cap and the joint between them fit both versions.
A_BEND = 116.0                   # inner half width at the end of the upper (front) bend
A_REAR = 127.0                   # at the end of the rear bend, and of the tray
A_MOUTH = 140.0                  # at the mouth
BM = 32.5                        # half height at the mouth (run 1 starts with B1)
R0 = 3.0                         # tip radius of the wall between two runs
N3, N2, N1, NM = 2.0, 4.0, 6.0, 5.0
AREA2 = 17200.0                  # run 2, mm2
B1_V2 = 38.04                    # half height of run 1 at its start, as in version 2
RIB_X = (0.0, 45.0, -45.0, 91.0, -91.0)
FRONT_RIB_X = (0.0, 50.0, -50.0)  # ribs through the front bend: support its wall tip in printing, guide the flow
FIN_X = (22.5, -22.5, 68.0, -68.0, 115.5, -115.5)
LONG_T, FIN_LEN = 2.5, 60.0
# lightening holes in the internal ribs (2026-12-08): diamonds with their long axis along the print
# direction (Y, for head and body alike), so each hole's roof leans 35 deg off the print axis and prints without
# supports. A rim of RIB_HOLE_RIM runs round every rib's outline (the outline lies 2 mm inside the walls, so 7 mm of rib
# stay along each wall) and at least RIB_HOLE_WEB is left between two holes: the ribs still tie the walls together.
RIB_HOLE_RIM, RIB_HOLE_WEB, RIB_HOLE_ASPECT = 9.0, 6.0, 1.4
RIB_HOLE_B = (20.0, 16.0, 13.0, 10.0, 8.0)      # half-widths across the print direction, largest tried first
RIB_HOLES = []                                   # report: each holed rib, its plane and its holes
GOTHIC = 0.0                     # pointed crown angle; 0 = round bends (2026-11-24: no creases)
BEND_RIB_GAIN = 0.055            # front bend is made this much taller mid-way, to give back the area its ribs take
REAR_SHIFT = float(os.environ.get('TL2_REAR_SHIFT', 0.0))      # rear lower bend moved back from flush with the joint plane
MOUTH_RECESS = float(os.environ.get('TL2_MOUTH_RECESS', 0.0))  # mouth set back from the waveguide's mouth plane
# ---- base (2026-12-07). The heel is a shallow tray: run 1's curved underside carried on behind the rear bend
# and rounded off at the back, in plan and in elevation. The amplifier board lies in it under three portal bridges.
# The body stands on four pods; each holds a 2 mm gel pad in a 1 mm pocket, so only the pads touch the floor.
TRAY_RIM = 16.0                  # the tray is the pipe's lower curve up to this height; open above, for air and access
TRAY_YR, TRAY_END, TRAY_PLAN_N = 265.0, 40.0, 4.0   # straight back to TRAY_YR, then rounded off over TRAY_END
#                                  (265: the edge bridges' rear posts at X +-70 stay inside the rounded corner)
# The bay's room: TinySine TSA7804 (TSA7804V2r0.step), board 135 x 92 x 1.7, heatsink 29.9 above the board. The bay
# (windows, arrows, rails, ribs) was built and slice-checked (2026-12-10) round this board's parts, and keeps that shape:
# since 2026-12-18 the speaker takes the smaller two-channel TSA7802B (BOARD_* below, from board_tsa7802.py), and only
# the pins and bosses moved to its holes. Room frame (u, v, w) = the STEP model's (x, y, z), w = 0 on the top face.
ROOM_U0, ROOM_Y, ROOM_T = -12.5, 238.0, 1.7
# The board: TinySine TSA7802B, 105 x 75 x 1.6, M3 holes 95 x 65 apart. It lies across the speaker, power jack (+v) to
# the rear, and slides in from the side through the bridges' windows, raised, then drops onto its pins.
BOARD_U0, BOARD_Y, BOARD_T = amp.U0, amp.Y, amp.T   # X = u - BOARD_U0, Y = BOARD_Y + v: holes on X -59.5 / +35.5, Y 206.5 / 271.5
BOARD_Z = 18.0                   # Z of the board's underside at rest
BOARD_LIFT = 10.0                # raised this much while sliding in, to pass over the pins
BOARD_HOLES = tuple(amp.HOLES)
BOARD_HOLE_KEEPOUT = 5.0         # nothing of the board's underside this close to a hole but its own ring pad (Ø7, the neck's size)
#                                  and one solder pad of the line-in jack, 5.3 mm off, beside the keel: checked pad by pad
BOARD_PAD_CLEAR = 0.1            # the line-in jack's solder pads (board_tsa7802.PADS, 1.4 mm deep) keep this far from the posts
BOSS_NECK = 2.0                  # the bosses' last 2 mm under the board are a neck Ø7 (the solder side takes 1.4 mm)
BOARD_PARTS = amp.PARTS
BAY_ROOM = [                     # (name, u0, u1, v0, v1, w0, w1): bounding boxes from the STEP model. Not used: the model's
    ('board', -80.0, 55.0, -46.0, 46.0, -1.7, 0.0),          # leads (NTC1, terminal blocks to w -19.8) and J1 (drawn 45 deg
    ('solder side', -80.0, 55.0, -46.0, 46.0, -3.0, -1.7),   # off, to w -16.8) - check those on the real board
    ('heatsink', -15.2, 26.8, -29.1, 29.1, 0.0, 29.9),
    ('capacitors front', -17.5, 40.4, -47.3, -36.8, -1.5, 20.0), ('capacitors rear', -17.5, 40.4, 36.8, 47.3, -1.5, 20.0),
    ('RCA input L', -87.5, -64.4, -32.1, -18.7, -4.0, 15.0), ('RCA input R', -87.5, -64.4, 18.7, 32.1, -4.0, 15.0),
    ('speaker terminals', 33.8, 53.2, -27.9, 28.5, -3.8, 9.2), ('power terminal', -62.8, -52.1, 25.6, 44.9, -3.8, 9.2),
    ('power jack', -50.4, -38.4, 33.0, 46.1, -5.0, 15.0), ('headers J5 J6', -38.6, -16.0, -29.1, -12.8, -6.1, 10.7),
    ('header J4', -38.1, -17.8, -46.3, -37.5, -3.5, 9.0), ('connectors J12 J14 J16', -71.2, -39.2, -45.5, -39.5, -4.7, 7.7),
    ('connector J18', -71.0, -63.6, 38.4, 44.3, -3.4, 7.7), ('header J1', -73.7, -52.6, -11.7, 11.7, -3.0, 9.0),
    ('varistor NTC1', -34.8, -25.8, 29.1, 32.7, -3.0, 7.0)]
BOARD_KG = 0.20                  # board with heatsink: estimate
# four bridges (2026-12-08): two on the board's side edges (inner faces on the edges, X +-67.5), two between
# them. Evenly spaced the inner pair would sit at +-23.3, with the left one's rear post 0.6 mm from the power plug
# (rear-facing, centre X -31.9); at +-15 it is 8.9 mm clear. Spacing 55 / 30 / 55.
BRIDGE_X, BRIDGE_T, BRIDGE_BEAM = (-70.0, -15.0, 15.0, 70.0), 5.0, 8.0
WINDOW_TOP = 63.0                # windows from the floor up to here
# over the rear pads (2026-12-12): since version 3 the pads stand further out (POD_X) than the bridges, so
# their load had to cross bare floor. One more bridge stands over each pad, joined to its neighbour by the same arrows, and
# under it a rib on the floor runs from the bend's leg to the pad; the rib carries the load, the thin bars above mainly guard.
# The windows stay open: the board slides in over the rib on +X, the line-in plug goes in over the one on -X.
PAD_RIB_T, PAD_RIB_TOP = 8.0, 18.5   # built under the TSA7804's RCA plugs (1.2 mm) and its raised lowest part (4.6 mm); checked for the TSA7802B
# guard bars on the bay (2026-12-10): more protection for the board, with one side left
# fully open so that it can be put in. First built as level bars: a rail across the four rear posts, a rail
# across the four beams, a rail along the left side (-X, the RCA sockets' side) and a post in the middle of it.
# Slicer check, the same day: in print (rear end up) every level bar and every rear post is an overhang, and the
# slicer stood support trees up to 474 mm tall under the ones it could reach. So nothing in the bay is level in
# print any more:
#  - each rear post is an arrow: two legs at 45 degrees, floor to peak and peak to beam end, passing behind the
#    board's parts (at rest, dropping, raised) with ARROW_CLEAR to spare; its tip is cut flat;
#  - the two rails across are arrows from beam to beam, at beam height: one row leaving the beams at BAY_TOP_Y, one
#    at the beams' rear ends;
#  - the middle post is an arrow between the two RCA sockets;
#  - the side rail stays (it runs along the print direction) and ends in the left rear arrow.
# The right side (+X: the speaker terminals, and the cables up to the cap) stays fully open: the board slides in
# there, raised BOARD_LIFT. No two faces coincide: bars lie BAY_BAR_IN inside the bridges' faces.
BAY_RAIL_Z = (46.5, 52.5)        # the side rail, BAY_BAR_IN less above and below: clears the RCA sockets while raised
BAY_BAR_IN = 0.5
BAY_SIDE_T = 3.5                 # side rail, along X (its inner face 1 mm off the board's edge)
ARROW_T = 4.0                    # legs of the rear arrows, across (in the bridge's plane)
ARROW_CLEAR = 1.0                # rear and middle arrows to the board's parts (boxes grown 0.5 mm), at least
BAY_ARM_T = 3.5                  # arms of the arrows across and legs of the middle arrow, across
BAY_TOP_Y = 230.0                # the front row of arrows across leaves the beams here (centre line)
BAY_INFO = {}
_ARROW = {}
BAY_OPEN_SIDE = '+x'             # the board must slide in from here
BAY_BARS = {}
# room to plug in, wire up and press the buttons, in the board frame like BOARD_PARTS (board_tsa7802.ACCESS). Must stay
# free of the body. Plugs about 13 mm across, 30 mm of reach.
BOARD_ACCESS = amp.ACCESS
BOARD_PIN_D, BOARD_PIN_H, BOARD_BOSS_D = 2.8, 2.5, 8.0              # front holes drop onto pins (holes are 3.2)
BOARD_INSERT_D, BOARD_INSERT_DEPTH, BOARD_SCREW_BOSS_D = 4.0, 6.0, 9.0   # rear holes: M3 x 5.7 heat-set inserts
POD_X, POD_Y = 95.0, (-157.0, 262.0)   # floor pods: a pair just behind the mouth, a pair under the tray (their middle
#                                        under the centre of gravity)
POD_DROP, POD_RIM, POD_TOP = 2.0, 2.0, 7.0   # face 2 mm below the underside's lowest point; 2 mm rim round the pocket;
#                                            built up to z = 7, inside the 8 mm floor
# ---- handles (2026-12-07/08): one each side of the cap's waist, sticking out sideways from the flange with a
# hole for the hand, slim and rounded (2026-12-08). Each is a bow: a rounded rail that leaves the
# flange edge square on, curves out round the hand opening and comes back. Its section is flat at the front (it
# stands on the bed with the flange: the cap prints flange-down) with straight sides and a fully rounded back; it
# widens towards its two roots, which run on behind the flange into the cap's legs. Sizes for a large man's hand
# (US Army design guide figures, reviewed in Human Factors 1983): opening at least 115 mm long, 30-50 mm of room
# round the grip, grip 25-40 mm thick.
HANDLE_ROOT_Z = 86.0             # the rail's centre line meets the flange edge this far above and below the waist
HANDLE_GAP = 40.0                # room for the fingers between the flange edge and the rail, at the waist
HANDLE_W, HANDLE_W_ROOT = 26.0, 36.0     # rail width across the bow: at the grip, and at the two roots
HANDLE_FLARE = 35.0              # the widening runs over this length of rail next to each root
HANDLE_D = 24.0                  # rail depth along Y, from the joint plane back
HANDLE_N = 3.0                   # superellipse exponent of the centre line (2 = half ellipse, higher = squarer D)
HANDLE_ROOT_X = 86.0             # the roots run on behind the flange to here, into the cap's legs (clear of the bolts)
HANDLE_EDGE = 1.5                # 45-degree break on the front edges, on the bed
# ---- fill between neighbouring ducts at both bends (2026-12-08): material where the pipes come
# closest, so that the levered weight does not flex them, without a complete surrounding. One operation, a rolling-ball
# closing of the ducts' outer solid: wherever a ball of radius FILL_R cannot pass between two pipes the space is
# filled, and the fill ends in a round of that radius; elsewhere nothing changes. Computed with Blender's OpenVDB
# SDF grid nodes (Mesh to SDF Grid, SDF Grid Offset +r then -r, SDF Grid Boolean, Grid to Mesh).
FILL_R = 10.0                    # fills where the pipes are less than about 20 mm apart
FILL_VOXEL = 0.5
FILL_SKIN = 0.4                  # the closed solid is shrunk by this before the union, so away from the slits it stays
#                                  inside the pipes' walls and adds nothing; the round's face sits this far inside the ideal
FILL_CROP = ((-155.0, 155.0), (-80.0, 182.0), (40.0, 262.0))   # region computed: both bends' slits, not the collar
FILL_REPORT = {}
FILL_ROOF_DEG = 50.0             # slicer check, 2026-12-10: seen in print (mouth down) the fill between run 1 and the
                                 # front bend began as a round arch with a level crown, which the slicer propped from
                                 # the bed. The crown is cut to a pointed roof whose two faces rise this steeply.
FILL_ROOF_SIDE = 43.0            # towards the sides, where the crown climbs by itself, this steepness is enough, and the roof
                                 # runs out to nothing (see fill_roof)
FILL_COLLAR_Z = 206.0            # the filling stops here beside the body's collar: higher up it was only a ridge 0.4 mm thick in
                                 # the angle between collar and pipe, which ended abruptly at the edge of FILL_CROP (2026-12-12)
CAP_FILL_REPORT = {}
# the tray: the rear bend's underside settles onto the tray's floor at a tangent, which left a wedge under 1 mm thick
# beside every bridge leg (shape audit, 2026-12-08, down to 0.15 mm). Closed with the same rolling ball, radius 4,
# inside the tray and in front of the board's window; the build checks that no gap under 1 mm is left.
TRAY_FILL_R = 4.0
TRAY_FILL_REPORT = {}
# the cap's crotch: where its two legs meet behind the flange, their surfaces and the flange's back meet in a 30-degree
# wedge (shape audit, 2026-12-08). Closed with the same rolling ball, radius 4, over the whole back of the flange, so
# the same small round also runs all the way round both legs where they stand on the flange (a box round the waist
# alone left the round ending in a stub). The air, the bolt holes and the gasket grooves are cut after it.
CAP_FILL_R = 4.0
CAP_FILL_CROP = ((-120.0, 120.0), (None, 40.0), (-215.0, 215.0))   # y and z relative to the flange's back and ZMID
PETG = 1.27e-6                   # kg per mm3, solid walls
DRIVER_KG, DRIVER_CG_BEHIND_SEAT = 1.7, 45.0                   # SICA net weight; centre of gravity assumed 45 mm behind the seat face
EXTRAS = [('dense wool', 0.10, -45.0), ('light fill', 0.15, 170.0), ('loose wool in the neck', 0.025, 180.0), ('seat screws and inserts', 0.03, Y_SEAT + 5.0), ('joint bolts, washers, nuts', 2 * BOLT_N * 0.009, 205.0)]   # about 9 g a set (M5 x 30 button head, 2 washers, nyloc); seat: 8 x (M4 x 16 + M4/M6 insert), about 3.5 g each
EXTRAS_Z = [('amplifier board (estimate)', BOARD_KG, BOARD_Y, BOARD_Z + 10.0)]
L_TARGET = 1500.0                # line length, driver seat to mouth
M = 96                           # points per cross-section
N_TH = 96                        # steps of the revolve


def sk(n):                       # superellipse area factor: A = 4 a b sk(n)
    return gamma(1 + 1 / n) ** 2 / gamma(1 + 2 / n)


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def gothic(delta):               # pointed crown: far radius factor around the apex of a bend
    d = abs(delta)
    return 1.0 / cos(GOTHIC - d) if d < GOTHIC else 1.0


YMB = YM + MOUTH_RECESS          # mouth plane of the body

# derived section sizes
B2 = AREA2 / (4 * A_W * sk(N2))
B1 = B1_V2
# levels (inner surfaces)
Z_TOP1 = FLOOR + 2 * B1          # run 1 ceiling (prismatic part)
PVR_Z = Z_TOP1 + R0              # rear lower bend pivot
Z2C = PVR_Z + R0 + B2            # run 2 centre
PVF_Z = Z2C + B2 + R0            # front bend pivot
Z3 = PVF_Z + R0 + RB             # run 3 axis
Z4 = Z3 + D_AX                   # head (driver) axis
ZMID = (Z3 + Z4) / 2
R0C = (D_AX - 2 * RB) / 2        # cap pivot offset (6.5)


def bulb_r(y):
    """Catmull-Rom through the bulb knots"""
    k = BULB
    if y <= k[0][0]:
        return k[0][1]
    if y >= k[-1][0]:
        return k[-1][1]
    for i in range(len(k) - 1):
        if k[i][0] <= y <= k[i + 1][0]:
            y0, r0 = k[i]; y1, r1 = k[i + 1]
            m0 = (k[i + 1][1] - k[i - 1][1]) / (k[i + 1][0] - k[i - 1][0]) if i > 0 else (r1 - r0) / (y1 - y0)
            m1 = (k[i + 2][1] - k[i][1]) / (k[i + 2][0] - k[i][0]) if i + 2 < len(k) else (r1 - r0) / (y1 - y0)
            h = y1 - y0; t = (y - y0) / h
            return ((2 * t ** 3 - 3 * t ** 2 + 1) * r0 + (t ** 3 - 2 * t ** 2 + t) * h * m0 +
                    (-2 * t ** 3 + 3 * t ** 2) * r1 + (t ** 3 - t ** 2) * h * m1)
    return k[-1][1]


def hit_cyl(theta, rc, d=D_AX):
    """distance from an axis to a cylinder (radius rc, parallel, d away at theta = 0) along direction theta"""
    c, s = cos(theta), sin(theta)
    if c <= 0 or abs(d * s) >= rc:
        return float('inf')
    return d * c - sqrt(rc * rc - d * d * s * s)


def hit_plane(theta, dist):
    c = cos(theta)
    return dist / c if c > 1e-9 else float('inf')


def head_rho(y, r, kind, theta):
    """radius of a head vertex after clearance clipping; theta = 0 points at the body"""
    if kind in ('in', 'out') and y >= Y_CLIP0:
        v = head_follow(y, theta, 'inn' if kind == 'in' else 'out')
        return r if v is None else v
    if kind == 'collar':
        return min(r, hit_plane(theta, D_AX / 2 - GAP / 2))
    return r


def revolve_angles():
    """uniform steps, plus steps that are even along the two clearance cylinders (avoids chords cutting into the body)"""
    out = set(round(2 * pi * j / N_TH, 9) for j in range(N_TH))
    for rc in (RB + WALL + GAP, RB + WALL + GAP + WALL):
        graze = math.asin(rc / D_AX)
        psi_max = pi / 2 - graze
        n = int(math.degrees(psi_max) / 3.0) + 1
        for i in range(-n, n + 1):
            psi = psi_max * i / n * 0.999
            th = math.atan2(rc * sin(psi), D_AX - rc * cos(psi))
            out.add(round(th % (2 * pi), 9))
        for g in (graze, -graze):
            out.add(round((g * 1.0005) % (2 * pi), 9))
    for j in range(-60, 61):     # 1-degree steps where the head follows the body: chords stay well inside the gap
        out.add(round(radians(j) % (2 * pi), 9))
    out = sorted(out)
    keep = [out[0]]
    for t in out[1:]:
        if t - keep[-1] > 1e-4:
            keep.append(t)
    return keep


THETAS = revolve_angles()


def head_inner_rho(y, theta):
    return head_rho(y, bulb_r(y), 'in', theta)


def head_area(y):
    n = 2880
    return sum(0.5 * head_inner_rho(y, 2 * pi * (i + 0.5) / n) ** 2 for i in range(n)) * (2 * pi / n)


# ---- the head's underside follows the body's real outer surface (2026-12-07). Until then it was clipped by
# an imaginary straight continuation of run 3, so a wedge-shaped cavity opened above the front bend.
_FOLLOW = {}


def skin_bvh(off, segs=('run3', 'front_bend')):
    """BVH of the outer surface of the given body segments, enlarged by 'off' mm all round (temporary meshes)"""
    F = body_air_frames()
    obs = []
    if 'run3' in segs:
        r3 = [f for f in F if f['seg'] == 'run3']
        obs.append(sweep_mesh('tmp_skin_r3', [se_ring(f, off, off, off) for f in r3] +
                              [se_ring(dict(r3[0], c=(YF - 2.0, Z3)), off, off, off)]))
    if 'front_bend' in segs:
        obs.append(sweep_mesh('tmp_skin_fb', [se_ring(f, off, off, off, clamp=1.5) for f in F if f['seg'] == 'front_bend']))
    bm = bmesh.new()
    for ob in obs:
        bm.from_mesh(ob.data)
        me = ob.data
        bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k / 4.0


def follow_table():
    """outer and inner radius of the head on a grid (azimuth within 75 deg of the body x Y every 1 mm): the bulb's
    own round shape, trimmed wherever it would come closer than GAP to the body. Behind the front bend the body is
    run 3, a straight cylinder (hit_cyl, as before); over the bend it is the bend itself (skin_bvh). The inner is the
    same with the body grown by one more WALL, so the trimmed wall is WALL thick square to its surface (the offset of
    an intersection is the intersection of the offsets; bulb_out_r is bulb_r grown by WALL). TRIM_K rounds the edge."""
    if _FOLLOW:
        return _FOLLOW
    bvh_o, bvh_i = skin_bvh(WALL + GAP), skin_bvh(WALL + GAP + WALL)
    ths = sorted((th if th <= pi else th - 2 * pi) for th in THETAS if min(th, 2 * pi - th) <= radians(75.0) + 1e-9)
    ys = [Y_CLIP0 - 2.0 + i for i in range(int(YJ - Y_CLIP0) + 5)]
    bo, bi = [bulb_out_r(y) for y in ys], [bulb_r(y) for y in ys]
    O, I = [], []
    for th in ths:
        d = Vector((sin(th), 0.0, -cos(th)))
        colO, colI = [], []
        for i, y in enumerate(ys):
            if y >= YF:
                ho, hi = hit_cyl(th, RB + WALL + GAP), hit_cyl(th, RB + WALL + GAP + WALL)
            else:
                a_ = bvh_o.ray_cast(Vector((0.0, y, Z4)), d, 800.0)
                b_ = bvh_i.ray_cast(Vector((0.0, y, Z4)), d, 800.0)
                ho = a_[3] if a_[0] is not None else float('inf')
                hi = b_[3] if b_[0] is not None else float('inf')
            colO.append(smin(bo[i], ho, TRIM_K) if ho < 1e8 else bo[i])
            colI.append(smin(bi[i], hi, TRIM_K) if hi < 1e8 else bi[i])
        O.append(colO); I.append(colI)
    _FOLLOW.update(ths=ths, ys=ys, out=O, inn=I)
    return _FOLLOW


def head_follow(y, theta, which):
    """'out' or 'inn' radius from follow_table (bilinear); None outside the table"""
    T = follow_table()
    s = theta if theta <= pi else theta - 2 * pi
    ths, ys, A = T['ths'], T['ys'], T[which]
    if s < ths[0] - 1e-9 or s > ths[-1] + 1e-9 or y < ys[0] or y > ys[-1]:
        return None
    k = min(max(bisect.bisect_right(ths, s) - 1, 0), len(ths) - 2)
    i = min(int(y - ys[0]), len(ys) - 2)
    u = min(1.0, max(0.0, (s - ths[k]) / (ths[k + 1] - ths[k])))
    v = (y - ys[i]) / (ys[i + 1] - ys[i])
    return (1 - u) * ((1 - v) * A[k][i] + v * A[k][i + 1]) + u * ((1 - v) * A[k + 1][i] + v * A[k + 1][i + 1])


def seat_groove():
    """the bead's groove in the seat face: centred between the opening and the insert holes"""
    rm = (OPEN_R + HOLE_PCR - max(HOLE_R + HOLE_CHAMFER, INSERT_OD / 2)) / 2
    return dict(r_in=rm - SEAT_GROOVE_W / 2, r_out=rm + SEAT_GROOVE_W / 2, depth=SEAT_GROOVE_DEPTH)


def seat_round():
    """inside of the driver ring behind the seat face, [(y, r)] from the seat face's inner edge to just before the
    bulb's first knot: arc of SEAT_ROUND_R (tangent to the axis at the seat face) out to 45 degrees, a 45-degree line,
    and a concave round tangent to the bulb's first chord at its first knot"""
    out = [(Y_SEAT + SEAT_ROUND_R * sin(radians(a)), OPEN_R + SEAT_ROUND_R * (1 - cos(radians(a)))) for a in range(0, 46, 3)]
    ya, ra = out[-1]
    (y0, r0), (y1, r1) = BULB[0], BULB[1]
    mb = (r1 - r0) / (y1 - y0)                    # the bulb starts along this slope (its spline's first tangent)
    yx = (r0 - mb * y0 - ra + ya) / (1.0 - mb)    # the 45-degree line meets the bulb's line here
    rx = ra + (yx - ya)
    half = 0.5 * (radians(45.0) - math.atan(mb))
    tl = sqrt((yx - y0) ** 2 + (rx - r0) ** 2)    # tangent length, so the round ends on the bulb's first knot
    if yx >= y0 or yx - tl / sqrt(2.0) <= ya:
        raise RuntimeError('seat round: the 45-degree line does not reach the bulb ahead of its first knot')
    R2 = tl / math.tan(half)
    py, pr = yx - tl / sqrt(2.0), rx - tl / sqrt(2.0)
    cy, cr = py + R2 / sqrt(2.0), pr - R2 / sqrt(2.0)          # centre on the air side of the line
    a0, a1 = math.atan2(py - cy, pr - cr), math.atan2(y0 - cy, r0 - cr)
    out.append((py, pr))
    out += [(cy + R2 * sin(a0 + (a1 - a0) * k / 6), cr + R2 * cos(a0 + (a1 - a0) * k / 6)) for k in range(1, 6)]
    return out


def rim_r(th):
    """radius of the waveguide's outline at azimuth th (0 = towards the body): four petals on the diagonals"""
    return RIM_LO + (RIM_HI - RIM_LO) * (0.5 + 0.5 * np.cos(4.0 * (np.asarray(th, float) - pi / 4)))


_RIM_T = np.linspace(0.0, 2 * pi, 1441)
_RIM_P = np.stack([rim_r(_RIM_T) * np.sin(_RIM_T), rim_r(_RIM_T) * np.cos(_RIM_T)], 1)


def rim_dist(r, th):
    """distance from points inside the outline to the outline (not along the radius)"""
    r, th = np.broadcast_arrays(np.asarray(r, float), np.asarray(th, float))
    P = np.stack([(r * np.sin(th)).ravel(), (r * np.cos(th)).ravel()], 1)
    A, D = _RIM_P[:-1], np.diff(_RIM_P, axis=0)
    out = np.empty(len(P))
    for i in range(0, len(P), 400):
        q = P[i:i + 400, None, :] - A[None]
        s = np.clip((q * D).sum(2) / (D * D).sum(1), 0.0, 1.0)
        out[i:i + 400] = np.sqrt(((q - s[..., None] * D) ** 2).sum(2).min(1))
    return out.reshape(r.shape)


def front_y(r, th):
    """the waveguide's surface: the ES curve (es_profile), its edge bent back over RIM_BEND_W along the outline"""
    r, th = np.broadcast_arrays(np.asarray(r, float), np.asarray(th, float))
    y = np.asarray(es.surface_y(r), float)
    b = np.clip(RIM_BEND_W - rim_dist(r, th), 0.0, RIM_BEND_W)
    return y + np.clip((r - es.R_S) / 20.0, 0.0, 1.0) * (RIM_BEND_R - np.sqrt(RIM_BEND_R ** 2 - b * b))


def smax(a, b, k):
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0.0, 1.0)
    return b * (1 - h) + a * h + k * h * (1 - h)


def back_y(r, th):
    """the back of the waveguide (larger = further back). Everything is carried from below in print: by a 45-degree cone that widens
    from the waist, and under each petal by a 45-degree cone that stands on the bulb (the rib). Towards the
    outline it thins to RIM_T on a slope of RIM_SLOPE, so the petals have an even edge."""
    r, th = np.broadcast_arrays(np.asarray(r, float), np.asarray(th, float))
    waist = WAIST_C - r
    a = (th - pi / 4 + pi / 4) % (pi / 2) - pi / 4                      # angle from the nearest petal's middle
    rib = RIB_FOOT[0] - np.sqrt(np.maximum(r * r + RIB_FOOT[1] ** 2 - 2 * r * RIB_FOOT[1] * np.cos(a), 0.0) + 1.0)
    d = rim_dist(r, th)
    edge = front_y(rim_r(th), th) + RIM_T + RIM_SLOPE * d
    return -smax(-smax(waist, rib, BACK_SMOOTH), -edge, BACK_SMOOTH)


def back_path(th):
    """outside of the head at azimuth th from Y_FIX forward, [(y, r)]: the bulb, a round into the back of the waveguide, the back
    out to the outline. The same number of points at every azimuth."""
    if RIB_FOOT[1] > head_outer_r(RIB_FOOT[0]):
        raise RuntimeError('behind the waveguide: the ribs begin in the air, outside the bulb')
    f = lambda y: y - float(back_y(head_outer_r(y), th))                 # > 0: the bulb's own surface still shows
    y = Y_FIX
    if f(y) <= 0:
        raise RuntimeError('behind the waveguide: the rib reaches further back than Y %.0f' % Y_FIX)
    while f(y) > 0:
        y -= 1.0
        if y < Y_SEAT:
            raise RuntimeError('behind the waveguide: its back does not meet the bulb at %.0f degrees' % math.degrees(th))
    lo, hi = y, y + 1.0
    for _ in range(40):
        mid = 0.5 * (lo + hi); lo, hi = (lo, mid) if f(mid) > 0 else (mid, hi)
    yc = 0.5 * (lo + hi); rc = head_outer_r(yc)
    if yc > Y_CLIP0 and abs(head_rho(yc, rc, 'out', th) - rc) > 0.05:    # the petals' backs are not trimmed towards the body
        raise RuntimeError('behind the waveguide: the head is trimmed towards the body where the back joins it (%.0f degrees)' % math.degrees(th))
    R = float(rim_r(th))
    A = [(v, head_outer_r(v)) for v in np.linspace(Y_FIX, yc, 60)]
    rr = rc + (R - rc) * np.linspace(0.0, 1.0, 300)
    B = list(zip(np.asarray(back_y(rr, np.full(300, th)), float), rr))
    def cut(L, s):                                                       # split a polyline at the length s from its first point
        for i in range(len(L) - 1):
            e = hypot(L[i + 1][0] - L[i][0], L[i + 1][1] - L[i][1])
            if s <= e:
                q = (lerp(L[i][0], L[i + 1][0], s / e), lerp(L[i][1], L[i + 1][1], s / e)); return [q] + L[i + 1:]
            s -= e
        raise RuntimeError('back path too short')
    def even(L, n):                                                      # n points evenly along it, ends included
        L = np.array(L, float); s = np.concatenate(([0.0], np.cumsum(np.hypot(*np.diff(L, axis=0).T)))); q = np.linspace(0.0, s[-1], n)
        return list(zip(np.interp(q, s, L[:, 0]), np.interp(q, s, L[:, 1])))
    A = cut(A[::-1], BACK_ROUND)[::-1]; B = cut(B, BACK_ROUND)           # the round: a cubic that leaves each side in that side's own direction
    def ahead(p, q_):                                                    # from p, two thirds of the round's length away from q_
        d = hypot(p[0] - q_[0], p[1] - q_[1]); return (p[0] + (p[0] - q_[0]) / d * BACK_ROUND * 2 / 3, p[1] + (p[1] - q_[1]) / d * BACK_ROUND * 2 / 3)
    K = (A[-1], ahead(A[-1], A[-2]), ahead(B[0], B[2]), B[0])
    C = [tuple(sum(w * k[i] for w, k in zip(((1 - q) ** 3, 3 * q * (1 - q) ** 2, 3 * q * q * (1 - q), q ** 3), K)) for i in (0, 1)) for q in np.linspace(0.0, 1.0, 10)]
    bl = [p_[1] for p_ in B]                                             # on the back itself: exact heights at even radii
    br = np.linspace(bl[0], R, BACK_N)
    return [(v, w, 'out') for v, w in even(A, 32)[:-1]] + [(v, w, 'x') for v, w in C[:-1]] + \
           [(float(v), float(w), 'back') for v, w in zip(back_y(br, np.full(BACK_N, th)), br)]


def back_fill_props():
    """volume (mm3) and centroid y of the space between a bare flare of WALL and the real back, which is printed as infill"""
    d, vol, my = 1.0, 0.0, 0.0
    rs = np.arange(SEAT_OUT_R + d / 2, RIM_HI, d)
    for th in np.radians(np.arange(0.5, 45.0, 1.0)):                     # one eighth of the turn; the rest is its mirror image
        q = rs[rs < float(rim_r(th))]; t = np.full(len(q), th)
        f0 = front_y(q, t); sl = (front_y(q + 0.01, t) - front_y(q - 0.01, t)) / 0.02
        bare, back = f0 + WALL * np.sqrt(1 + np.minimum(sl * sl, 4.0)), back_y(q, t)
        for r, y0, y1 in zip(q, bare, back):
            y = y0 + d / 2
            while y < y1:
                if y < Y_SEAT or r > head_outer_r(y):
                    dv = 8.0 * radians(1.0) * r * d * d
                    vol += dv; my += dv * y
                y += d
    return vol, my / vol


def collar_cone_y():
    """y where the 45-degree ring under the head's collar meets the bulb's outside"""
    yb = COLLAR_Y0 - COLLAR_BAND
    lo, hi = yb - 60.0, yb
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if COLLAR_R - (yb - mid) < bulb_out_r(mid) else (lo, mid)
    return (lo + hi) / 2


def head_column(th):
    """closed wall outline [(y, r, kind)] of the head at azimuth th; the same number of points everywhere"""
    R = float(rim_r(th))
    rs = np.linspace(R, es.R_SEAM, FRONT_N)
    P = [(float(y), float(r), 'front') for y, r in zip(front_y(rs, np.full(FRONT_N, th)), rs)]      # acoustic surface, outline -> seam
    P += [(RECESS_FRONT, es.R_SEAM, 'x'), (RECESS_FRONT, RECESS_R, 'x')]   # the seam wall, the ledge under the ring (2026-12-17)
    P += HEAD_INSIDE()
    P += [(v, w, k) for v, w, k in back_path(th)]
    return P


_INSIDE = []


def HEAD_INSIDE():
    """the part of the outline that is the same all round: seat, bulb inside, rear collar, bulb outside as far forward as Y_FIX"""
    if _INSIDE:
        return _INSIDE
    g = seat_groove()
    P = [(Y_SEAT, RECESS_R, 'x'), (Y_SEAT, g['r_out'], 'x'), (Y_SEAT + g['depth'], g['r_out'], 'x'),      # seat face with the bead's
         (Y_SEAT + g['depth'], g['r_in'], 'x'), (Y_SEAT, g['r_in'], 'x')]                                    # groove (2026-12-17)
    P += [(yy, rr, 'x') for (yy, rr) in seat_round()]                     # then the round
    y = BULB[0][0]                                                        # the round ends where the bulb starts
    ys = []
    while y < YJ - 1e-6:
        ys.append(y); y += PROFILE_DY_FAIR
    ys.append(YJ)
    P += [(yy, bulb_r(yy), 'in') for yy in ys]                            # bulb, inside
    P += [(YJ, COLLAR_R, 'collar'), (COLLAR_Y0 - COLLAR_BAND, COLLAR_R, 'collar')]   # rear collar, its rim carried forward
    yh = collar_cone_y()
    P += [(yh, bulb_out_r(yh), 'out')]                                    # 45-degree ring from the rim down to the bulb
    P += [(yy, bulb_out_r(yy), 'out') for yy in reversed(ys) if Y_FIX + 0.5 <= yy <= yh - 0.5]      # bulb, outside: WALL square to the inside
    _INSIDE.extend(P)
    return _INSIDE


# ============================== mesh helpers ==============================
def new_object(name, bm):
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    area_in = sum(f.calc_area() for f in ngons)
    tri = bmesh.ops.triangulate(bm, faces=ngons)
    area_out = sum(f.calc_area() for f in tri['faces'])
    if area_out > area_in * (1 + 1e-6) + 0.01:   # a fold-over adds area (stray triangles outside the outline); 0.01 mm2 = float32 noise
        raise RuntimeError('%s: n-gon triangulation folded over (%.3f mm2 too much)' % (name, area_out - area_in))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def sweep_mesh(name, rings, cap=True):
    bm = bmesh.new()
    vr = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(rings[0])
    for k in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((vr[k][i], vr[k][j], vr[k + 1][j], vr[k + 1][i]))
    if cap:
        bm.faces.new(vr[0]); bm.faces.new(list(reversed(vr[-1])))
    return new_object(name, bm)


def box_mesh(name, lo, hi):
    return sweep_mesh(name, [[(x, lo[1], lo[2]), (x, hi[1], lo[2]), (x, hi[1], hi[2]), (x, lo[1], hi[2])] for x in (lo[0], hi[0])])


def column_mesh(name, cols_, ths, z0, toward=-1.0, ridge=(), field=None):
    """closed outlines [(y, r, kind)], one for each azimuth in ths (ascending, one turn, same number of points), joined into a skin.
    ridge: see revolve_mesh. field: {kind: function (r, th) -> y}: faces of that kind are split along the diagonal whose middle lies
    nearer to the surface the function describes, so that creases which run slantwise stay clean."""
    bm = bmesh.new()
    cols = [[bm.verts.new((r * sin(th), y, z0 + toward * r * cos(th))) for (y, r, _) in col] for th, col in zip(ths, cols_)]
    n, nth, jobs = len(cols_[0]), len(ths), {}
    for j in range(nth):
        j2 = (j + 1) % nth
        for k in range(n):
            k2 = (k + 1) % n
            f = bm.faces.new((cols[j][k], cols[j][k2], cols[j2][k2], cols[j2][k]))
            ka, kb = cols_[j][k][2], cols_[j][k2][2]
            if ka in ridge and kb in ridge:
                a, b, c, d = f.verts[:]
                out = lambda p, q: math.hypot(p.co.x + q.co.x, p.co.z + q.co.z - 2.0 * z0) / 2.0
                da, db = out(a, c), out(b, d)
                if abs(da - db) > 0.02:
                    bmesh.utils.face_split(f, *((a, c) if da > db else (b, d)))
            elif field and ka == kb and ka in field:
                jobs.setdefault(ka, []).append(f)
    for kind, fs in jobs.items():
        mids = np.array([[((f.verts[i].co + f.verts[i + 2].co) / 2)[:] for i in (0, 1)] for f in fs])      # both diagonals' middles
        want = field[kind](np.hypot(mids[..., 0], mids[..., 2] - z0), np.arctan2(mids[..., 0], toward * (mids[..., 2] - z0)))
        miss = np.abs(mids[..., 1] - want)
        for f, (ma, mb) in zip(fs, miss):
            a, b, c, d = f.verts[:]
            bmesh.utils.face_split(f, *((a, c) if ma <= mb else (b, d)))
    return new_object(name, bm)


def revolve_mesh(name, prof, z0, toward=-1.0, rho_fn=None, thetas=None, ridge=()):
    """closed profile [(y, r, kind)] revolved about the axis (x = 0, z = z0); theta = 0 points to z0 + toward.
    With thetas (ascending, one turn) the result is a polygon with a corner at each of them, straight between.
    ridge: profile kinds whose faces are split along the diagonal that stands further out. Where the radius is the lesser of
    two surfaces their edge runs slantwise across the faces; a fixed diagonal left it as a row of teeth (2026-12-12)."""
    ths = THETAS if thetas is None else thetas
    cols = [[(y, rho_fn(y, r, kind, th) if rho_fn else r, kind) for (y, r, kind) in prof] for th in ths]
    return column_mesh(name, cols, ths, z0, toward, ridge)


def plate_mesh(name, poly, origin, U, V, W, t):
    """prism: 2-D polygon [(u, v)] in the plane (origin, U, V), thickness t along W.
    Both caps share one constrained Delaunay triangulation of the outline (Blender's delaunay_2d_cdt):
    bmesh's own n-gon triangulation folded concave outlines over on one cap and left zero-thickness sheets."""
    n = len(poly)
    vs, _, tris, orig, _, _ = delaunay_2d_cdt([Vector(p) for p in poly], [(i, (i + 1) % n) for i in range(n)],
                                              [list(range(n))], 1, 1e-7)
    if len(vs) != n:                              # points merged or added: the outline touches or crosses itself
        raise RuntimeError('%s: outline is not a simple polygon (%d points became %d)' % (name, n, len(vs)))
    k_of = {i: k for k, src in enumerate(orig) for i in src}
    bm = bmesh.new()
    lo, hi = [], []
    for (u, v) in vs:
        base = [origin[i] + u * U[i] + v * V[i] for i in range(3)]
        lo.append(bm.verts.new([base[i] - 0.5 * t * W[i] for i in range(3)]))
        hi.append(bm.verts.new([base[i] + 0.5 * t * W[i] for i in range(3)]))
    for i in range(n):
        a, b = k_of[i], k_of[(i + 1) % n]
        bm.faces.new((lo[a], lo[b], hi[b], hi[a]))
    for (a, b, c) in tris:
        bm.faces.new((lo[a], lo[b], lo[c])); bm.faces.new((hi[c], hi[b], hi[a]))
    return new_object(name, bm)


def _pt_seg_d(P, A, B):
    """distances (n, m) from points P (n, 2) to the segments A[j]-B[j] (m, 2)"""
    AB = B - A
    L = (AB ** 2).sum(1)
    L[L == 0] = 1e-12
    AP = P[:, None, :] - A[None, :, :]
    t = np.clip((AP * AB[None]).sum(2) / L[None], 0.0, 1.0)
    return np.sqrt(((AP - t[..., None] * AB[None]) ** 2).sum(2))


def _inside_np(P, poly):
    """crossing-number test of points P (n, 2) against a polygon (m, 2)"""
    x, y = P[:, 0:1], P[:, 1:2]
    x1, y1 = poly[None, :, 0], poly[None, :, 1]
    x2, y2 = np.roll(poly[:, 0], -1)[None], np.roll(poly[:, 1], -1)[None]
    with np.errstate(divide='ignore', invalid='ignore'):
        xi = (x2 - x1) * (y - y1) / (y2 - y1) + x1
    return (((y1 > y) != (y2 > y)) & (x < xi)).sum(1) % 2 == 1


def rib_holes(poly, keep=None, step=2.0):
    """diamond lightening holes inside a rib outline [(u, v)], u along the print direction: largest size first, row
    by row, each at least RIB_HOLE_RIM from the outline and RIB_HOLE_WEB from the others. 'keep(u, v)' must hold at
    every corner. A diamond whose inscribed circle clears the outline by the rim cannot have an outline edge cross it
    as long as its long half-axis is under twice the rim divided by 0.42 (B <= 30 here), so corner distances suffice."""
    assert max(RIB_HOLE_B) * RIB_HOLE_ASPECT * 0.419 < 2 * RIB_HOLE_RIM
    Pp = np.array(poly, float); P1 = np.roll(Pp, -1, axis=0)
    (umin, vmin), (umax, vmax) = Pp.min(0), Pp.max(0)
    G = np.array([(u, v) for u in np.arange(umin, umax, step) for v in np.arange(vmin, vmax, step)])
    G = G[_inside_np(G, Pp)]
    dist = _pt_seg_d(G, Pp, P1).min(1)
    holes = []
    for B in RIB_HOLE_B:
        A = RIB_HOLE_ASPECT * B
        din = A * B / hypot(A, B)
        for (u, v), dc in zip(G, dist):
            if dc < din + RIB_HOLE_RIM:
                continue
            D = np.array([(u - A, v), (u, v - B), (u + A, v), (u, v + B)])
            if keep is not None and not all(keep(q[0], q[1]) for q in D):
                continue
            clash = False
            for (hu, hv, hA, hB, H) in holes:
                if abs(hu - u) < hA + A + RIB_HOLE_WEB and abs(hv - v) < hB + B + RIB_HOLE_WEB:
                    # same-shaped diamonds overlap only if a corner of one lies in the other
                    if _inside_np(D, H).any() or _inside_np(H, D).any() or \
                            min(_pt_seg_d(D, H, np.roll(H, -1, 0)).min(), _pt_seg_d(H, D, np.roll(D, -1, 0)).min()) < RIB_HOLE_WEB:
                        clash = True; break
            if clash:
                continue
            if dc < A + RIB_HOLE_RIM:                 # not clear by the circle round it: check corners and outline points
                if not _inside_np(D, Pp).all() or _pt_seg_d(D, Pp, P1).min() < RIB_HOLE_RIM or \
                        _pt_seg_d(Pp, D, np.roll(D, -1, 0)).min() < RIB_HOLE_RIM:
                    continue
            holes.append((float(u), float(v), A, B, D))
    return [[(float(q[0]), float(q[1])) for q in h[4]] for h in holes]


def holed_plate(name, poly, origin, U, V, W, t, keep=None, part='', where=None):
    """plate_mesh with diamond lightening holes cut through it; checks that every hole came out whole"""
    ob = plate_mesh(name, poly, origin, U, V, W, t)
    holes = rib_holes(poly, keep)
    if not holes:
        return ob
    bm = bmesh.new()
    for h in holes:
        tmp = plate_mesh(name + '_h', h, origin, U, V, W, t + 2.0)
        bm.from_mesh(tmp.data)
        me = tmp.data; bpy.data.objects.remove(tmp); bpy.data.meshes.remove(me)
    cut = new_object(name + '_holes', bm)
    v0 = volume(ob)
    boolean(ob, cut, 'DIFFERENCE')
    area = sum(0.5 * abs(sum(h[i][0] * h[(i + 1) % 4][1] - h[(i + 1) % 4][0] * h[i][1] for i in range(4))) for h in holes)
    removed = v0 - volume(ob)
    if abs(removed - area * t) > 0.005 * area * t + 1.0:
        raise RuntimeError('%s: holes removed %.0f mm3, expected %.0f' % (name, removed, area * t))
    RIB_HOLES.append(dict(part=part, rib=name, t=t, where=where, holes=holes, area_mm2=round(area, 1), removed_cm3=round(removed / 1000.0, 2)))
    return ob


def nonmanifold(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    n = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return n


def volume(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    v = bm.calc_volume(signed=True)
    bm.free()
    return v


def bbox(ob):
    xs = [v.co.x for v in ob.data.vertices]; ys = [v.co.y for v in ob.data.vertices]; zs = [v.co.z for v in ob.data.vertices]
    return [min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)]


BOOL_LOG = []


def boolean(target, tool, op, keep_tool=False):
    """apply a boolean; fall back to the EXACT solver if the result is not a closed mesh"""
    done = False
    for solver in ('MANIFOLD', 'EXACT'):
        backup = target.data.copy()
        m = target.modifiers.new('b', 'BOOLEAN')
        m.operation = op; m.object = tool; m.solver = solver; m.material_mode = 'TRANSFER'     # only the ornament's grooves have a colour
        bpy.context.view_layer.update()
        for o in bpy.context.scene.objects:
            o.select_set(False)
        target.select_set(True)
        bpy.context.view_layer.objects.active = target
        try:
            bpy.ops.object.modifier_apply(modifier=m.name)
            nm = nonmanifold(target)
        except Exception as ex:                       # solver refused the input
            nm = -1
            if target.modifiers:
                target.modifiers.clear()
        if nm == 0 and len(target.data.polygons) > 0:
            bpy.data.meshes.remove(backup)
            BOOL_LOG.append((target.name, tool.name, op, solver, 'ok'))
            done = True
            break
        old = target.data
        target.data = backup
        bpy.data.meshes.remove(old)
        BOOL_LOG.append((target.name, tool.name, op, solver, 'non-manifold %s' % nm))
    if not keep_tool:
        me = tool.data
        bpy.data.objects.remove(tool)
        bpy.data.meshes.remove(me)
    if not done:
        raise RuntimeError('boolean failed: %s %s %s' % (target.name, op, tool.name))


# ============================== body path ==============================
_SE_CACHE = {}


def se_outline(a, bt, bb, n):
    """M points (x, h) of a superellipse, evenly spaced along its outline, starting at (a, 0)"""
    key = (round(a, 4), round(bt, 4), round(bb, 4), round(n, 4))
    if key in _SE_CACHE:
        return _SE_CACHE[key]
    K = 1440
    dense = []
    for i in range(K + 1):
        t = 2 * pi * i / K
        c, s_ = cos(t), sin(t)
        dense.append((a * copysign(abs(c) ** (2 / n), c), (bt if s_ >= 0 else bb) * copysign(abs(s_) ** (2 / n), s_)))
    cum = [0.0]
    for i in range(K):
        cum.append(cum[-1] + math.hypot(dense[i + 1][0] - dense[i][0], dense[i + 1][1] - dense[i][1]))
    out = []; k = 0
    for m in range(M):
        target = cum[-1] * m / M
        while cum[k + 1] < target:
            k += 1
        f = (target - cum[k]) / max(cum[k + 1] - cum[k], 1e-12)
        out.append((lerp(dense[k][0], dense[k + 1][0], f), lerp(dense[k][1], dense[k + 1][1], f)))
    _SE_CACHE[key] = out
    return out


def se_ring(fr, da=0.0, dt=0.0, db=0.0, clamp=None, shift=(0.0, 0.0)):
    """3-D points of one cross-section; da/dt/db enlarge half width, +h side, -h side"""
    pts = []
    for (x, h) in se_outline(fr['a'] + da, fr['bt'] + dt, fr['bb'] + db, fr['n']):
        if clamp is not None and 'rho_c' in fr:
            rho = fr['rho_c'] + fr['sgn'] * h
            if rho < clamp:
                h = (clamp - fr['rho_c']) / fr['sgn']
        pts.append((x, fr['c'][0] + h * fr['hd'][0] + shift[0], fr['c'][1] + h * fr['hd'][1] + shift[1]))
    return pts


def fr_area(fr):
    return 2 * fr['a'] * (fr['bt'] + fr['bb']) * sk(fr['n'])


def front_rc(al):
    """front bend at angle al (0 = run 3, pi = run 2): half height and centre line radius of the duct"""
    b = lerp(RB, B2, smooth(al / pi)) * (1 + BEND_RIB_GAIN * sin(al) ** 3)          # sin^3: no growth near the head
    bp = ((R0 + 2 * b) * gothic(al - pi / 2) - R0) / 2
    return bp, R0 + bp


WIDE_FROM = 0.25 * pi            # the widening starts here in the front bend: the part under the head stays as it was
_FB = [0.0]
for _i in range(200):            # centre line from WIDE_FROM to the end of the front bend, in 200 steps
    _FB.append(_FB[-1] + front_rc(WIDE_FROM + (pi - WIDE_FROM) * (_i + 0.5) / 200)[1] * (pi - WIDE_FROM) / 200)


def duct_a(seg, v):
    """inner half width of the duct. seg and v: 'front_bend', the angle; 'run2' and 'run1', y; 'rear_bend', t from 0 to 1.
    It grows smoothly in the two bends, from A_W over A_BEND to A_REAR, and along run 1 to A_MOUTH. Where a bend meets a
    straight piece the width stands still for a moment: a width still growing there left a crease in the side walls, because
    in a bend the same growth is spread over a short way on the inside and a long one on the outside."""
    if seg == 'run3':
        return A_W
    if seg == 'run2':
        return A_BEND
    if seg == 'front_bend':
        f = max(0.0, (v - WIDE_FROM) / (pi - WIDE_FROM)) * 200
        i = min(199, int(f))
        return lerp(A_W, A_BEND, smooth(lerp(_FB[i], _FB[i + 1], f - i) / _FB[-1]))
    if seg == 'rear_bend':
        arc = lambda t: pi * ((R0 + B2) * t + (B1 - B2) * (t ** 3 - 0.5 * t ** 4))  # centre line at R0 + b(t)
        return lerp(A_REAR, A_BEND, 1.0 - smooth(arc(v) / arc(1.0)))
    t = min(1.0, max(0.0, (YR - 4.0 - v) / (YR - 4.0 - YMB)))                       # the first 4 mm stay even: the tray joins there
    return A_REAR + (A_MOUTH - A_REAR) * (1.6 * t * t - 0.6 * t ** 3)               # like the waveguide it still widens at the mouth


def front_bend_frames(yf, k=36):
    out = []
    for i in range(k + 1):
        t = i / k; al = pi * t
        e = (-sin(al), cos(al))
        n = lerp(N3, N2, smooth(t))
        bp, rc = front_rc(al)
        out.append(dict(seg='front_bend', c=(yf + rc * e[0], PVF_Z + rc * e[1]), hd=e, tan=(-cos(al), -sin(al)),
                        a=duct_a('front_bend', al), bt=bp, bb=bp, n=n, rho_c=rc, sgn=1.0, ang=al, pv=(yf, PVF_Z)))
    return out


def rear_bend_frames(yr, k=36):
    out = []
    for i in range(k + 1):
        t = i / k; th = pi * t
        e = (sin(th), cos(th))
        b = lerp(B2, B1, smooth(t)); n = lerp(N2, N1, smooth(t))
        rc = R0 + b
        out.append(dict(seg='rear_bend', c=(yr + rc * e[0], PVR_Z + rc * e[1]), hd=(-e[0], -e[1]), tan=(cos(th), -sin(th)),
                        a=duct_a('rear_bend', t), bt=b, bb=b, n=n, rho_c=rc, sgn=-1.0, ang=th, pv=(yr, PVR_Z)))
    return out


def rib_share(f):
    """share of a rear-bend section's height that the long ribs fill: 1 from 45 degrees on; before that they are cut
    back to a 45-degree arch across run 2 (see build_body), between the two lines through the arch's feet"""
    th = f['ang']
    if th >= pi / 4 - 1e-9:
        return 1.0
    far, near = f['rho_c'] + f['bb'], f['rho_c'] - f['bt']
    r1, r2 = 1.0 / (cos(th) - sin(th)), (R0 + 2 * B2 + 2.0) / (sin(th) + cos(th))
    return 1.0 - max(0.0, min(r2, far) - max(r1, near)) / (far - near)


def run1_b(y, yt):
    t = smooth((yt - y) / (yt - YMB)) if y < yt else 0.0
    return lerp(B1, BM, t), lerp(N1, NM, t)


def cap_frames(k=40):
    out = []
    for i in range(k + 1):
        t = i / k; th = pi * t
        e = (sin(th), cos(th))
        bp = ((R0C + 2 * RB) * gothic(th - pi / 2) - R0C) / 2
        rc = R0C + bp
        out.append(dict(seg='cap', c=(YJC + rc * e[0], ZMID + rc * e[1]), hd=e, tan=(cos(th), -sin(th)),
                        a=RB, bt=bp, bb=bp, n=2.0, rho_c=rc, sgn=1.0, ang=th, pv=(YJC, ZMID)))
    return out


def bend_len(frames):
    return sum(0.5 * (frames[i]['rho_c'] + frames[i + 1]['rho_c']) * (frames[i + 1]['ang'] - frames[i]['ang'])
               for i in range(len(frames) - 1))


def solve_layout():
    """rear bend flush with the rear joint plane; front bend placed so the line is L_TARGET long"""
    rb = rear_bend_frames(0.0)
    ext = max((f['rho_c'] + f['bb'] + FLOOR) * sin(f['ang']) for f in rb)
    yr = YJ - ext + REAR_SHIFT
    cap_l = bend_len(cap_frames()); fb_l = bend_len(front_bend_frames(0.0)); rb_l = bend_len(rb)
    fixed = (YJ - Y_SEAT) + 2 * GASKET + cap_l + fb_l + rb_l + (yr - YMB) + YJ + yr
    yf = (fixed - L_TARGET) / 2
    return yf, yr, dict(head=YJ - Y_SEAT, gaskets=2 * GASKET, cap=cap_l, run3=YJ - yf, front_bend=fb_l,
                        run2=yr - yf, rear_bend=rb_l, run1=yr - YMB)


YF, YR, LENGTHS = solve_layout()
YT = YF - 30.0                   # run 1 keeps its height until here, then comes down to the mouth


def body_air_frames():
    F = []
    n3 = max(2, int((YJ - YF) / 10))
    for i in range(n3):
        y = lerp(YJ, YF, i / n3)
        F.append(dict(seg='run3', c=(y, Z3), hd=(0.0, 1.0), tan=(-1.0, 0.0), a=A_W, bt=RB, bb=RB, n=N3))
    F += front_bend_frames(YF)
    n2 = max(2, int((YR - YF) / 10))
    for i in range(1, n2):
        y = lerp(YF, YR, i / n2)
        F.append(dict(seg='run2', c=(y, Z2C), hd=(0.0, -1.0), tan=(1.0, 0.0), a=duct_a('run2', y), bt=B2, bb=B2, n=N2))
    F += rear_bend_frames(YR)
    ys = []
    y = YR - 8.0
    while y > YMB + 3.5:
        ys.append(y); y -= 8.0
    ys += [YMB + 3.0, YMB + 2.0, YMB + 1.0, YMB]
    for y in ys:
        b, n = run1_b(y, YT)
        F.append(dict(seg='run1', c=(y, FLOOR + b), hd=(0.0, 1.0), tan=(-1.0, 0.0), a=duct_a('run1', y), bt=b, bb=b, n=n))
    return F


def lip_e(y):                    # rounding of the mouth lip over its last 3 mm
    return 2.0 * (1 - (y - YMB) / 3.0) if y < YMB + 3.0 else 0.0


def bulb_out_r(y):
    """outer radius of the bulb: the inner profile grown by a WALL disc in the meridian plane, so the wall is WALL
    square to the surface. (WALL straight out from the axis, as before 2026-12-07, left the sloping shoulders only
    4.4 mm thick.) Sup over a semicircle: r(y) = max over |d| <= WALL of bulb_r(y + d) + sqrt(WALL^2 - d^2)."""
    best = 0.0
    for j in range(-24, 25):
        d = WALL * j / 24.0
        best = max(best, bulb_r(y + d) + sqrt(max(WALL * WALL - d * d, 0.0)))
    return best


def head_outer_r(y):
    """outer radius of the head's wall behind the flare: seat ring, then the bulb"""
    if y <= -100.0:
        return SEAT_OUT_R
    if y <= Y_CLIP0:
        return lerp(SEAT_OUT_R, bulb_out_r(Y_CLIP0), (y + 100.0) / (Y_CLIP0 + 100.0))
    return bulb_out_r(y)


def check_bolt_stack():
    """the M5 x 30 must reach through collar + gasket + cap flange + the washer under its head + nut, and end 1.6 mm
    or more past the nut, inside the blind room behind the nut slot"""
    stack = (YJ - COLLAR_Y0) + GASKET + FLANGE_T
    past = BOLT_L - stack - WASHER_T - NUT_H
    if not 1.6 <= past <= TIP_HOLE_DEPTH - 0.5:
        raise RuntimeError('rear joint %.2f mm thick: an M5 x %.0f ends %.2f mm past the nut (needs 1.6 to %.1f)' % (stack, BOLT_L, past, TIP_HOLE_DEPTH - 0.5))
    return stack, past


def bolt_positions():
    """(part, x, z) of the rear joint bolts: round the head opening (axis Z4, 0 deg = towards the body) and run 3's
    opening (axis Z3, 0 deg = towards the head). The cap gets all of them."""
    out = []
    for az in BOLT_AZ:
        a = radians(az)
        out.append(('head', BOLT_PCR * sin(a), Z4 - BOLT_PCR * cos(a)))
        out.append(('body', BOLT_PCR * sin(a), Z3 + BOLT_PCR * cos(a)))
    return out


def bolt_holes(target, part):
    for k, (p, x, z) in enumerate(bolt_positions()):
        if part != 'cap' and p != part:
            continue
        ya = COLLAR_Y0 + NUT_FILM if part == 'body' else COLLAR_Y0 - 1.0
        rings = [[(x + BOLT_HOLE_R * cos(2 * pi * i / 24), y, z + BOLT_HOLE_R * sin(2 * pi * i / 24)) for i in range(24)]
                 for y in (ya, YJC + FLANGE_T + 1.0)]
        boolean(target, sweep_mesh('bolt%d_%s' % (k, part), rings), 'DIFFERENCE')


def nut_slots(target, part):
    """per joint bolt of this part: the radial slot the nut slides into from outside the collar's rim (flats on the
    slot's walls), and blind room for the bolt's end beyond it"""
    zc = Z4 if part == 'head' else Z3
    y0, y1 = COLLAR_Y0 - NUT_SLOT_H, COLLAR_Y0
    ra, w = BOLT_PCR - NUT_AC / 2 - 0.4, NUT_SLOT_W / 2
    own = part_bvh(target) if part == 'body' else None
    for k, (p, x, z) in enumerate(bolt_positions()):
        if p != part:
            continue
        ux, uz = x / BOLT_PCR, (z - zc) / BOLT_PCR
        tx, tz = -uz, ux
        rb_ = COLLAR_R + 2.0
        if own is not None:                       # body: stop NUT_GATE short of the rim as it really is at this slot
            rim = []
            for yy in (y0 + 0.4, y1 - 0.4):
                for q in (-w, 0.0, w):
                    h = own.ray_cast(Vector((x + tx * q, yy, z + tz * q)), Vector((ux, 0.0, uz)), 60.0)
                    if h[0] is None:
                        raise RuntimeError('nut slot %d: no rim found outside the bolt' % k)
                    rim.append(BOLT_PCR + h[3])
            rb_ = min(rim) - NUT_GATE
        ring = lambda y: [(ux * r + tx * q, y, zc + uz * r + tz * q) for (r, q) in ((ra, -w), (rb_, -w), (rb_, w), (ra, w))]
        boolean(target, sweep_mesh('nutslot%d_%s' % (k, part), [ring(y0), ring(y1)]), 'DIFFERENCE')
        rings = [[(x + TIP_HOLE_R * cos(2 * pi * i / 24), y, z + TIP_HOLE_R * sin(2 * pi * i / 24)) for i in range(24)]
                 for y in (y0 - TIP_HOLE_DEPTH, y0 + 0.5)]
        boolean(target, sweep_mesh('tiphole%d_%s' % (k, part), rings), 'DIFFERENCE')


_PAD_BVH = {}


def pad_solid(k, lo_off, hi_off, name, flare=False):
    """oval solid over gel pad k (PAD_L x PAD_W plus PAD_CLEAR, long side with the flow). Its lower face lies lo_off mm
    off the body's outer surface (negative: into the body), its upper face hi_off mm off, both along the surface normal,
    so a pocket floor and the head's seat both follow the curved pipe and the pad is pressed evenly.
    flare (the pocket in the body): the upper face is longer front and back, so the pocket's end walls lean 45 degrees
    in print (rear end up) however the surface is tilted there. Upright, the rear wall was a ledge 1 mm deep, and the
    slicer stood a support tree up to 368 mm tall under each (slicer check, 2026-12-10)."""
    if 'bvh' not in _PAD_BVH:
        _PAD_BVH['bvh'] = skin_bvh(WALL)          # the body's real outer surface
    bvh = _PAD_BVH['bvh']
    x, y = HEAD_PADS[k]
    a, b = PAD_L / 2 + PAD_CLEAR, PAD_W / 2 + PAD_CLEAR
    h = bvh.ray_cast(Vector((x, y, Z4 + 50.0)), Vector((0.0, 0.0, -1.0)), 1000.0)
    if h[0] is None:
        raise RuntimeError('pad %d: no body surface under (%.1f, %.1f)' % (k, x, y))
    P, N = Vector(h[0]), Vector(h[1]).normalized()
    if N.z < 0:
        N = -N
    U = (Vector((0.0, 1.0, 0.0)) - N * N.y).normalized()
    V = N.cross(U)
    ah = a
    if flare:
        ah = a + (hi_off - lo_off) * math.tan(radians(min(70.0, 45.0 + math.degrees(math.asin(max(0.0, -N.y))))))
    bm = bmesh.new()
    lo, hi = [], []
    for s_ in (0.0, 0.25, 0.5, 0.75, 1.0):
        rl, rh = [], []
        for j in (range(1) if s_ == 0.0 else range(48)):
            ph = 2 * pi * j / 48
            q = P + U * (a * s_ * cos(ph)) + V * (b * s_ * sin(ph))
            hh = bvh.ray_cast(q + N * 20.0, -N, 60.0)
            if hh[0] is None:
                raise RuntimeError('pad %d: runs off the body surface' % k)
            S, n_ = Vector(hh[0]), Vector(hh[1]).normalized()
            if n_.dot(N) < 0:
                n_ = -n_
            rl.append(bm.verts.new(S + n_ * lo_off))
            if flare:
                hh = bvh.ray_cast(P + U * (ah * s_ * cos(ph)) + V * (b * s_ * sin(ph)) + N * 20.0, -N, 60.0)
                if hh[0] is None:
                    raise RuntimeError('pad %d: the flared pocket runs off the body surface' % k)
                S = Vector(hh[0])
            rh.append(bm.verts.new(S + N * hi_off))
        lo.append(rl); hi.append(rh)
    for R_, flip in ((lo, True), (hi, False)):
        c = R_[0][0]
        for j in range(48):
            f = (c, R_[1][j], R_[1][(j + 1) % 48])
            bm.faces.new(tuple(reversed(f)) if flip else f)
        for r in range(1, len(R_) - 1):
            for j in range(48):
                j2 = (j + 1) % 48
                f = (R_[r][j], R_[r + 1][j], R_[r + 1][j2], R_[r][j2])
                bm.faces.new(tuple(reversed(f)) if flip else f)
    for j in range(48):
        j2 = (j + 1) % 48
        bm.faces.new((lo[-1][j], hi[-1][j], hi[-1][j2], lo[-1][j2]))
    ob = new_object(name, bm)
    ob['pad_centre'] = list(P); ob['pad_normal'] = list(N)
    return ob


def part_bvh(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    t = BVHTree.FromBMesh(bm); bm.free()
    return t


def is_inside(bvh, p):
    """ray parity in three directions, majority vote (closed meshes)"""
    votes = 0
    for d in (Vector((1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0)), Vector((0.5774, 0.5774, 0.5774))):
        n, o = 0, p.copy()
        for _ in range(200):
            h = bvh.ray_cast(o, d, 5000.0)
            if h[0] is None:
                break
            n += 1; o = h[0] + d * 1e-3
        votes += n % 2
    return votes >= 2


def check_joint(parts):
    """every joint bolt: the hole runs clear from the nut's seat to behind the cap (the body's seats keep their
    NUT_FILM); the nut slot and the room for the bolt's end are free; the slot is open at the collar's rim with room
    to bring a nut to it, and closed towards the front; washer + button head + hex key have room behind the cap
    flange. Raises on the first clash."""
    bvhs = {ob.name: part_bvh(ob) for ob in parts}
    ys = COLLAR_Y0 - NUT_SLOT_H
    zones = [(ys + 0.2, COLLAR_Y0 - 0.2, NUT_SLOT_W / 2 - 0.3),                     # the nut in its slot
             (ys - TIP_HOLE_DEPTH + 0.3, ys, 2.6),                                   # the bolt's end
             (YJC + FLANGE_T + 0.2, YJC + FLANGE_T + WASHER_T + 2.75 + 0.5, 5.5),    # washer and button head
             (YJC + FLANGE_T + 4.5, YJC + FLANGE_T + 40.0, 2.5)]                    # hex key straight behind it
    room = 1e9
    gates = []
    for (p_, x, z) in bolt_positions():
        own = bvhs['TL2_Head' if p_ == 'head' else 'TL2_Body']
        zc = Z4 if p_ == 'head' else Z3
        u = Vector((x / BOLT_PCR, 0.0, (z - zc) / BOLT_PCR))
        ya = COLLAR_Y0 + NUT_FILM + 0.05 if p_ == 'body' else ys + 0.1
        if p_ == 'body' and not is_inside(own, Vector((x, COLLAR_Y0 + NUT_FILM / 2, z))):
            raise RuntimeError('bolt at (%.1f, %.1f): no film over the nut seat' % (x, z))
        if not is_inside(own, Vector((x, ys - 0.6, z)) + u * (COLLAR_R - BOLT_PCR - 2.0)):
            raise RuntimeError('bolt at (%.1f, %.1f): the nut slot has no floor at the rim' % (x, z))
        mid = Vector((x, (ys + COLLAR_Y0) / 2, z))
        if p_ == 'body':                          # the film over the slot's opening: there, and thin
            h1 = own.ray_cast(mid, u, 60.0)
            h2 = own.ray_cast(mid + u * (h1[3] + 0.02), u, 60.0) if h1[0] is not None else (None,)
            if h1[0] is None or h2[0] is None or not 0.3 <= h2[3] + 0.02 <= 1.0:
                raise RuntimeError('bolt at (%.1f, %.1f): no film of 0.3 to 1.0 mm over the nut slot\'s opening' % (x, z))
            gates.append(h2[3] + 0.02)
        elif is_inside(own, mid + u * (COLLAR_R - BOLT_PCR - 0.3)):
            raise RuntimeError('bolt at (%.1f, %.1f): the head\'s nut slot is not open at the rim' % (x, z))
        for nm, t in bvhs.items():
            # clear from the nut's seat to the screw's length behind the flange: it goes in from the cap side
            h = t.ray_cast(Vector((x, ya, z)), Vector((0.0, 1.0, 0.0)), YJC + FLANGE_T + BOLT_L + 5.0 - ya)
            if h[0] is not None:
                raise RuntimeError('bolt hole at (%.1f, %.1f): blocked by %s at y %.1f' % (x, z, nm, h[0].y))
            h = t.ray_cast(Vector((x, (ys + COLLAR_Y0) / 2, z)) + u * (COLLAR_R - BOLT_PCR + 0.05), u, 200.0)   # outwards from the rim
            if h[0] is not None:
                room = min(room, h[3] + 0.05)
            for (y0, y1, rr) in zones:
                for i in range(9):
                    yy = y0 + (y1 - y0) * i / 8
                    for j in range(13):
                        q = Vector((x, yy, z)) if j == 12 else Vector((x + rr * cos(pi * j / 6), yy, z + rr * sin(pi * j / 6)))
                        if is_inside(t, q):
                            raise RuntimeError('bolt at (%.1f, %.1f): no room at y %.1f r %.1f, %s is in the way' % (x, z, yy, rr, nm))
    if room < NUT_AC + 0.5:
        raise RuntimeError('nut slots: only %.1f mm outside the rim to bring a nut to one (needs %.1f)' % (room, NUT_AC + 0.5))
    return dict(bolts=len(bolt_positions()), stack_mm=check_bolt_stack()[0], past_nut_mm=check_bolt_stack()[1],
                nut_slot_mm=[NUT_SLOT_W, NUT_SLOT_H], room_outside_rim_mm=None if room > 1e8 else round(room, 1),
                body_slot_film_mm=[round(min(gates), 2), round(max(gates), 2)])


def check_pads(head, body):
    """each gel pad: pocket floor PAD_POCKET below the body's surface, the head's seat PAD_T - PAD_POCKET - PAD_SQUEEZE
    above it, and the seat stays inside the head's wall. Measured on the built parts along the pad's normal."""
    th, tb = part_bvh(head), part_bvh(body)
    out = []
    for k, (x, y) in enumerate(HEAD_PADS):
        bvh = _PAD_BVH['bvh']
        h = bvh.ray_cast(Vector((x, y, Z4 + 50.0)), Vector((0.0, 0.0, -1.0)), 1000.0)
        P, N = Vector(h[0]), Vector(h[1]).normalized()
        if N.z < 0:
            N = -N
        U = (Vector((0.0, 1.0, 0.0)) - N * N.y).normalized(); V = N.cross(U)
        floor, seat, wall_in = [], [], []
        for (u, v) in ((0, 0), (0.6, 0), (-0.6, 0), (0, 0.6), (0, -0.6)):
            q = P + U * (u * PAD_L / 2) + V * (v * PAD_W / 2)
            S = Vector(bvh.ray_cast(q + N * 20.0, -N, 60.0)[0])
            hb = tb.ray_cast(S + N * 0.3, -N, 10.0)
            hh = th.ray_cast(S + N * 0.01, N, 30.0)
            floor.append(hb[3] - 0.3 if hb[0] is not None else 99.0)
            seat.append(hh[3] + 0.01 if hh[0] is not None else 99.0)
            hi = th.ray_cast(hh[0] + N * 0.05, N, 30.0) if hh[0] is not None else (None,)
            wall_in.append((hi[3] + hh[3] + 0.06) if hi[0] is not None else 99.0)
        want = PAD_T - PAD_POCKET - PAD_SQUEEZE
        if max(abs(f - PAD_POCKET) for f in floor) > 0.05 or max(abs(g - want) for g in seat) > 0.05 or min(wall_in) < PAD_BOSS_TOP + 1.0:
            raise RuntimeError('pad %d: pocket floor %s, head seat %s (want %.2f), head inside starts at %s' % (
                k, [round(f, 2) for f in floor], [round(g, 2) for g in seat], want, [round(w, 2) for w in wall_in]))
        tilt = math.degrees(math.acos(max(-1.0, min(1.0, N.z))))
        out.append(dict(x=x, y=y, centre=[round(c, 2) for c in P], tilt_deg=round(tilt, 1), pocket_mm=round(sum(floor) / 5, 3),
                        seat_gap_mm=round(sum(seat) / 5, 3), squeeze_mm=round(PAD_T - PAD_POCKET - sum(seat) / 5, 3)))
    return out


def check_head_wall(head):
    """where the head's underside follows the body: wall thickness square to the head's own surface, from points on
    the body's top (x -70..70, y -70..80) looking up. Raises if any is under WALL - 0.25."""
    th = part_bvh(head)
    bvh = _PAD_BVH.get('bvh') or skin_bvh(WALL)
    worst, n = (99.0, None), 0
    for x in range(-70, 71, 5):
        for y in range(-70, 81, 4):
            h = bvh.ray_cast(Vector((float(x), float(y), Z4 + 50.0)), Vector((0.0, 0.0, -1.0)), 1000.0)
            if h[0] is None:
                continue
            P, N = Vector(h[0]), Vector(h[1]).normalized()
            if N.z < 0:
                N = -N
            a = th.ray_cast(P + N * 0.01, N, 3.0)            # the head's underside, if it is within 3 mm
            if a[0] is None:
                continue
            nh = Vector(a[1]).normalized()
            if nh.dot(N) > 0:
                nh = -nh                                       # outward normal of the head, towards the body
            b = th.ray_cast(a[0] - nh * 0.01, -nh, 40.0)     # square through the wall to the inside
            if b[0] is None:
                continue
            n += 1
            if b[3] + 0.01 < worst[0]:
                worst = (b[3] + 0.01, (x, y))
    if worst[0] < WALL - 0.25:
        raise RuntimeError('head wall only %.2f mm over the bend at (x, y) %s' % worst)
    # the whole bulb, all the way round: from the outside towards the axis, then square through the wall
    # (the thickness test of Blender's 3D-Print Toolbox: a ray along the inverted face normal)
    # Not from inside the ornament's grooves: from the side of a groove that ray runs along the surface into the next one, and
    # the 2 mm of plastic between two grooves passed for the wall. engrave() has measured the wall behind every groove.
    slots = [m.name if m else '' for m in head.data.materials]
    grooves = {p.index for p in head.data.polygons if 'groove' in slots and slots[p.material_index] == 'groove'}
    worst2, n2 = (99.0, None), 0
    y = Y_CLIP0 + 2.0
    while y <= collar_cone_y() - 2.0:
        for j in range(72):
            a_ = radians(2.5 + 5.0 * j)
            dr = Vector((-sin(a_), 0.0, cos(a_)))
            h = th.ray_cast(Vector((300.0 * sin(a_), y, Z4 - 300.0 * cos(a_))), dr, 400.0)
            if h[0] is None or h[2] in grooves:
                continue
            nh = Vector(h[1]).normalized()
            if nh.dot(-dr) < 0.5:                            # not the shell (a fin, a seat's side)
                continue
            b = th.ray_cast(h[0] - nh * 0.01, -nh, 40.0)
            if b[0] is None:
                continue
            n2 += 1
            if b[3] + 0.01 < worst2[0]:
                worst2 = (b[3] + 0.01, (round(y, 1), round(2.5 + 5.0 * j, 1)))
        y += 4.0
    if worst2[0] < WALL - 0.25:
        raise RuntimeError('bulb wall only %.2f mm at (y, azimuth from the body) %s' % worst2)
    return dict(points=n, thinnest_mm=round(worst[0], 2), at_xy=worst[1],
                bulb_points=n2, bulb_thinnest_mm=round(worst2[0], 2), bulb_at_y_az=worst2[1])


def check_seat_pattern():
    """the insert holes must match the driver's hole pattern, and the recess must start where the waveguide starts"""
    a = sorted(az % 360.0 for az in HOLE_AZ)
    gaps = [round((a[(i + 1) % len(a)] - a[i]) % 360.0, 6) for i in range(len(a))]
    if (len(a) != 8 or sorted(gaps) != [30.0] * 4 + [60.0] * 4 or any(gaps[i] == gaps[(i + 1) % 8] for i in range(8))
            or abs(2 * HOLE_PCR - 164.2) > 0.01):
        raise RuntimeError('driver holes %s on PCD %.1f do not follow the SICA pattern (8 holes on 164.2, pairs 30 deg '
                           'apart, 60 deg between pairs)' % (a, 2 * HOLE_PCR))
    # blind: the insert's outer thread must stay HOLE_WALL_MIN clear of the inside (opening, ledge chamfer, bulb)
    inner = seat_round() + [(yy, bulb_r(yy)) for yy in (BULB[0][0], BULB[0][0] + 6.0)]
    box = [(Y_SEAT + HOLE_DEPTH * i / 20, HOLE_PCR - INSERT_OD / 2) for i in range(21)] + \
          [(Y_SEAT + HOLE_DEPTH, HOLE_PCR - INSERT_OD / 2 + INSERT_OD * i / 10) for i in range(11)]
    def seg_dist(p, a_, b_):
        vy, vr = b_[0] - a_[0], b_[1] - a_[1]
        t_ = max(0.0, min(1.0, ((p[0] - a_[0]) * vy + (p[1] - a_[1]) * vr) / (vy * vy + vr * vr)))
        return sqrt((p[0] - a_[0] - t_ * vy) ** 2 + (p[1] - a_[1] - t_ * vr) ** 2)
    wall = min(seg_dist(p_, inner[i], inner[i + 1]) for p_ in box for i in range(len(inner) - 1))
    if wall < HOLE_WALL_MIN:
        raise RuntimeError('insert holes leave only %.2f mm to the inside (need %.1f)' % (wall, HOLE_WALL_MIN))
    # the head's acoustic surface is the ES curve and ends at the seam with the ring (2026-12-17)
    if abs(float(front_y(es.R_SEAM, 0.0)) - es.surface_y(es.R_SEAM)) > 1e-6:
        raise RuntimeError('the head does not meet the ring on the ES curve: Y %.3f at the seam, the curve %.3f'
                           % (float(front_y(es.R_SEAM, 0.0)), es.surface_y(es.R_SEAM)))
    fr = [p_ for p_ in head_column(0.0) if p_[2] == 'front']
    if abs(fr[-1][1] - es.R_SEAM) > 1e-9:
        raise RuntimeError("the head's acoustic surface ends at r %.2f, not at the seam (%.1f)" % (fr[-1][1], es.R_SEAM))
    # the groove for the silicone bead in the seat face: plastic on both sides, room for the whole bead
    g = seat_groove()
    to_open, to_holes = g['r_in'] - OPEN_R, (HOLE_PCR - max(HOLE_R + HOLE_CHAMFER, INSERT_OD / 2)) - g['r_out']
    if min(to_open, to_holes) < HOLE_WALL_MIN:
        raise RuntimeError('seat groove: %.2f mm to the opening, %.2f to the insert holes (need %.1f)' % (to_open, to_holes, HOLE_WALL_MIN))
    rm = (g['r_in'] + g['r_out']) / 2
    vol, bead = 2 * pi * rm * (g['r_out'] - g['r_in']) * g['depth'], pi * (SEAT_BEAD_D / 2) ** 2 * 2 * pi * rm
    if vol < bead:
        raise RuntimeError('seat groove holds %.0f mm3, the bead is %.0f' % (vol, bead))
    SEAT_GROOVE_REPORT.update(g, wall_to_inserts_mm=round(to_holes, 2), wall_to_opening_mm=round(to_open, 2), volume_mm3=round(vol),
                              bead_mm3=round(bead))
    return wall


def check_flare_back():
    """the back of the flower (support cones, thinned edge) must stay BACK_WALL_MIN behind its acoustic surface everywhere
    from the seam to the outline; one eighth of the turn, the rest is its mirror image"""
    worst = (99.0, None)
    for d in np.arange(0.0, 45.01, 0.5):
        th = radians(d)
        r = np.arange(es.R_SEAM, float(rim_r(th)) + 1e-9, 0.25)
        w = back_y(r, np.full(len(r), th)) - front_y(r, np.full(len(r), th))
        i = int(np.argmin(w))
        if w[i] < worst[0]:
            worst = (float(w[i]), (float(d), float(r[i])))
    if worst[0] < BACK_WALL_MIN:
        raise RuntimeError('behind the waveguide: only %.2f mm between its surface and its back at %.1f deg, r %.1f (need %.1f)'
                           % (worst[0], worst[1][0], worst[1][1], BACK_WALL_MIN))
    return dict(min_mm=round(worst[0], 2), at_deg=worst[1][0], at_r=round(worst[1][1], 1))


# ============================== build ==============================
def bend_out_point(th, off=0.0, x=0.0):
    """rear lower bend: its outer surface at angle th (0 = top, pi = bottom) and lateral position x (the section's
    superellipse pulls it towards the pivot away from the centre plane), moved off mm inwards"""
    t = smooth(th / pi)
    b, n = lerp(B2, B1, t), lerp(N2, N1, t)
    wb = WALL + (FLOOR - WALL) * smooth((th - 0.75 * pi) / (0.25 * pi))
    f = (1.0 - min(abs(x) / (duct_a('rear_bend', th / pi) + WALL), 1.0) ** n) ** (1.0 / n)
    ro = R0 + b + (b + wb) * f - off
    return (YR + ro * sin(th), PVR_Z + ro * cos(th))


def bend_th(target, idx, off, x=0.0):
    """angle in [pi/2, pi] where coordinate idx (0 = y, 1 = z) of bend_out_point equals target (both fall with th)"""
    lo, hi = 0.5 * pi, pi
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if bend_out_point(mid, off, x)[idx] > target else (lo, mid)
    return 0.5 * (lo + hi)


def tray_z(x, k, a, b):
    """underside of the tray: run 1's lower curve (exponent N1) as a function of a plan 'radius' s that adds the
    rounding of the rear end (k = how far into it, 0 to 1)"""
    s = ((abs(x) / a) ** TRAY_PLAN_N + k ** TRAY_PLAN_N) ** (1.0 / TRAY_PLAN_N)
    return FLOOR + B1 - b * (1.0 - min(s, 1.0) ** N1) ** (1.0 / N1)


def tray_solid(name, a, bt, bb, c, rim, y0):
    """the pipe's lower part below z = rim, from y0 straight back to TRAY_YR, then rounded off over c. The straight part
    is exactly run 1's section polygon (the same outline points, cut at the rim), so pipe and tray are one surface with
    no seam where they meet (2026-12-08: two differently faceted surfaces showed a shift). The rounded end
    narrows that polygon in plan."""
    zc = FLOOR + B1
    pts = se_outline(a, bt, bb, N1)
    base = []                                     # left rim crossing, the points under the rim, right rim crossing
    for i in range(len(pts)):
        p, q = pts[i], pts[(i + 1) % len(pts)]
        zp, zq = zc + p[1], zc + q[1]
        if zp <= rim:
            base.append((p[0], zp, False))
        if (zp - rim) * (zq - rim) < 0:
            f = (rim - zp) / (zq - zp)
            base.append((lerp(p[0], q[0], f), rim, True))
    s_rim = (1.0 - ((zc - rim) / bb) ** N1) ** (1.0 / N1)
    rings = [[(x, y, z) for (x, z, _) in base] for y in (y0, TRAY_YR)]
    for j in range(1, 48):
        k = s_rim * sin(0.5 * pi * j / 48)
        w = (s_rim ** TRAY_PLAN_N - k ** TRAY_PLAN_N) ** (1.0 / TRAY_PLAN_N) / s_rim
        rings.append([(x * w, TRAY_YR + c * k, rim if on_rim else min(tray_z(x * w, k, a, bb), rim)) for (x, z, on_rim) in base])
    return sweep_mesh(name, rings)


def tray_end_slope(cutter):
    """cut the tray's inner solid back so that the inside of the tray's rear end leans 45 degrees, from the rim's
    inner edge down to the floor, all the way round the end. Upright, that wall was the highest ledge of the whole
    print (rear end up; up to 4 mm deep at 484 mm), and the slicer stood two support trees from the bed to it (slicer
    check, 2026-12-10). The outside of the tray does not change: only the cutter does."""
    bvh = part_bvh(cutter)
    rings, x = [], -(A_REAR + 2.0)
    while x <= A_REAR + 2.0:
        h = bvh.ray_cast(Vector((x, TRAY_YR - 5.0, TRAY_RIM)), Vector((0.0, 1.0, 0.0)), 200.0)
        if h[0] is not None and h[0].y > TRAY_YR + 1.0:
            y = h[0].y                            # the rim's inner edge here; keep what lies behind y - (TRAY_RIM - z)
            rings.append([(x, y - 12.0, TRAY_RIM - 12.0), (x, y + 3.0, TRAY_RIM + 3.0), (x, y + 60.0, TRAY_RIM + 3.0), (x, y + 60.0, TRAY_RIM - 12.0)])
        x += 1.5
    if len(rings) < 60:
        raise RuntimeError("tray: the inner solid's rear end was found at only %d stations" % len(rings))
    boolean(cutter, sweep_mesh('tray_slope', rings), 'DIFFERENCE')
    return dict(stations=len(rings), half_width_x=round(rings[-1][0][0], 1), rim_inner_edge_y_mid=round(rings[len(rings) // 2][1][1] - 3.0, 2), lean_deg=45.0)


def arrow_peak(boxes, e, z_lo, z_hi):
    """lowest peak (y, z) of an arrow's centre line whose two 45-degree legs (half-width e along y) pass behind the
    boxes [(rear face y, lowest z, highest z)] with ARROW_CLEAR to spare; legs run from z_lo and z_hi to the peak"""
    best = None
    zp = z_lo + 8.0
    while zp <= z_hi - 8.0:
        yp = -1e9
        for (yr, z0, z1) in boxes:
            if z0 < zp:                           # the lower leg passes the box's lower rear edge
                yp = max(yp, yr + ARROW_CLEAR + e + zp - max(z0, z_lo))
            if z1 > zp:                           # the upper leg passes its upper rear edge
                yp = max(yp, yr + ARROW_CLEAR + e + min(z1, z_hi) - zp)
        if best is None or yp < best[0] - 1e-9:
            best = (yp, zp)
        zp += 0.05
    return best


def rear_arrow():
    """peak of the four rear arrows (the same for all, so the bay looks regular): behind every board part over its
    whole movement, from its place at rest up to BOARD_LIFT"""
    if 'rear' not in _ARROW:
        boxes = []
        for part in BAY_ROOM:
            lo, hi = room_box(part, 0.0, 0.5), room_box(part, BOARD_LIFT, 0.5)
            boxes.append((lo[3], lo[4], hi[5]))
        _ARROW['rear'] = arrow_peak(boxes, ARROW_T / sqrt(2.0), FLOOR - 1.0, WINDOW_TOP)
    return _ARROW['rear']


def pad_arrow():
    """peak of the rear arrows over the pads: behind the board as it slides past, raised (it never comes down there). Further
    forward than the others, so they stay inside the tray's rounded corners"""
    if 'pad' not in _ARROW:
        boxes = [(b[3], b[4], b[5]) for b in (room_box(part, BOARD_LIFT, 0.5) for part in BAY_ROOM)]
        _ARROW['pad'] = arrow_peak(boxes, ARROW_T / sqrt(2.0), FLOOR - 1.0, WINDOW_TOP)
    return _ARROW['pad']


def bridge_outlines(xw=0.0, peak=None):
    """(y, z) outlines of one portal bridge: the front leg under the bend, and the beam over the board with the rear
    arrow that stands in for its post (see rear_arrow). The window between them runs from the floor to WINDOW_TOP,
    2 mm clear of the board in front. Where they meet the bend they reach 2 mm into its wall at lateral position xw
    (the bridge's outer face, where the bend's surface lies furthest in): sized on the centre line they stopped up
    to 0.6 mm short (shape audit, 2026-12-08)."""
    v0 = min(p[3] for p in BAY_ROOM); v1 = max(p[4] for p in BAY_ROOM)
    y_wf, y_wr = ROOM_Y + v0 - 2.0, ROOM_Y + v1 + 2.0
    zb = FLOOR - 1.0
    tha, thf = bend_th(zb, 1, 2.0, xw), bend_th(y_wf, 0, 2.0, xw)
    leg = [bend_out_point(thf + (tha - thf) * i / 24, 2.0, xw) for i in range(25)] + [(y_wf, zb)]
    thw, tht = bend_th(WINDOW_TOP, 1, 2.0, xw), bend_th(WINDOW_TOP + BRIDGE_BEAM, 1, 2.0, xw)
    beam = [bend_out_point(thw + (tht - thw) * i / 8, 2.0, xw) for i in range(9)]
    (yp, zp), e, zt = peak or rear_arrow(), ARROW_T / sqrt(2.0), WINDOW_TOP + BRIDGE_BEAM
    beam += [(yp - (zt - zp) + e, zt), (yp, zp + e), (yp, zp - e), (yp - (zp - zb) + e, zb), (yp - (zp - zb) - e, zb),
             (yp - e, zp), (yp - (WINDOW_TOP - zp) - e, WINDOW_TOP)]      # upper leg, flat tip, lower leg, and back inside
    return leg, beam, (y_wf, y_wr)


def arrow_across(name, xa, xb, ya, z0, z1):
    """an arrow from one bridge to the next, level in the model (z0 to z1): two arms at 45 degrees that leave the
    bridges' centre planes (xa, xb) at y = ya and meet half-way. In print (rear end up) both arms climb."""
    e = BAY_ARM_T / sqrt(2.0)
    xm, h = (xa + xb) / 2, (xb - xa) / 2
    poly = [(xa, ya - e), (xm, ya + h - e), (xb, ya - e), (xb, ya + e), (xm, ya + h + e), (xa, ya + e)]
    return plate_mesh(name, poly, (0.0, 0.0, (z0 + z1) / 2), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), z1 - z0)


def bay_bars(body):
    """the guard bars (see BAY_RAIL_Z): two rows of arrows across at beam height, the side rail, and the middle
    arrow between the RCA sockets. Every end lies inside a bridge or the floor."""
    Ux, Vx, Wx = (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0)
    xf = max(BRIDGE_X) + BRIDGE_T / 2            # the outer bridges' outer faces
    xo = xf - BAY_BAR_IN
    leg, _, (y_wf, y_wr) = bridge_outlines(xf)
    z0, z1 = BAY_RAIL_Z
    if leg[0][1] < z1 + 2.0:                     # the front leg's edge at the window must reach above the side rail
        raise RuntimeError('bay: the front leg ends at z %.1f, below the side rail (%.1f)' % (leg[0][1], z1))
    zb = FLOOR - 1.0
    (yp, zp), ea, em = rear_arrow(), ARROW_T / sqrt(2.0), BAY_ARM_T / sqrt(2.0)
    pts = {}
    # two rows of arrows across, inside the beams' height
    za, zc = WINDOW_TOP + BAY_BAR_IN, WINDOW_TOP + BRIDGE_BEAM - BAY_BAR_IN
    leave = lambda peak: peak[0] - (zc - peak[1]) + ea - 0.5 - (BRIDGE_T / 2 - em)      # the arms' undersides leave the beams on solid plastic
    y_rear, (ypo, zpo) = leave((yp, zp)), pad_arrow()
    xs = sorted(BRIDGE_X)
    spans = [(xa, xb, y_rear) for xa, xb in zip(xs, xs[1:])] + [(-POD_X, xs[0], leave((ypo, zpo))), (xs[-1], POD_X, leave((ypo, zpo)))]
    for row in ('front', 'rear'):
        for k, (xa, xb, yr) in enumerate(spans):
            ya = BAY_TOP_Y if row == 'front' else yr
            boolean(body, arrow_across('bay_arrow_%s%d' % (row, k), xa, xb, ya, za, zc), 'UNION')
            h = (xb - xa) / 2
            for f in (0.25, 0.5, 0.75, 1.0):
                pts.setdefault('arrows across, %s row' % row, []).extend(
                    [(xa + f * h, ya + f * h - (0.5 * em if f == 1.0 else 0.0), (za + zc) / 2),
                     (xb - f * h, ya + f * h - (0.5 * em if f == 1.0 else 0.0), (za + zc) / 2)])
    # the side rail, into the left rear arrow's upper leg
    zr0, zr1 = z0 + BAY_BAR_IN, z1 - BAY_BAR_IN
    y_end = yp - ((zr0 + zr1) / 2 - zp)
    boolean(body, plate_mesh('bay_side_rail', [(y_wf - 2.0, zr0), (y_end, zr0), (y_end, zr1), (y_wf - 2.0, zr1)],
                             (-xo + BAY_SIDE_T / 2, 0.0, 0.0), Ux, Vx, Wx, BAY_SIDE_T), 'UNION')
    pts['side rail'] = [(-xo + BAY_SIDE_T / 2, lerp(y_wf, y_end - 1.0, f), (zr0 + zr1) / 2) for f in (0.1, 0.3, 0.5, 0.7, 0.9)]
    # the middle arrow: behind the front RCA socket, its tip under the rear one
    rca = sorted((room_box(p_, 0.0, 0.5), room_box(p_, BOARD_LIFT, 0.5)) for p_ in BAY_ROOM if p_[0].startswith('RCA input'))
    (f_lo, f_hi), (r_lo, _) = rca[0], rca[-1]
    z2 = (zb + WINDOW_TOP) / 2                    # symmetric looks better; give the peak what that costs
    y_min = max(f_lo[3] + ARROW_CLEAR + em + z2 - max(f_lo[4], zb), f_lo[3] + ARROW_CLEAR + em + min(f_hi[5], WINDOW_TOP) - z2)
    y_max = r_lo[2] - ARROW_CLEAR
    if y_max < y_min:
        raise RuntimeError('bay: no room for the middle arrow between the RCA sockets (%.1f to %.1f)' % (y_min, y_max))
    y2, zt2 = (y_min + y_max) / 2, WINDOW_TOP + 1.0
    mid = [(y2 - (zt2 - z2) + em, zt2), (y2, z2 + em), (y2, z2 - em), (y2 - (z2 - zb) + em, zb), (y2 - (z2 - zb) - em, zb),
           (y2 - em, z2), (y2 - (zt2 - z2) - em, zt2)]
    boolean(body, plate_mesh('bay_middle_arrow', mid, (-xo + BAY_SIDE_T / 2, 0.0, 0.0), Ux, Vx, Wx, BAY_SIDE_T - 2 * BAY_BAR_IN), 'UNION')
    pts['middle arrow'] = [(-xo + BAY_SIDE_T / 2, y2 - abs(z - z2) - (0.5 * em if z == z2 else 0.0), z) for z in (16.0, 24.0, z2, 46.0, 58.0)]
    for x0 in BRIDGE_X:                          # the rear arrows are part of the bridges' outlines
        pts.setdefault('rear arrows', []).extend((x0, yp - abs(z - zp) - (0.5 * ea if z == zp else 0.0), z) for z in (14.0, 24.0, zp, 44.0, 56.0))
    for x0 in (-POD_X, POD_X):                   # over the pads: the rib on the floor, round the arrow's lower leg, its end upright
        yl = lambda z: ypo - (zpo - z)
        boolean(body, plate_mesh('pad_rib%d' % (x0 > 0), [(y_wf - 3.0, zb), (yl(PAD_RIB_TOP), zb), (yl(PAD_RIB_TOP), PAD_RIB_TOP), (y_wf - 3.0, PAD_RIB_TOP)],
                                 (x0, 0.0, 0.0), Ux, Vx, Wx, PAD_RIB_T), 'UNION')
        pts.setdefault('rear arrows over the pads', []).extend((x0, ypo - abs(z - zpo) - (0.5 * ea if z == zpo else 0.0), z) for z in (14.0, 24.0, zpo, 44.0, 56.0))
        pts.setdefault('ribs to the pads', []).extend((x0 + dx, lerp(y_wf, yl(PAD_RIB_TOP) - 3.0, f), PAD_RIB_TOP - 1.0) for f in (0.0, 0.25, 0.5, 0.75, 1.0) for dx in (-3.0, 3.0))
    BAY_BARS.clear(); BAY_BARS.update(pts)
    BAY_INFO.update(rear_arrow_peak_yz=[round(yp, 2), round(zp, 2)], pad_arrow_peak_yz=[round(ypo, 2), round(zpo, 2)], pad_rib_mm=[PAD_RIB_T, PAD_RIB_TOP], rear_arrow_tip_y=round(yp, 2), middle_arrow_peak_yz=[round(y2, 2), round(z2, 2)],
                    middle_arrow_room_y=[round(y_min, 2), round(y_max, 2)], side_rail_z=[zr0, zr1], side_rail_y=[round(y_wf - 2.0, 2), round(y_end, 2)],
                    arrows_across_z=[za, zc], arrows_across_leave_beams_at_y=[BAY_TOP_Y, round(y_rear, 2)],
                    arrows_across_tips_y=[round(ya + (xs[1] - xs[0]) / 2 + em, 2) for ya in (BAY_TOP_Y, y_rear)], legs_deg_in_print=45.0)


def board_box(part, lift=0.0, grow=0.0):
    """speaker-frame box (x0, x1, y0, y1, z0, z1) of one board part"""
    _, u0, u1, v0, v1, w0, w1 = part
    zt = BOARD_Z + BOARD_T + lift
    return (u0 - BOARD_U0 - grow, u1 - BOARD_U0 + grow, BOARD_Y + v0 - grow, BOARD_Y + v1 + grow, zt + w0 - grow, zt + w1 + grow)


def board_holes_xy():
    return [(u - BOARD_U0, BOARD_Y + v) for (u, v) in BOARD_HOLES]


def room_box(part, lift=0.0, grow=0.0):
    """speaker-frame box of one part of the bay's room (BAY_ROOM, the TSA7804 the bay was built round)"""
    _, u0, u1, v0, v1, w0, w1 = part
    zt = BOARD_Z + ROOM_T + lift
    return (u0 - ROOM_U0 - grow, u1 - ROOM_U0 + grow, ROOM_Y + v0 - grow, ROOM_Y + v1 + grow, zt + w0 - grow, zt + w1 + grow)



def drop_outline(x, y, r, sgn, flat=None, point=None, n=32):
    """a circle with a point on one side (sgn -1: towards the front, +1: towards the rear), its two faces at 45
    degrees: the slicers' teardrop. flat: the point is cut off level this far from the centre. point: the point lies
    this far from the centre (further than the teardrop's own r * sqrt 2: steeper faces)."""
    pts, mid = [], 90.0 if sgn > 0 else 270.0
    for i in range(n):
        d = 360.0 * i / n
        if mid - 45.0 < d < mid + 45.0:
            if abs(d - mid) < 1e-9:
                if flat is None:
                    pts.append((x, y + sgn * (r * sqrt(2.0) if point is None else point)))
                else:
                    w = r * sqrt(2.0) - flat
                    pts += [(x + sgn * w, y + sgn * flat), (x - sgn * w, y + sgn * flat)]
            continue
        pts.append((x + r * cos(radians(d)), y + r * sin(radians(d))))
    return pts


def board_boss(body, name, x, y, r, z0, z1):
    """a round boss for the board that prints without support, rear end up, where it lies level:
     - under it a keel towards the front, two faces at 45 degrees (the slicer's teardrop, turned inside out);
     - the keel's edge does not hang level either: it leaves the floor further forward and climbs to the boss at 45
       degrees, so the keel is a gusset (a level edge, held at one end only, got a support tree 460 mm tall in the
       third slicer run);
     - the last BOSS_NECK under the board the boss is a thinner neck, whose own keel stays inside
       BOARD_HOLE_KEEPOUT (the board is free of parts only that close to a hole) and is cut back by a 45-degree
       face from the big keel's end, which leaves a flat 0.5 mm deep on the neck's front at the very top. (Moving
       only the keel's edge back made two nearly level triangles, and the slicer propped them: fourth run.)"""
    zk = z1 - BOSS_NECK
    big = [[(u, v, z) for (u, v) in drop_outline(x, y, r, -1.0, point=r * sqrt(2.0) + (zk - z))] for z in (z0, zk)]
    boolean(body, sweep_mesh(name, big), 'UNION')
    rn = min(r - 0.3, BOARD_HOLE_KEEPOUT / sqrt(2.0) - 0.05)
    f0 = rn * sqrt(2.0) - 0.2                     # the keel's edge as a flat 0.4 mm wide, so every ring has the same corners
    lo, hi = drop_outline(x, y, rn, -1.0, flat=f0), drop_outline(x, y, rn, -1.0, flat=f0 - BOSS_NECK)
    neck = [[(u, v, zk - 1.0) for (u, v) in lo], [(u, v, zk) for (u, v) in lo], [(u, v, z1) for (u, v) in hi]]
    boolean(body, sweep_mesh(name + '_neck', neck), 'UNION')


def cylinder(name, x, y, r, z0, z1, n=32):
    return sweep_mesh(name, [[(x + r * cos(2 * pi * i / n), y + r * sin(2 * pi * i / n), z) for i in range(n)] for z in (z0, z1)])


def pod_solid(name, x, y, ay, ax, z0, z1, grow_y=1.0):
    """oval pod from z0 up to z1; its front and back faces lean at 45 degrees (they print without support, mouth down).
    grow_y -1: longer at z0 than at z1, for the pad pocket cut into it from below, whose end walls then lean the same
    way (upright they were ledges 1 mm deep, and the slicer stood a tree 465 mm tall under each rear one)"""
    rings = []
    for z in (z0, z1):
        g = grow_y * (z - z0)
        rings.append([(x + ax * cos(2 * pi * i / 48), y + (ay + g) * sin(2 * pi * i / 48), z) for i in range(48)])
    return sweep_mesh(name, rings)


def check_board(body):
    """the board in its place, sliding in raised from either side, and dropping onto its pins: nothing of the body may
    be inside any part's box (0.5 mm grown). Points within the hole keep-out are excused at rest and while it drops
    (the pins go through the holes there). Raises if the board cannot go in from the open side (BAY_OPEN_SIDE; the
    guard bars close the other), if a plug has no room, or if a guard bar is not there."""
    t = part_bvh(body)
    holes = board_holes_xy()
    supports = []
    for hx, hy in holes:                          # a pin under each front hole, a boss with its insert's hole under each rear one
        if hy < BOARD_Y:
            ok = is_inside(t, Vector((hx, hy, BOARD_Z + BOARD_PIN_H / 2)))
        else:
            ok = is_inside(t, Vector((hx + BOARD_INSERT_D / 2 + 1.0, hy, BOARD_Z - 1.0))) and not is_inside(t, Vector((hx, hy, BOARD_Z - 1.0)))
        if not ok:
            raise RuntimeError('board: no pin or screw boss under the hole at (%.1f, %.1f)' % (hx, hy))
        supports.append('pin' if hy < BOARD_Y else 'boss with insert')
    pads = {}
    for name, pu, pv, hu, hv in amp.PADS:       # solder under the board inside the holes' keep-out, which the box check excuses
        x0, y0, near = pu - BOARD_U0, BOARD_Y + pv, 99.0
        for q in (Vector((x0 + hu * (i / 3 - 1), y0 + hv * (j / 2 - 1), BOARD_Z - dz)) for i in range(7) for j in range(5) for dz in (0.05, 0.5, 1.0, 1.4)):
            if is_inside(t, q):
                raise RuntimeError('board: the solder of the %s at (%.1f, %.1f, %.1f) is inside the body' % (name, q.x, q.y, q.z))
            near = min(near, t.find_nearest(q)[3])
        if near < BOARD_PAD_CLEAR:
            raise RuntimeError('board: the solder of the %s comes %.2f mm from the body' % (name, near))
        pads[name] = round(near, 2)

    def clashes(box, excuse_holes, step=2.5):
        x0, x1, y0, y1, z0, z1 = box
        nx, ny, nz = (max(1, int(ceil_((b - a) / step))) for a, b in ((x0, x1), (y0, y1), (z0, z1)))
        bad = 0; first = None
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            for j in range(ny + 1):
                y = y0 + (y1 - y0) * j / ny
                if excuse_holes and any((x - hx) ** 2 + (y - hy) ** 2 < BOARD_HOLE_KEEPOUT ** 2 for hx, hy in holes):
                    continue
                for k in range(nz + 1):
                    q = Vector((x, y, z0 + (z1 - z0) * k / nz))
                    if is_inside(t, q):
                        bad += 1; first = first or [round(c, 1) for c in q]
        return bad, first

    rest = {}
    for part in BOARD_PARTS:
        n, w = clashes(board_box(part, 0.0, 0.5), True)
        if n:
            raise RuntimeError('board at rest: %s clashes with the body (%d points, e.g. %s)' % (part[0], n, w))
        lo, hi = board_box(part, 0.0, 0.5), board_box(part, BOARD_LIFT, 0.5)
        n, w = clashes((lo[0], lo[1], lo[2], lo[3], lo[4], hi[5]), True)
        if n:
            raise RuntimeError('board dropping onto its pins: %s clashes (%d points, e.g. %s)' % (part[0], n, w))
    sides = {}
    for side, far in (('+x', A_REAR + 45.0), ('-x', -A_REAR - 45.0)):
        worst = None
        for part in BOARD_PARTS:
            b = board_box(part, BOARD_LIFT, 0.5)
            box = (b[0], far, b[2], b[3], b[4], b[5]) if far > 0 else (far, b[1], b[2], b[3], b[4], b[5])
            n, w = clashes(box, False, 3.0)
            if n and worst is None:
                worst = '%s at %s' % (part[0], w)
        sides[side] = 'clear' if worst is None else 'blocked: ' + worst
    if sides[BAY_OPEN_SIDE] != 'clear':
        raise RuntimeError('the board cannot slide in from the open side (%s): %s' % (BAY_OPEN_SIDE, sides))
    shut = [k for k in sides if k != BAY_OPEN_SIDE]
    if any(sides[k] == 'clear' for k in shut):
        raise RuntimeError('the guard bars no longer close the other side: %s' % sides)
    access = {}
    for part in BOARD_ACCESS:
        n, w = clashes(board_box(part), False, 2.0)
        if n:
            raise RuntimeError('board: no room for the %s (%d points blocked, e.g. %s)' % (part[0], n, w))
        access[part[0].strip()] = 'clear'
    bars = {}
    for nm, pts in BAY_BARS.items():              # solid at points along every bar's centre line
        for q in pts:
            if not is_inside(t, Vector(q)):
                raise RuntimeError('bay: the %s is not solid at %s' % (nm, [round(c, 1) for c in q]))
        bars[nm] = len(pts)
    top_of = lambda names, lift: max(room_box(p_, lift)[5] for p_ in BAY_ROOM if p_[0].strip() in names)
    spare = {}                                    # room above each part, at rest and raised over its way in: the heights are estimates
    for part in BOARD_PARTS:
        for lift, x_end in ((0.0, None), (BOARD_LIFT, A_REAR + 45.0)):
            x0, x1, y0, y1, _, z1 = board_box(part, lift)
            xs = [x0 + (x1 - x0) * i / max(1, int(ceil_((x1 - x0) / 5.0))) for i in range(int(ceil_((x1 - x0) / 5.0)) + 1)]
            if x_end is not None:
                xs += [x1 + 5.0 * i for i in range(1, int((x_end - x1) / 5.0) + 1)]
            ys = [y0 + (y1 - y0) * j / max(1, int(ceil_((y1 - y0) / 5.0))) for j in range(int(ceil_((y1 - y0) / 5.0)) + 1)]
            for x in xs:
                for y in ys:
                    if not lift and any((x - hx) ** 2 + (y - hy) ** 2 < BOARD_HOLE_KEEPOUT ** 2 for hx, hy in holes):
                        continue                  # the pins come up through the holes there
                    h = t.ray_cast(Vector((x, y, z1)), Vector((0.0, 0.0, 1.0)), 500.0)
                    if h[0] is not None:
                        key = ('raised, on the way in' if lift else 'at rest')
                        if key not in spare or h[3] < spare[key][0]:
                            spare[key] = (h[3], part[0])
    guard = dict(solid_at_points=bars, open_side=BAY_OPEN_SIDE,
                 side_rail_above_raised_rca_mm=round(BAY_INFO['side_rail_z'][0] - top_of(('RCA input L', 'RCA input R'), BOARD_LIFT), 2),
                 arrows_across_above_raised_heatsink_mm=round(BAY_INFO['arrows_across_z'][0] - top_of(('heatsink',), BOARD_LIFT), 2),
                 spans_across_mm=[round(b - a - BRIDGE_T, 1) for a, b in zip(sorted(BRIDGE_X), sorted(BRIDGE_X)[1:])], **BAY_INFO)
    zs = [board_box(p)[4] for p in BOARD_PARTS]
    return dict(model='TinySine TSA7802B', slide_in=sides, connector_access=access, guard_bars=guard, rest_underside_z=BOARD_Z, pad_clearance_mm=pads,
                lowest_part_z=round(min(zs), 2), lift_mm=BOARD_LIFT, holes=[[round(c, 1) for c in h] for h in holes], hole_supports=supports,
                spare_above_mm={k: dict(mm=round(v[0], 1), part=v[1]) for k, v in spare.items()})


def ceil_(v):
    return int(math.ceil(v - 1e-9))


def check_pods(body):
    """the pods' faces are the lowest part of the body, flat and level; the pocket floors lie PAD_POCKET above them;
    the belly clears the floor (pads standing PAD_T - PAD_POCKET proud) everywhere else"""
    t = part_bvh(body)
    out = []
    ax, ay = PAD_W / 2 + PAD_CLEAR + POD_RIM, PAD_L / 2 + PAD_CLEAR + POD_RIM
    for x in (-POD_X, POD_X):
        for y in POD_Y:
            rim = []
            for k in range(16):
                q = Vector((x + (ax - 1.0) * cos(2 * pi * k / 16), y + (ay - 0.5) * sin(2 * pi * k / 16), -50.0))   # the rim is 1 mm wide at its ends
                h = t.ray_cast(q, Vector((0.0, 0.0, 1.0)), 100.0)
                rim.append(h[0].z if h[0] is not None else 99.0)
            h = t.ray_cast(Vector((x, y, -50.0)), Vector((0.0, 0.0, 1.0)), 100.0)
            pocket = h[0].z if h[0] is not None else 99.0
            if max(abs(r + POD_DROP) for r in rim) > 0.05 or abs(pocket - (PAD_POCKET - POD_DROP)) > 0.05:
                raise RuntimeError('pod (%.0f, %.0f): face at %s, pocket floor at %.2f' % (x, y, [round(r, 2) for r in rim], pocket))
            out.append(dict(x=x, y=y, face_z=round(sum(rim) / 16, 3), pocket_floor_z=round(pocket, 3)))
    bm = bmesh.new(); bm.from_mesh(body.data)
    belly = min(v.co.z for v in bm.verts if all(((v.co.x - x) / (ax + 3.0)) ** 2 + ((v.co.y - y) / (ay + 3.0 + POD_TOP + POD_DROP)) ** 2 > 1.0
                                              for x in (-POD_X, POD_X) for y in POD_Y))
    bm.free()
    floor_z = -POD_DROP - (PAD_T - PAD_POCKET)
    if belly - floor_z < 2.0:
        raise RuntimeError('belly only %.2f mm above the floor' % (belly - floor_z))
    return dict(pods=out, floor_z=floor_z, belly_lowest_z=round(belly, 2), belly_clearance_mm=round(belly - floor_z, 2))


def handle_path():
    """the bow's centre line on the right side (x, z), from the lower root inside the cap's leg, out round the hand
    opening, to the upper root; and the rail width at each point"""
    A, B, n = HANDLE_GAP + HANDLE_W / 2, HANDLE_ROOT_Z, HANDLE_N
    dense = []
    for k in range(2001):
        t = -0.5 * pi + pi * k / 2000
        c, s_ = cos(t), sin(t)
        dense.append((COLLAR_R + A * abs(c) ** (2 / n), ZMID + B * copysign(abs(s_) ** (2 / n), s_)))
    arc = [0.0]
    for i in range(1, len(dense)):
        arc.append(arc[-1] + sqrt((dense[i][0] - dense[i - 1][0]) ** 2 + (dense[i][1] - dense[i - 1][1]) ** 2))
    L = arc[-1]
    pts = []
    m = int(L / 2.0)
    for k in range(m + 1):                         # resampled every ~2 mm of rail
        sk = L * k / m
        i = min(bisect.bisect_left(arc, sk), len(arc) - 1)
        i = max(i, 1)
        f = (sk - arc[i - 1]) / (arc[i] - arc[i - 1]) if arc[i] > arc[i - 1] else 0.0
        x = dense[i - 1][0] + f * (dense[i][0] - dense[i - 1][0]); z = dense[i - 1][1] + f * (dense[i][1] - dense[i - 1][1])
        dend = min(sk, L - sk)
        w = HANDLE_W_ROOT - (HANDLE_W_ROOT - HANDLE_W) * smooth(dend / HANDLE_FLARE)
        pts.append((x, z, w))
    lo = [(x, ZMID - B, HANDLE_W_ROOT) for x in (HANDLE_ROOT_X, 0.5 * (HANDLE_ROOT_X + COLLAR_R))]
    hi = [(x, ZMID + B, HANDLE_W_ROOT) for x in (0.5 * (HANDLE_ROOT_X + COLLAR_R), HANDLE_ROOT_X)]
    return lo + pts[1:-1] + hi, L


def handle_section(w):
    """the rail's section [(u across, v back from the joint plane)]: flat front with 45-degree edge breaks, straight
    sides, a fully rounded back"""
    e, h = HANDLE_EDGE, w / 2
    vb = max(e + 0.5, HANDLE_D - h)
    rv = HANDLE_D - vb
    sec = [(-h + e, 0.0), (h - e, 0.0), (h, e)]
    sec += [(h * cos(pi * k / 24), vb + rv * sin(pi * k / 24)) for k in range(25)]
    sec += [(-h, e)]
    return sec


def handle_bow(sx):
    """one handle (sx = +1 right, -1 left): the section swept along handle_path()"""
    path, _ = handle_path()
    rings = []
    for i, (x, z, w) in enumerate(path):
        xa, za = path[max(i - 1, 0)][:2]; xb, zb = path[min(i + 1, len(path) - 1)][:2]
        tx, tz = xb - xa, zb - za
        ln = sqrt(tx * tx + tz * tz)
        nx, nz = tz / ln, -tx / ln                 # in the bow's plane, across the rail
        rings.append([(sx * (x + u * nx), YJC + v, z + u * nz) for (u, v) in handle_section(w)])
    return sweep_mesh('handle', rings)


def handle_opening():
    """the hand opening on the right side, as [(z, x_inner)]: the rail's inner edge, sampled along z"""
    path, _ = handle_path()
    edge = []
    for i in range(1, len(path) - 1):
        x, z, w = path[i]
        xa, za = path[i - 1][:2]; xb, zb = path[i + 1][:2]
        tx, tz = xb - xa, zb - za
        ln = sqrt(tx * tx + tz * tz)
        nx, nz = tz / ln, -tx / ln
        if nx > 0:
            nx, nz = -nx, -nz                      # towards the flange
        edge.append((z + nz * w / 2, x + nx * w / 2))
    return sorted(e for e in edge if e[1] > COLLAR_R)


def check_handles(parts):
    """the hand goes through each opening and round the grip: rays along Y through the opening (from 40 mm in front
    of the joint plane to 40 mm behind the rail), and in front of and behind the grip, meet nothing of any part.
    Also reports the opening and grip sizes."""
    trees = {o.name: part_bvh(o) for o in parts}
    edge = handle_opening()
    zs = [z for (z, _) in edge]
    def x_in(z):
        i = min(max(bisect.bisect_left(zs, z), 1), len(zs) - 1)
        (z0, x0), (z1, x1) = edge[i - 1], edge[i]
        return x0 + (x1 - x0) * (z - z0) / (z1 - z0) if z1 > z0 else x0
    open_30 = [z for z in range(int(zs[0]), int(zs[-1]) + 1) if x_in(z) - COLLAR_R >= 30.0]
    res = dict(opening_max_mm=round(max(x for (_, x) in edge) - COLLAR_R, 1),
               opening_len_at_30mm_room=(open_30[-1] - open_30[0]) if open_30 else 0,
               opening_len_at_flange=round(zs[-1] - zs[0], 1),
               grip_mm=[HANDLE_W, HANDLE_D], outer_x=round(COLLAR_R + HANDLE_GAP + HANDLE_W, 1))
    if res['opening_len_at_30mm_room'] < 100:
        raise RuntimeError('handle opening has only %d mm with 30 mm of room' % res['opening_len_at_30mm_room'])
    xg0, xg1 = COLLAR_R + HANDLE_GAP + 3.0, COLLAR_R + HANDLE_GAP + HANDLE_W - 3.0
    for sx in (1.0, -1.0):
        n = 0
        for z in range(int(zs[0]) + 3, int(zs[-1]) - 2, 4):
            xi = x_in(z)
            if xi - COLLAR_R < 12.0:
                continue
            for k in range(6):
                x = COLLAR_R + 3.0 + (xi - 3.0 - COLLAR_R - 3.0) * k / 5
                for pn, t in trees.items():
                    h = t.ray_cast(Vector((sx * x, YJC - 40.0, z)), Vector((0.0, 1.0, 0.0)), HANDLE_D + 80.0)
                    if h[0] is not None:
                        raise RuntimeError('handle %+d opening: blocked by %s at %s' % (sx, pn, [round(c, 1) for c in h[0]]))
                n += 1
        for (nm, y0, y1) in (('in front of the grip', YJC - 40.0, YJC - 0.5), ('behind the grip', YJC + HANDLE_D + 0.5, YJC + HANDLE_D + 40.0)):
            for z in range(int(ZMID - 30), int(ZMID + 31), 5):
                for k in range(5):
                    x = xg0 + (xg1 - xg0) * k / 4
                    for pn, t in trees.items():
                        h = t.ray_cast(Vector((sx * x, y0, z)), Vector((0.0, 1.0, 0.0)), y1 - y0)
                        if h[0] is not None:
                            raise RuntimeError('handle %+d, %s: blocked by %s at %s' % (sx, nm, pn, [round(c, 1) for c in h[0]]))
        res['%+d opening rays clear' % sx] = n
    return res


def crevice_fill(body, crop=None, radius=None):
    """the pipes' outer solid (inside FILL_CROP) closed with a ball of FILL_R and shrunk by FILL_SKIN, as a mesh: its
    union with the pipes adds exactly the fill. The whole closed solid is used, not closed minus pipes, because the
    SDF conversion reads slits under about 1 mm as solid and a difference would leave them open."""
    crop = FILL_CROP if crop is None else crop
    radius = FILL_R if radius is None else radius
    src = bpy.data.objects.new('fill_src', body.data.copy()); bpy.context.scene.collection.objects.link(src)
    bm0 = bmesh.new(); bmesh.ops.create_cube(bm0, size=1.0)
    for v in bm0.verts:
        v.co = Vector([crop[i][0] + (crop[i][1] - crop[i][0]) * (v.co[i] + 0.5) for i in range(3)])
    boolean(src, new_object('fill_crop', bm0), 'INTERSECT')
    shift = Vector((500.0, 500.0, 500.0))         # keeps the grid's origin far from the part
    src.data.transform(Matrix.Translation(shift))
    ng = bpy.data.node_groups.new('closing', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N_, L_ = ng.nodes, ng.links
    gi, go = N_.new('NodeGroupInput'), N_.new('NodeGroupOutput')
    m2s = N_.new('GeometryNodeMeshToSDFGrid')
    m2s.inputs['Voxel Size'].default_value = FILL_VOXEL; m2s.inputs['Band Width'].default_value = 3
    grid = m2s.outputs[0]
    for d in (radius, -radius - FILL_SKIN):        # dilate, then erode a little further
        nd = N_.new('GeometryNodeSDFGridOffset'); nd.inputs['Distance'].default_value = d
        L_.new(grid, nd.inputs['Grid']); grid = nd.outputs[0]
    g2m = N_.new('GeometryNodeGridToMesh'); g2m.inputs['Threshold'].default_value = 0.0
    L_.new(gi.outputs[0], m2s.inputs['Mesh']); L_.new(grid, g2m.inputs['Grid']); L_.new(g2m.outputs[0], go.inputs[0])
    src.modifiers.new('closing', 'NODES').node_group = ng
    me = bpy.data.meshes.new_from_object(src.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.transform(Matrix.Translation(-shift))
    bpy.data.objects.remove(src); bpy.data.node_groups.remove(ng)
    bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    ob = new_object('crevice_fill', bm)
    if nonmanifold(ob):
        raise RuntimeError('fill: %d open edges' % nonmanifold(ob))
    return ob, dict(faces=len(ob.data.polygons))


def tray_gaps(ob, y_end):
    """(x, y, gap) where a vertical ray from inside the tray's floor leaves the floor and meets the rear bend's
    underside again below TRAY_RIM + 6: a 4 mm grid across the tray, every 2 mm from the bend's wall tip to y_end"""
    bvh = part_bvh(ob)
    out = []
    k = int((A_REAR - 3.0) / 4.0)
    for i in range(-k, k + 1):
        x = 4.0 * i + 0.13
        y = YR
        while y <= y_end:
            h1 = bvh.ray_cast(Vector((x, y, FLOOR - 0.5)), Vector((0, 0, 1)), 40.0)
            if h1[0] is not None and h1[0].z < TRAY_RIM + 6.0:
                h2 = bvh.ray_cast(h1[0] + Vector((0, 0, 1e-3)), Vector((0, 0, 1)), 40.0)
                if h2[0] is not None and h2[0].z < TRAY_RIM + 6.0:
                    out.append((round(x, 1), round(y, 1), round(h2[0].z - h1[0].z, 3)))
            y += 2.0
    return out


def pipe_gaps(ob):
    """vertical gaps between the pipes, {(x, y): [(z_bottom, z_top)]}, on a grid over both bends' slits. Only out to
    x = 80, where the pipes' facing walls are still nearly flat, so a vertical gap is their real distance apart;
    further out the walls turn steeply and the slit opens sideways. In front of YF (the crook of the front bend, which
    widens on its way down since version 3) that already happens from about x = 65"""
    t, up, out = part_bvh(ob), Vector((0.0, 0.0, 1.0)), {}
    for x in (0.0, 20.0, 40.0, 60.0, 70.0, 75.0, 80.0):
        for y in range(-60, 181, 4):
            if x > 60.0 and y < YF:
                continue
            z, hits = -20.0, []
            while True:
                h = t.ray_cast(Vector((x, float(y), z)), up, 600.0)
                if h[0] is None:
                    break
                hits.append(h[0].z); z = h[0].z + 0.01
            out[(x, y)] = [(hits[i], hits[i + 1]) for i in range(1, len(hits) - 1, 2) if hits[i] > 60.0]
    return out


def fill_crown(bvh, x):
    """(z, y) of the crown of the fill's arch between run 1's top and the front bend's belly at lateral position x:
    rays in +y (print-up) from in front of the bend; the crown is the furthest first hit, with nearer hits on both
    sides (run 1's top below it, the belly above). z is taken half-way between the two points 2 mm short of it."""
    prof = []
    top = FLOOR + B1 + (B1 + WALL) * (1.0 - min(abs(x) / (A_REAR + WALL), 1.0) ** N1) ** (1.0 / N1)   # run 1's top here
    z = max(FLOOR + 65.0, round(top * 4.0) / 4.0 + 0.25)      # rays below it would run through the duct
    while z <= FLOOR + 132.0:
        h = bvh.ray_cast(Vector((x, YM + 67.0, z)), Vector((0.0, 1.0, 0.0)), 400.0)
        prof.append((z, None if h[0] is None else h[0].y)); z += 0.25
    best = None
    for i in range(4, len(prof) - 4):
        y = prof[i][1]
        if y is None:
            continue
        left = [q[1] for q in prof[max(0, i - 40):i] if q[1] is not None]
        right = [q[1] for q in prof[i + 1:i + 41] if q[1] is not None]
        if left and right and y >= max(left) and y >= max(right) and y - min(left) > 3.0 and y - min(right) > 3.0:
            if best is None or y > prof[best][1]:
                best = i
    if best is None:
        return None
    yc = prof[best][1]
    i0 = i1 = best
    while i0 > 0 and prof[i0][1] is not None and prof[i0][1] > yc - 2.0:
        i0 -= 1
    while i1 < len(prof) - 1 and prof[i1][1] is not None and prof[i1][1] > yc - 2.0:
        i1 += 1
    return 0.5 * (prof[i0][0] + prof[i1][0]), yc, prof


def fill_roof(body):
    """cut the level crown of the fill's arch to a pointed roof (see FILL_ROOF_DEG). The notch is a triangle along
    the arch: its base joins the arch's two points where the slope is the roof's (0.2 mm inside the ball that
    shaped the arch, so the base lies in air), its tip is where their tangents meet. It lies inside the fill: the
    pipes' walls keep their thickness. Raises if the result is not steep enough to print without supports.

    How the roof ends at the sides. The pipes' corners curve away there, so the crown itself climbs (in print) going
    outwards, and less roof is needed: a face that rises by tan(q) across the arch while the tip rises by m along it
    is steep by tan^2 = tan^2(q) + m^2. From the middle outwards the notch's depth therefore shrinks as fast as that
    steepness allows, at most 0.35 mm per mm, and runs out gently. Ways that failed before: ending it square left a
    lowest point in mid-air (2026-12-10), running it straight on till it left the plastic tore a jagged pit into the
    side of the fold (2026-12-12)."""
    bvh = part_bvh(body)
    R, deepest = FILL_R + FILL_SKIN, (FILL_R + FILL_SKIN) * (1.0 / cos(radians(FILL_ROOF_DEG)) - 1.0)
    xs = [2.0 * i for i in range(-54, 55)]
    crown = [fill_crown(bvh, x) for x in xs]
    if any(c is None for c in crown):
        raise RuntimeError('fill roof: no arch found at x %s' % [x for x, c in zip(xs, crown) if c is None])
    z_, y_ = [c[0] for c in crown], [c[1] for c in crown]
    for _ in range(2):                                         # the arch comes from a 0.5 mm grid: smooth its crown line
        for v in (z_, y_):
            v[1:-1] = [(v[i - 1] + 2.0 * v[i] + v[i + 1]) / 4.0 for i in range(1, len(v) - 1)]
    climb = [0.0] + [(y_[i + 1] - y_[i - 1]) / (xs[i + 1] - xs[i - 1]) for i in range(1, len(xs) - 1)] + [0.0]
    mid, depth = len(xs) // 2, [deepest] * len(xs)
    angle = lambda d: math.acos(R / (R + d))                   # of the roof, for a notch this deep
    for sgn in (-1, 1):
        for i in range(mid + sgn, 0 if sgn < 0 else len(xs) - 1, sgn):
            x, m, d = abs(xs[i]), sgn * (climb[i] + climb[i - sgn]) / 2.0, depth[i - sgn]
            need = math.tan(radians(lerp(FILL_ROOF_DEG, FILL_ROOF_SIDE, smooth((x - 30.0) / 45.0))))
            drop = min(0.35, 0.05 + 0.2 * d)
            while drop > 0.0 and hypot(math.tan(angle(max(0.0, d - 2.0 * drop))), m - drop) < need:
                drop -= 0.01
            depth[i] = max(0.0, d - 2.0 * max(0.0, drop))
    q = [angle(d) for d in depth]
    i0 = next(i for i in range(mid, -1, -1) if depth[i] < 0.05) + 1
    i1 = next(i for i in range(mid, len(xs)) if depth[i] < 0.05) - 1
    rings = []
    for i in range(i0, i1 + 1):
        yb, db = y_[i] - R + (R - 0.2) * cos(q[i]), (R - 0.2) * sin(q[i])
        rings.append([(xs[i], yb, z_[i] - db), (xs[i], y_[i] - R + R / cos(q[i]), z_[i]), (xs[i], yb, z_[i] + db)])
    out = lambda ring, dx: [(x + dx, y - 0.5, z) for (x, y, z) in ring]      # ends in air: the crown climbs away from it
    rings = [out(rings[0], -2.0)] + rings + [out(rings[-1], 2.0)]
    for ring in (rings[0], rings[-1]):
        for (x, y, z) in ring:
            h = bvh.ray_cast(Vector((x, YM + 67.0, z)), Vector((0.0, 1.0, 0.0)), 400.0)
            if h[0] is None or h[0].y < y + 0.5:
                raise RuntimeError('fill roof: the notch does not end in air at x %.1f, z %.1f (surface %s, notch %.2f)'
                                   % (x, z, None if h[0] is None else round(h[0].y, 2), y))
    v0 = volume(body)
    boolean(body, sweep_mesh('fill_roof', rings), 'DIFFERENCE')
    bvh = part_bvh(body)
    worst = (90.0, None)                                       # steepness of the underside round the crown, over 1.5 mm each way
    hit = lambda x, z: bvh.ray_cast(Vector((x, YM + 67.0, z)), Vector((0.0, 1.0, 0.0)), 400.0)[0]
    for i in range(i0 - 4, i1 + 5):
        for dz in (-6.0, -4.5, -3.0, -1.7, 1.7, 3.0, 4.5, 6.0):
            x, z = xs[i] + 0.3, z_[i] + dz
            a_, b_, c_, d_ = hit(x - 1.5, z), hit(x + 1.5, z), hit(x, z - 1.5), hit(x, z + 1.5)
            if None in (a_, b_, c_, d_):
                raise RuntimeError('fill roof: nothing found beside the tip at x %.1f' % x)
            steep = math.degrees(atan2(math.hypot((b_.y - a_.y) / 3.0, (d_.y - c_.y) / 3.0), 1.0))
            worst = min(worst, (steep, (round(x, 1), round(dz, 1))))
    if worst[0] < 40.0:
        raise RuntimeError('fill roof: only %.1f degrees steep after the cut at (x, beside the tip) %s' % worst)
    return dict(roof_deg=FILL_ROOF_DEG, roof_measured_min_deg=round(worst[0], 1), roof_min_at=worst[1],
                roof_removed_cm3=round((v0 - volume(body)) / 1000.0, 2), roof_ends_at_x=[xs[i0], xs[i1]])


def check_fill(before, after, added_cm3):
    """wherever the pipes were less than FILL_R apart before, no gap is left; and the fill is a sensible amount"""
    closed = 0
    for key, gaps in before.items():
        for (z0, z1) in gaps:
            if z1 - z0 < FILL_R:
                left = [g for g in after[key] if g[0] < z1 and g[1] > z0]
                if left:
                    raise RuntimeError('fill: a %.1f mm slit is left at x %.0f, y %d, z %.1f' % (z1 - z0, key[0], key[1], z0))
                closed += 1
    if not 50.0 < added_cm3 < 250.0:
        raise RuntimeError('fill: %.1f cm3 added, expected about 100' % added_cm3)
    return dict(added_cm3=round(added_cm3, 1), slits_closed=closed, radius_mm=FILL_R)


def build_head():
    hole_wall = check_seat_pattern()
    flare_back = check_flare_back()
    check_bolt_stack()
    fine = [q * 90 + 45 + e * 0.2 for q in range(4) for e in range(-25, 26)]         # close steps where the point of each rib runs into the bulb
    ths = sorted({round(t, 9) for t in THETAS} | {round(radians(q), 9) for q in list(range(360)) + fine})
    ths = [t for i, t in enumerate(ths) if i == 0 or t - ths[i - 1] > 1e-4]
    cols = [[(y, head_rho(y, r, k, th), k) for y, r, k in head_column(th)] for th in ths]
    head = column_mesh('TL2_Head', cols, ths, Z4, -1.0, ridge=('in', 'out'), field=dict(front=front_y, back=back_y))
    print('head shell: non-manifold', nonmanifold(head), 'volume cm3', round(volume(head) / 1000, 1))
    org = (0.0, 0.0, Z4)

    def radial(theta):           # in-plane radial V and plate normal W for azimuth theta (0 = towards body)
        return (sin(theta), 0.0, -cos(theta)), (cos(theta), 0.0, sin(theta))

    def wall(y, theta):          # inner wall radius at this azimuth
        return head_inner_rho(y, theta)

    U = (0.0, 1.0, 0.0)
    rib_az = [radians(36 + 72 * m) for m in range(5)]
    bar_az = [radians(36 + 24 * m) for m in range(15) if m % 3 != 0]
    # hub
    hub = sweep_mesh('hub', [[(6 * cos(2 * pi * i / 24), y, Z4 + 6 * sin(2 * pi * i / 24)) for i in range(24)] for y in (Y_APEX - 6, Y_APEX + 10)])
    boolean(head, hub, 'UNION')
    # five main ribs: between the cone generator, the bulb wall and a 45-degree lower edge
    for k, th in enumerate(rib_az):
        V, W = radial(th)
        poly = [(Y_APEX - 3.0, 2.0), (Y_CAGE_BASE, wall(Y_CAGE_BASE, th) + 2.0)]
        y = Y_CAGE_BASE + 10.0
        while y < Y_RIB_ANCHOR:
            poly.append((y, wall(y, th) + 2.0)); y += 10.0
        poly += [(Y_RIB_ANCHOR, wall(Y_RIB_ANCHOR, th) + 2.0), (Y_APEX + 8.0, 2.0)]
        boolean(head, holed_plate('rib%d' % k, poly, org, U, V, W, RIB_T, part='head', where=dict(azimuth_deg=round(math.degrees(th), 1))), 'UNION')
    # ten thin bars on the cone
    for k, th in enumerate(bar_az):
        V, W = radial(th)
        rw = wall(Y_CAGE_BASE, th) + 2.0
        poly = [(Y_APEX - 3.0, 2.0), (Y_CAGE_BASE, rw), (Y_CAGE_BASE + 5.5, rw), (Y_APEX + 2.5, 2.0)]
        boolean(head, plate_mesh('bar%d' % k, poly, org, U, V, W, BAR_T), 'UNION')
    # hoops: straight from strut to strut (slicer check, 2026-12-10: in print they start in the air between the
    # struts, and a round strip laid in the air is pulled to the chord; a straight one is a plain 16 to 40 mm string).
    # Corners at the 15 struts, where they are scaled inwards if the wall is closer than the hoop.
    r_base = bulb_r(Y_CAGE_BASE)
    strut_az = sorted(rib_az + bar_az)
    hoops = []
    for k, fr_ in enumerate(HOOP_FR):
        yh = Y_APEX - 3.0 - fr_ * (Y_APEX - 3.0 - Y_CAGE_BASE); rh = 2.0 + fr_ * (r_base - 2.0)
        hoops.append((yh, rh))
        prof_h = [(yh, rh - 1.25, 'h'), (yh + 3.0, rh - 1.25, 'h'), (yh + 3.0, rh + 1.25, 'h'), (yh, rh + 1.25, 'h')]
        fn = lambda y, r, kind, th, yh=yh, rh=rh: r * min(1.0, (head_inner_rho(yh, th) + 1.5) / (rh + 1.25))
        for i, th in enumerate(strut_az):         # the straight span must not come through the wall
            th2 = strut_az[(i + 1) % len(strut_az)] + (2 * pi if i + 1 == len(strut_az) else 0.0)
            ra_, rb2 = fn(yh, rh + 1.25, 'h', th), fn(yh, rh + 1.25, 'h', th2)
            for j in range(1, 8):
                f = j / 8.0
                px = ra_ * sin(th) * (1 - f) + rb2 * sin(th2) * f; pz = -ra_ * cos(th) * (1 - f) - rb2 * cos(th2) * f
                if hypot(px, pz) > head_inner_rho(yh, math.atan2(px, -pz)) + 1.5:
                    raise RuntimeError('hoop %d: its straight span after %.0f deg comes through the wall' % (k, math.degrees(th)))
        boolean(head, revolve_mesh('hoop%d' % k, prof_h, Z4, -1.0, fn, strut_az), 'UNION')
    # double hooks on the widest hoop (the middle one before version 3), pointing at the driver (2026-12-07): the inward barb engages the
    # wool and its fabric; the outward barb keeps a hand-tied nylon thread on the stem. Since 2026-12-10 each has a
    # diamond eye for the thread. Barb undersides lean 43 deg and the eye's roof 42 deg from the print direction
    # (mouth up), so they print without supports.
    yh, rh = hoops[-1]
    ey, er_ = HOOK_EYE
    eyes, gap_bar, gap_wall = [], 99.0, 99.0
    for k, th in enumerate(bar_az):
        V, W = radial(th)
        s = min(1.0, (head_inner_rho(yh, th) + 1.5) / (rh + 1.25))
        c = rh * s - 0.3                                  # stem centre line (stem 2.4 wide)
        poly = [(yh + 1.0, c + 1.2), (yh - 6.0, c + 1.2), (yh - 10.5, c + 5.4), (yh - 12.0, c + 4.6), (yh - 16.0, c),
                (yh - 12.0, c - 4.6), (yh - 10.5, c - 5.4), (yh - 6.0, c - 1.2), (yh + 1.0, c - 1.2)]
        eye = [(yh - 11.0 + ey, c), (yh - 11.0, c + er_), (yh - 11.0 - ey, c), (yh - 11.0, c - er_)]
        web = min(_pt_seg_d(np.array(eye, float), np.array(poly[1:-2], float), np.array(poly[2:-1], float)).min(),
                  _pt_seg_d(np.array(poly[1:-1], float), np.array(eye, float), np.array(eye[1:] + eye[:1], float)).min())
        if web < HOOK_MIN_WEB:
            raise RuntimeError('hook %d: only %.2f mm of plastic round its eye' % (k, web))
        rw = wall(Y_CAGE_BASE, th) + 2.0                  # the bar this hook stands beside runs outwards towards the driver
        for (y, r) in poly[2:4]:
            gap_bar = min(gap_bar, 2.0 + (Y_APEX - 3.0 - y) * (rw - 2.0) / (Y_APEX - 3.0 - Y_CAGE_BASE) - r)
            gap_wall = min(gap_wall, head_inner_rho(y, th) - r)
        hook = plate_mesh('hook%d' % k, poly, org, U, V, W, HOOK_T)
        boolean(hook, plate_mesh('hookeye%d' % k, eye, org, U, V, W, HOOK_T + 2.0), 'DIFFERENCE')
        boolean(head, hook, 'UNION')
        eyes.append((Vector(org) + Vector(U) * (yh - 11.0) + Vector(V) * c, Vector(W), web))
    if gap_bar < 2.5 or gap_wall < 2.5:
        raise RuntimeError('cage hooks: %.1f mm to their bar, %.1f mm to the wall (2.5 wanted)' % (gap_bar, gap_wall))
    hb = part_bvh(head)
    for k, (e, w, web) in enumerate(eyes):                # every eye is open: a thread passes
        if is_inside(hb, e) or hb.ray_cast(e, w, 8.0)[0] is not None or hb.ray_cast(e, -w, 8.0)[0] is not None:
            raise RuntimeError('hook %d: its eye is not open' % k)
    HOOK_REPORT.update(count=len(eyes), size_mm=[10.8, 16.0, HOOK_T], eye_mm=[2 * ey, 2 * er_],
                       eye_web_mm=round(min(e[2] for e in eyes), 2), to_bar_mm=round(gap_bar, 1), to_wall_mm=round(gap_wall, 1),
                       eyes_at_y=round(yh - 11.0, 1), hoop_r=round(rh, 1), cage_rim_y=Y_CAGE_BASE, cage_tip_y=Y_APEX - 3.0)
    add_wool_gates(head, 'head')                 # the neck's ring
    # blind holes for threaded inserts in the seat ledge
    for k, az in enumerate(HOLE_AZ):
        ph = radians(az)
        cx, cz = HOLE_PCR * sin(ph), Z4 - HOLE_PCR * cos(ph)
        prof_h = [(Y_SEAT - 1.0, HOLE_R + HOLE_CHAMFER + 1.0), (Y_SEAT + HOLE_CHAMFER, HOLE_R), (Y_SEAT + HOLE_DEPTH, HOLE_R)]
        rings = [[(cx + rr * cos(2 * pi * i / 32), y, cz + rr * sin(2 * pi * i / 32)) for i in range(32)] for (y, rr) in prof_h]
        boolean(head, sweep_mesh('hole%d' % k, rings), 'DIFFERENCE')     # 45-degree lead-in chamfer, then the bore
    bolt_holes(head, 'head')
    nut_slots(head, 'head')
    for k in range(len(HEAD_PADS)):              # the head's seat over each gel pad
        boolean(head, pad_solid(k, PAD_T - PAD_POCKET - PAD_SQUEEZE, PAD_BOSS_TOP, 'padseat%d' % k), 'UNION')
    vw, yw = back_fill_props()
    back = dict(cone_deg=45.0, rim_r=[RIM_LO, RIM_HI], rim_bend=[RIM_BEND_W, RIM_BEND_R], rib_foot_yr=list(RIB_FOOT),
                space_cm3=round(vw / 1000.0, 1), space_centroid_y=round(yw, 1), counted_as_plastic=BACK_FILL)
    back['wall_min'] = flare_back
    return head, dict(hole_wall_mm=hole_wall, seat_groove=dict(SEAT_GROOVE_REPORT), es=dict(es.fit(), seam_r=es.R_SEAM), behind_flare=back, ribs=len(rib_az), bars=len(bar_az), hooks=len(bar_az), hoops=len(HOOP_FR),
                      hoop_spans_mm=[round(2 * r * sin(pi / len(strut_az)), 1) for (_, r) in hoops])


def build_body():
    F = body_air_frames()
    # ---- air: one sweep from 1 mm behind the rear face to 1 mm in front of the mouth
    rings = [se_ring(F[0], shift=(1.0, 0.0))]
    for fr in F:
        e = lip_e(fr['c'][0]) if fr['seg'] == 'run1' else 0.0
        rings.append(se_ring(fr, da=e, dt=e, db=e))
    rings.append(se_ring(F[-1], da=2.0, dt=2.0, db=2.0, shift=(-1.0, 0.0)))
    air = sweep_mesh('air_body', rings)

    def seg(name):
        return [f for f in F if f['seg'] == name]

    # ---- outer solids, one per segment, overlapping 2 mm at their ends
    r3 = seg('run3')
    o_run3 = sweep_mesh('o_run3', [se_ring(r3[0], WALL, WALL, WALL)] + [se_ring(f, WALL, WALL, WALL) for f in r3[1:]] +
                        [se_ring(dict(r3[0], c=(YF - 2.0, Z3)), WALL, WALL, WALL)])
    o_fb = sweep_mesh('o_fb', [se_ring(f, WALL, WALL, WALL, clamp=1.5) for f in seg('front_bend')])
    # the 2 mm overlaps lie TUCK inside the neighbour's surface: surfaces that nearly coincide left rows of slivers there
    # At the front bend's fold the bend's wall is cut off 1.5 mm from the fold's axis, run 2's wall is not: it stood 2 to 4 mm
    # proud there, a ledge facing down in print, with supports 235 mm tall under it once the duct was wider than run 3 above
    # (2026-12-12). So run 2 starts with the bend's outline and its wall grows to full thickness over 8 mm (30 degrees).
    TUCK = 0.2
    f2 = dict(seg='run2', hd=(0.0, -1.0), bt=B2, bb=B2, n=N2, a=A_BEND, rho_c=R0 + B2, sgn=1.0)
    o_run2 = sweep_mesh('o_run2', [se_ring(dict(f2, c=(y, Z2C)), WALL - tk, WALL - tk, WALL - fold, clamp=cl)
                                   for y, tk, fold, cl in ((YF - 2.0, TUCK, 4.0, 5.5), (YF, 0.0, 0.0, 1.5), (YF + 8.0, 0.0, 0.0, None),
                                                           ((YF + YR) / 2, 0.0, 0.0, None), (YR, 0.0, 0.0, None), (YR + 2.0, TUCK, TUCK, None))])
    rbf = seg('rear_bend')
    o_rb = sweep_mesh('o_rb', [se_ring(f, WALL, WALL, WALL + (FLOOR - WALL) * smooth((f['ang'] - 0.75 * pi) / (0.25 * pi)), clamp=1.5) for f in rbf])
    r1 = seg('run1')
    first = dict(r1[0], c=(YR, FLOOR + B1), bt=B1, bb=B1, n=N1, a=A_REAR)
    o_run1 = sweep_mesh('o_run1', [se_ring(dict(first, c=(YR + 2.0, FLOOR + B1)), WALL - TUCK, WALL - TUCK, FLOOR - TUCK), se_ring(first, WALL, WALL, FLOOR)] +
                        [se_ring(f, WALL - lip_e(f['c'][0]), WALL - lip_e(f['c'][0]), FLOOR - lip_e(f['c'][0])) for f in r1])
    # rear collar, clipped at the plane half-way to the head
    # under it a 45-degree ring down to the pipe (see NUT_SLOT_W). Towards the head, collar and ring are cut by the
    # plane half-way to the head; in front of the collar that plane leans away at 45 degrees, which keeps the ring
    # clear of the head's underside and prints without supports.
    yb0, rw = COLLAR_Y0 - COLLAR_BAND, RB + WALL - 1.0
    prof_c = [(yb0 - (COLLAR_R - rw), RB - 1.5, 'c'), (YJ, RB - 1.5, 'c'), (YJ, COLLAR_R, 'k'), (COLLAR_Y0 - 0.5, COLLAR_R, 'k'),
              (yb0, COLLAR_R, 'k'), (yb0 - (COLLAR_R - rw), rw, 'c')]
    fn = lambda y, r, kind, th: max(rw, min(r, hit_plane(th, D_AX / 2 - GAP / 2 - max(0.0, COLLAR_Y0 - 0.5 - y)))) if kind == 'k' else r
    collar = revolve_mesh('o_collar', prof_c, Z3, +1.0, fn)
    body = o_run3
    body.name = 'TL2_Body'
    for tool in (o_fb, o_run2, o_rb, o_run1, collar):
        boolean(body, tool, 'UNION')
    gaps_before, vol_before = pipe_gaps(body), volume(body)
    fill, fill_info = crevice_fill(body)          # from the pipes alone, before the tray
    (xa, xb), (_, ye_), (_, zt) = FILL_CROP
    boolean(fill, box_mesh('fill_collar', (xa - 5.0, 160.0, FILL_COLLAR_Z), (xb + 5.0, ye_ + 5.0, zt + 5.0)), 'DIFFERENCE')
    boolean(body, fill, 'UNION')
    FILL_REPORT.update(check_fill(gaps_before, pipe_gaps(body), (volume(body) - vol_before) / 1000.0), **fill_info)
    FILL_REPORT.update(fill_roof(body))
    print('FILL', json.dumps(FILL_REPORT))
    # the tray goes in before the air is cut: its inner face lies on run 1's floor, and the air cut then trims it cleanly
    tray = tray_solid('tray', A_REAR + WALL, B1 + WALL, B1 + FLOOR, TRAY_END, TRAY_RIM, YR - 2.0)
    tray_in = tray_solid('tray_in', A_REAR, B1, B1, TRAY_END - WALL, TRAY_RIM + 2.0, YR - 3.0)
    TRAY_FILL_REPORT.update(rear_end_inside=tray_end_slope(tray_in))
    boolean(tray, tray_in, 'DIFFERENCE')
    boolean(body, tray, 'UNION')
    _, _, (y_wf, _) = bridge_outlines()
    crop = ((-(A_REAR + WALL) - 1.0, A_REAR + WALL + 1.0), (YR - 4.0, y_wf - 1.0), (FLOOR - 1.0, TRAY_RIM + 6.0))
    gaps0, v0 = tray_gaps(body, y_wf - 2.0), volume(body)
    tw, _ = crevice_fill(body, crop, TRAY_FILL_R)
    boolean(body, tw, 'UNION')
    gaps1 = tray_gaps(body, y_wf - 2.0)
    thin0 = [g for g in gaps0 if g[2] < 1.0]
    left = [g for g in gaps1 if g[2] < 1.0]
    if left:
        raise RuntimeError('tray: %d gaps under 1 mm left between floor and bend, e.g. %s' % (len(left), left[:3]))
    TRAY_FILL_REPORT.update(added_cm3=round((volume(body) - v0) / 1000.0, 2), radius_mm=TRAY_FILL_R,
                            gaps_under_1mm_before=len(thin0), gaps_under_1mm_after=0)
    print('TRAYFILL', json.dumps(TRAY_FILL_REPORT))
    print('body outer: non-manifold', nonmanifold(body), 'volume cm3', round(volume(body) / 1000, 1))
    boolean(body, air, 'DIFFERENCE')
    print('body shell: non-manifold', nonmanifold(body), 'volume cm3', round(volume(body) / 1000, 1))
    # ---- ribs along the flow (rear lower bend + run 1) and short fins at the mouth
    Ux, Vx, Wx = (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0)
    def hf(x, n, a):        # height of a superellipse section at x, as a fraction of its centre height
        return (1 - (abs(x) / a) ** n) ** (1 / n) if abs(x) < a else 0.0

    # each rib is sized for its own x, 2 mm into the wall, so it never comes out through the outside
    # Ribs and fins stand on the mouth plane (2026-12-10). Until then they began 4 mm inside it, so that, printed
    # mouth-down, each began as a 2.5 mm strip bridging the 53 mm from floor to ceiling just above the bed. On the
    # plane they print from the first layer and double the body's area on the bed.
    def rib_edge(y, x0, sgn):     # z of a rib's edge: 2 mm into the wall, 1 mm more where the lip is rounded away
        b, n = run1_b(y, YT)
        return FLOOR + b * (1 + sgn * hf(x0, n, duct_a('run1', y))) + sgn * (2.0 + 0.5 * lip_e(y))

    LIP_YS = [YMB + 3.0, YMB + 1.5, YMB]
    ys = [f['c'][0] for f in r1 if f['c'][0] >= YMB + 4.0]
    if ys[-1] > YMB + 4.0 + 1e-6:
        ys.append(YMB + 4.0)
    ys += LIP_YS
    for k, x0 in enumerate(RIB_X):
        far = []
        for f in rbf:                             # rear lower bend: far wall is on the -h side
            ro = f['rho_c'] + f['bb'] * hf(x0, f['n'], f['a']) + 2.0
            far.append((f['pv'][0] + ro * sin(f['ang']), f['pv'][1] + ro * cos(f['ang'])))
        floor = [(y, rib_edge(y, x0, -1)) for y in ys]
        ceil = [(y, rib_edge(y, x0, 1)) for y in reversed(ys)]
        near0 = rbf[0]['rho_c'] - rbf[0]['bt'] * hf(x0, rbf[0]['n'], rbf[0]['a']) - 2.0      # run 2 side of the wall tip
        near1 = rbf[-1]['rho_c'] - rbf[-1]['bt'] * hf(x0, rbf[-1]['n'], rbf[-1]['a']) - 2.0   # run 1 side
        # across run 2 the rib starts as a 45-degree arch (2026-12-10): printed mouth-down, a straight edge there was
        # a 2.5 mm wide strip starting in mid-air over the whole height of run 2, inside the line
        za, zb = PVR_Z + max(near0, 1.0), far[0][1]
        poly = far + floor + ceil + [(YR, PVR_Z - max(near1, 1.0)), (YR, za), (YR + (zb - za) / 2, (za + zb) / 2)]
        # lightening holes: none in the last FIN_LEN + 6 mm before the mouth, where the air moves fastest
        keep = (lambda u, v: u >= YMB + 4.0 + FIN_LEN + 6.0)
        boolean(body, holed_plate('rib%d' % k, poly, (x0, 0.0, 0.0), Ux, Vx, Wx, LONG_T, keep, 'body', dict(x=x0)), 'UNION')
    fbf = seg('front_bend')
    for k, x0 in enumerate(FRONT_RIB_X):
        farf = []
        for f in fbf:                             # front bend: far wall is on the +h side
            ro = f['rho_c'] + f['bt'] * hf(x0, f['n'], f['a']) + 2.0
            farf.append((f['pv'][0] - ro * sin(f['ang']), f['pv'][1] + ro * cos(f['ang'])))
        n0 = fbf[0]['rho_c'] - fbf[0]['bb'] * hf(x0, fbf[0]['n'], fbf[0]['a']) - 2.0         # run 3 side of the wall tip
        n1 = fbf[-1]['rho_c'] - fbf[-1]['bb'] * hf(x0, fbf[-1]['n'], fbf[-1]['a']) - 2.0      # run 2 side
        polyf = farf + [(YF, PVF_Z - max(n1, 1.0)), (YF, PVF_Z + max(n0, 1.0))]
        boolean(body, holed_plate('frib%d' % k, polyf, (x0, 0.0, 0.0), Ux, Vx, Wx, LONG_T, None, 'body', dict(x=x0)), 'UNION')
    # ---- base: the tray (run 1's curved underside carried on behind the bend), four portal bridges over the board, one more
    # over each rear pad, their guard bars and the ribs to the pads,
    # the board's pins and screw bosses, and four floor pods with their gel pad pockets
    for k, x0 in enumerate(BRIDGE_X + (-POD_X, POD_X)):
        # a leg over a pad is as wide as the rib that grows out of it: 5 mm wide it left the rib a ledge 1.5 mm deep on each
        # side in mid-air, and the slicer stood a tree 373 mm tall under each (slicer check, 2026-12-12)
        pad = x0 not in BRIDGE_X
        leg_t = PAD_RIB_T if pad else BRIDGE_T
        leg, beam, _ = bridge_outlines(abs(x0) + leg_t / 2, pad_arrow() if pad else None)
        boolean(body, plate_mesh('bridge_leg%d' % k, leg, (x0, 0.0, 0.0), Ux, Vx, Wx, leg_t), 'UNION')
        boolean(body, plate_mesh('bridge_beam%d' % k, beam, (x0, 0.0, 0.0), Ux, Vx, Wx, BRIDGE_T), 'UNION')
    bay_bars(body)
    for k, (hx, hy) in enumerate(board_holes_xy()):
        if hy < BOARD_Y:                          # front: a boss and a pin the hole drops onto
            board_boss(body, 'pinboss%d' % k, hx, hy, BOARD_BOSS_D / 2, FLOOR - 2.0, BOARD_Z)
            boolean(body, cylinder('pin%d' % k, hx, hy, BOARD_PIN_D / 2, BOARD_Z - 0.5, BOARD_Z + BOARD_PIN_H, 16), 'UNION')
        else:                                     # back: a boss with a heat-set insert for an M3 screw from above
            board_boss(body, 'screwboss%d' % k, hx, hy, BOARD_SCREW_BOSS_D / 2, FLOOR - 2.0, BOARD_Z)
            # the insert's hole lies level in print: its roof is two 45-degree faces and a flat 1.7 mm wide
            hole = drop_outline(hx, hy, BOARD_INSERT_D / 2, +1.0, flat=BOARD_INSERT_D / 2)
            boolean(body, sweep_mesh('insert%d' % k, [[(u, v, z) for (u, v) in hole] for z in (BOARD_Z - BOARD_INSERT_DEPTH, BOARD_Z + 1.0)]), 'DIFFERENCE')
    ax, ay = PAD_W / 2 + PAD_CLEAR + POD_RIM, PAD_L / 2 + PAD_CLEAR + POD_RIM
    for i, x in enumerate((-POD_X, POD_X)):
        for j, y in enumerate(POD_Y):
            boolean(body, pod_solid('pod%d%d' % (i, j), x, y, ay, ax, -POD_DROP, POD_TOP), 'UNION')
            boolean(body, pod_solid('podpocket%d%d' % (i, j), x, y, ay - POD_RIM + PAD_POCKET + 1.0, ax - POD_RIM, -POD_DROP - 1.0,
                                    -POD_DROP + PAD_POCKET, grow_y=-1.0), 'DIFFERENCE')
    y0, y1 = YMB + 4.0, YMB + 4.0 + FIN_LEN
    for k, x0 in enumerate(FIN_X):
        b0, n0_ = run1_b(y0, YT); b1_, n1_ = run1_b(y1, YT)
        a0, a1 = duct_a('run1', y0), duct_a('run1', y1)
        lo0, hi0 = FLOOR + b0 * (1 - hf(x0, n0_, a0)) - 2.0, FLOOR + b0 * (1 + hf(x0, n0_, a0)) + 2.0
        lo1, hi1 = FLOOR + b1_ * (1 - hf(x0, n1_, a1)) - 2.0, FLOOR + b1_ * (1 + hf(x0, n1_, a1)) + 2.0
        fin = ([(y, rib_edge(y, x0, -1)) for y in reversed(LIP_YS)] + [(y0, lo0), (y1 + (hi1 - lo1), lo1), (y1, hi1), (y0, hi0)]
               + [(y, rib_edge(y, x0, 1)) for y in LIP_YS])               # slanted rear end; foot on the mouth plane
        boolean(body, plate_mesh('fin%d' % k, fin, (x0, 0.0, 0.0), Ux, Vx, Wx, LONG_T), 'UNION')
    add_wool_gates(body, 'body')                 # after the air cut, like the ribs
    bolt_holes(body, 'body')
    nut_slots(body, 'body')
    for k in range(len(HEAD_PADS)):              # gel pad pockets in the body's top, PAD_POCKET deep
        boolean(body, pad_solid(k, -PAD_POCKET, 3.0, 'padpocket%d' % k, flare=True), 'DIFFERENCE')
    return body, F


def groove_chord():
    """distance from each axis to the groove's straight part: half-way between the bore and the head-body seam"""
    return (RB + D_AX / 2 - GAP / 2) / 2


def groove_line(zc, up, n=360):
    """centre line (x, z) of the groove ring round the opening on axis zc (up = +1 if the other opening is above):
    the circle GROOVE_PCR, cut off by a straight line towards the other opening, corners rounded"""
    pts = []
    for i in range(n):
        ps = 2 * pi * i / n                       # 0 = towards the other opening
        r = GROOVE_PCR
        if cos(ps) > 0.05:
            r = smin(GROOVE_PCR, groove_chord() / cos(ps), GROOVE_K)
        pts.append((r * sin(ps), zc + up * r * cos(ps)))
    return pts


def groove_solid(name, zc, up):
    """closed ring: a semicircle of GROOVE_R swept along groove_line, standing 0.5 mm out of the cap's face"""
    line = groove_line(zc, up)
    n = len(line)
    prof = [(-GROOVE_R, -0.5)] + [(-GROOVE_R * cos(pi * k / 12), GROOVE_R * sin(pi * k / 12)) for k in range(13)] + [(GROOVE_R, -0.5)]
    bm = bmesh.new()
    vr = []
    for i in range(n):
        (x0, z0), (x1, z1) = line[i - 1], line[(i + 1) % n]
        tx, tz = x1 - x0, z1 - z0
        l = hypot(tx, tz)
        nx, nz = tz / l, -tx / l
        x, z = line[i]
        vr.append([bm.verts.new((x + o * nx, YJC + dy, z + o * nz)) for (o, dy) in prof])
    m = len(prof)
    for i in range(n):
        for j in range(m):
            bm.faces.new((vr[i][j], vr[i][(j + 1) % m], vr[(i + 1) % n][(j + 1) % m], vr[(i + 1) % n][j]))
    return new_object('groove_' + name, bm)


def check_grooves(head, body, cap):
    """each groove ring: cut GROOVE_R deep into the cap, with at least 1 mm of land on both sides on the cap's face and
    on its own collar's face (so it never runs onto the seam or into an opening), and 2 mm clear of the bolt holes"""
    bv = {'head': part_bvh(head), 'body': part_bvh(body)}
    cb = part_bvh(cap)
    out = {}
    for nm, zc, up in (('body', Z3, 1.0), ('head', Z4, -1.0)):
        line = groove_line(zc, up)
        n = len(line)
        land = 99.0
        length = sum(hypot(line[(i + 1) % n][0] - line[i][0], line[(i + 1) % n][1] - line[i][1]) for i in range(n))
        for i in range(0, n, 4):
            x, z = line[i]
            x += 0.2 if abs(x) < 0.1 else 0.0     # rays on the exact symmetry plane slip between triangles
            (x0, z0), (x1, z1) = line[i - 1], line[(i + 1) % n]
            l = hypot(x1 - x0, z1 - z0); nx, nz = (z1 - z0) / l, -(x1 - x0) / l
            h = cb.ray_cast(Vector((x, YJC - 3.0, z)), Vector((0.0, 1.0, 0.0)), 20.0)
            if h[0] is None or abs(h[0].y - (YJC + GROOVE_R)) > 0.3:
                raise RuntimeError('groove %s at (%.1f, %.1f): bottom at %s, expected y %.2f' % (nm, x, z, None if h[0] is None else round(h[0].y, 2), YJC + GROOVE_R))
            for sg in (-1.0, 1.0):
                w = 0.0
                while w < 5.0:
                    q = (x + sg * nx * (GROOVE_R + w + 0.25), z + sg * nz * (GROOVE_R + w + 0.25))
                    if not (is_inside(cb, Vector((q[0], YJC + 0.3, q[1]))) and is_inside(bv[nm], Vector((q[0], YJ - 0.3, q[1])))):
                        break
                    w += 0.25
                land = min(land, w)
        if land < 1.0:
            raise RuntimeError('groove %s: only %.2f mm of land beside it' % (nm, land))
        bolt_gap = min(hypot(bx - x, bz - z) for (p_, bx, bz) in bolt_positions() for (x, z) in line) - BOLT_HOLE_R - GROOVE_R
        if bolt_gap < 2.0:
            raise RuntimeError('groove %s: %.2f mm from a bolt hole (Henkel: 2 to 3)' % (nm, bolt_gap))
        out[nm] = dict(length_mm=round(length, 1), land_min_mm=land, bolt_gap_mm=round(bolt_gap, 2),
                       sealant_cm3=round(length * pi * GROOVE_R ** 2 / 2 / 1000.0, 2))
    out['groove'] = dict(width_mm=2 * GROOVE_R, depth_mm=GROOVE_R, chord_from_axis_mm=groove_chord(), circle_r_mm=GROOVE_PCR,
                         joint_gap_mm=GASKET)
    return out


def cable_pipe():
    """where the two cable pipes stand (see CABLE_PIPE_X): the bores' centres, the boss's half-width and y range, and
    its foot, 1 mm above the lowest level at which its whole front still lies on the flange"""
    hw = CABLE_BORE_W + CABLE_PIPE_WEB / 2 + CABLE_PIPE_WALL
    yb = YJC + FLANGE_T
    dx = (CABLE_BORE_W + CABLE_PIPE_WEB) / 2
    return dict(xs=(CABLE_PIPE_X - dx, CABLE_PIPE_X + dx), yc=yb + CABLE_PIPE_WALL + CABLE_BORE_L / 2, hw=hw,
                y0=yb, y1=yb + CABLE_BORE_L + 2 * CABLE_PIPE_WALL,
                z0=Z3 - sqrt(COLLAR_R ** 2 - (abs(CABLE_PIPE_X) + hw) ** 2) + 1.0)


def oval(length, width, n=16):
    """outline (u across, v along) of an oval: two half-rounds joined by flats"""
    r, a = width / 2, (length - width) / 2
    half = [(r * cos(pi * i / n), a + r * sin(pi * i / n)) for i in range(n + 1)]
    return half + [(-u, -v) for (u, v) in half]


def cable_boss():
    """the solid the two pipes are bored in: an upright bar on the back of the flange, its rear corners rounded. It
    starts 1 mm inside the flange and ends inside the leg's air, where the air cut trims it to the wall."""
    g = cable_pipe(); r = CABLE_PIPE_WALL
    x0, x1 = CABLE_PIPE_X - g['hw'], CABLE_PIPE_X + g['hw']
    poly = [(x0, g['y0'] - 1.0), (x1, g['y0'] - 1.0)]
    poly += [(x1 - r + r * cos(0.5 * pi * i / 8), g['y1'] - r + r * sin(0.5 * pi * i / 8)) for i in range(9)]
    poly += [(x0 + r - r * sin(0.5 * pi * i / 8), g['y1'] - r + r * cos(0.5 * pi * i / 8)) for i in range(9)]
    return plate_mesh('cable_boss', poly, (0.0, 0.0, g['z0'] + CABLE_BOSS_H / 2), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0),
                      (0.0, 0.0, 1.0), CABLE_BOSS_H)


def cable_bores(cap):
    """the two bores, from 1 mm under the boss's foot up into the leg's air"""
    g = cable_pipe(); poly = oval(CABLE_BORE_L, CABLE_BORE_W)
    for k, x in enumerate(g['xs']):
        boolean(cap, plate_mesh('cable_bore%d' % k, poly, (x, g['yc'], g['z0'] + CABLE_BOSS_H / 2 - 1.0), (1.0, 0.0, 0.0),
                                (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), CABLE_BOSS_H), 'DIFFERENCE')


def check_cable(cap):
    """each pipe runs clear from under its foot into the leg's air, there is plastic all round it over its whole
    length (1.2 mm and CABLE_PIPE_WALL - 0.4 mm outside the bore's outline), and the boss is clear of the joint bolts"""
    t = part_bvh(cap); g = cable_pipe()
    r, a = CABLE_BORE_W / 2, (CABLE_BORE_L - CABLE_BORE_W) / 2
    up, down = Vector((0.0, 0.0, 1.0)), Vector((0.0, 0.0, -1.0))
    lengths, free = [], []
    for k, xc in enumerate(g['xs']):
        for (dx, dy) in ((0.0, 0.0), (r - 0.6, 0.0), (0.6 - r, 0.0), (0.0, a + r - 0.6), (0.0, 0.6 - a - r)):
            h = t.ray_cast(Vector((xc + dx, g['yc'] + dy, g['z0'] - 5.0)), up, 600.0)
            if h[0] is not None and h[0].z < g['z0'] + 100.0:
                raise RuntimeError('cable pipe %d: blocked at z %.1f (dx %.1f dy %.1f)' % (k, h[0].z, dx, dy))
            free.append((h[0].z - g['z0']) if h[0] is not None else 600.0)
        for off in (1.2, CABLE_PIPE_WALL - 0.4):
            for q in np.linspace(0.0, 2 * pi, 16, endpoint=False):
                px = xc + (r + off) * cos(q)
                py = g['yc'] + (a if sin(q) > 1e-9 else -a if sin(q) < -1e-9 else 0.0) + (r + off) * sin(q)
                top = t.ray_cast(Vector((px, py, g['z0'] + 100.0)), down, 300.0)      # the leg's inner surface, from inside
                if top[0] is None or top[0].z < g['z0'] + 10.0:
                    raise RuntimeError('cable pipe %d: no wall over the boss at x %.1f y %.1f' % (k, px, py))
                z = g['z0'] + 1.0
                while z < top[0].z - 0.8:
                    if not is_inside(t, Vector((px, py, z))):
                        raise RuntimeError('cable pipe %d: no plastic %.1f mm outside the bore at x %.1f y %.1f z %.1f' % (k, off, px, py, z))
                    z += 2.0
                if off == 1.2:
                    lengths.append(top[0].z - g['z0'])
    x0, x1 = CABLE_PIPE_X - g['hw'], CABLE_PIPE_X + g['hw']
    bolt = min(hypot(max(x0 - bx, 0.0, bx - x1), max(g['z0'] - bz, 0.0, bz - (g['z0'] + max(lengths))))
               for (_, bx, bz) in bolt_positions())
    if bolt < CABLE_BOLT_CLEAR:
        raise RuntimeError('cable pipes: the boss is %.1f mm from a joint bolt (needs %.1f)' % (bolt, CABLE_BOLT_CLEAR))
    return dict(pipes=len(g['xs']), where="rear cap, under its lower leg, on the back of the flange", cable='14 AWG zip cord, one per driver',
                bore_w_mm=round(CABLE_BORE_W, 2), bore_l_mm=round(CABLE_BORE_L, 2), lobe_d_mm=CABLE_LOBE_D, pitch_mm=CABLE_PITCH,
                clearance_mm=CABLE_CLEAR, web_mm=CABLE_PIPE_WEB, wall_mm=CABLE_PIPE_WALL,
                centres_xy=[[round(x, 2), round(g['yc'], 2)] for x in g['xs']],
                boss_x=[round(x0, 2), round(x1, 2)], boss_y=[round(g['y0'], 2), round(g['y1'], 2)], foot_z=round(g['z0'], 2),
                length_mm=[round(min(lengths), 1), round(max(lengths), 1)], free_above_foot_mm=round(min(free), 1),
                to_nearest_bolt_mm=round(bolt, 1))


def wool_fin_outline(wall, u_b, h=WOOL_H):
    """one wool holder in its own plane: u along +Y (the print direction), v inwards; wall(u) is the wall's v.
    Outline: B foot of the ramp, C tip, D, T hook point, N notch, K back foot, then the root 2 mm inside the wall.
    Returns the outline, the eye (a diamond) and the number of exposed edges at the start of the outline."""
    wb = wall(u_b)
    uc = u_b + WOOL_RAMP * h
    for _ in range(8):                  # the ramp keeps its angle in world terms; the tip lands h above the wall
        uc = u_b + WOOL_RAMP * (wall(uc) + h - wb)
    vc = wb + (uc - u_b) / WOOL_RAMP
    B, C, D = (u_b, wb), (uc, vc), (uc + 4.0, vc)
    T, N = (uc + 8.0, vc - 5.5), (uc + 3.0, vc - 4.0)
    uk = uc + 5.5
    K = (uk, wall(uk))
    n = max(3, int((uk - u_b) / 2.0) + 1)
    root = [(uk + (u_b - uk) * i / n, wall(uk + (u_b - uk) * i / n) - 2.0) for i in range(n + 1)]
    outline = [B, C, D, T, N, K] + root
    eye = place_wool_eye(outline, 5, wall)
    return outline, eye, 5


def wool_eye_clearance(Cs, outline, n_exp, wall_u, wall_v):
    """for eye centres Cs (m, 2): the least plastic between the eye and the fin's exposed edges or the wall, and
    whether the whole eye lies inside the fin's outline"""
    eu, ev = WOOL_EYE
    off = np.array([(-eu, 0.0), (0.0, -ev), (eu, 0.0), (0.0, ev)])
    E = Cs[:, None, :] + off[None]                                   # (m, 4, 2)
    P = np.array(outline[:n_exp + 1], float)
    m = len(Cs)
    d1 = _pt_seg_d(E.reshape(-1, 2), P[:-1], P[1:]).reshape(m, -1).min(1)          # eye corners to the fin's edges
    d2 = np.full(m, np.inf)                                           # the fin's corners to the eye's edges
    for k in range(4):
        A_, B_ = E[:, k], E[:, (k + 1) % 4]
        AB = B_ - A_
        for q in P:
            t = np.clip(((q - A_) * AB).sum(1) / (AB ** 2).sum(1), 0.0, 1.0)
            d2 = np.minimum(d2, np.hypot(*(A_ + t[:, None] * AB - q).T))
    d3 = (E[:, :, 1] - np.interp(E[:, :, 0], wall_u, wall_v)).min(1)                # above the wall
    ins = _inside_np(E.reshape(-1, 2), np.array(outline, float)).reshape(m, 4).all(1)
    return np.minimum(np.minimum(d1, d2), d3), ins


def place_wool_eye(outline, n_exp, wall):
    """the eye's centre where the least plastic round it is largest (a 0.25 mm search over the fin)"""
    eu, ev = WOOL_EYE
    P = np.array(outline[:n_exp + 1], float)
    wall_u = np.arange(P[:, 0].min() - eu - 1.0, P[:, 0].max() + eu + 1.0, 0.25)
    wall_v = np.array([wall(u) for u in wall_u])
    us = np.arange(P[0, 0] + eu, P[:, 0].max() - eu, 0.25)
    vs = np.arange(P[:, 1].min() + ev, P[:, 1].max() - ev, 0.25)
    Cs = np.array([(u, v) for u in us for v in vs])
    d, ins = wool_eye_clearance(Cs, outline, n_exp, wall_u, wall_v)
    d[~ins] = -1.0
    c = [float(x) for x in Cs[int(np.argmax(d))]]
    return [(c[0] - eu, c[1]), (c[0], c[1] - ev), (c[0] + eu, c[1]), (c[0], c[1] + ev)]


def wool_fin_checks(name, outline, eye, n_exp, wall):
    """print and strength checks in the fin's own plane (it holds the print direction, so these are exact):
    every exposed downward face within 45 deg of vertical, and at least WOOL_MIN_WEB of plastic round the eye"""
    P = outline
    area2 = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    sg = 1.0 if area2 > 0 else -1.0
    worst = 0.0
    for i in range(n_exp):
        (u0, v0), (u1, v1) = P[i], P[i + 1]
        L = hypot(u1 - u0, v1 - v0)
        nu = sg * (v1 - v0) / L                         # outward normal's component along +Y (up in print)
        if nu < 0:
            worst = max(worst, math.degrees(math.asin(min(1.0, -nu))))
    eu, ev = WOOL_EYE
    worst = max(worst, math.degrees(math.asin(ev / hypot(eu, ev))))      # the eye's two upper edges
    if worst > 45.0 + 1e-6:
        raise RuntimeError('%s: a downward face %.1f deg from vertical (print limit 45)' % (name, worst))
    c = np.array([[(eye[0][0] + eye[2][0]) / 2, (eye[1][1] + eye[3][1]) / 2]])
    wall_u = np.arange(c[0, 0] - eu - 1.0, c[0, 0] + eu + 1.0, 0.25)
    d, ins = wool_eye_clearance(c, outline, n_exp, wall_u, np.array([wall(u) for u in wall_u]))
    web = float(d[0]) if ins[0] else -1.0
    if web < WOOL_MIN_WEB - 1e-6:
        raise RuntimeError('%s: only %.2f mm of plastic round the eye' % (name, web))
    return dict(overhang_deg=round(worst, 1), eye_web_mm=round(web, 2))


def add_wool_gates(part, which):
    """the rings of wool holders that belong to this part, each fin draped on the wall a ray finds"""
    bvh = part_bvh(part)
    s3 = LENGTHS['head'] + LENGTHS['gaskets'] + LENGTHS['cap']        # run 3 starts here (mm from the seat)
    for (pt, leg, outer, azs) in WOOL_GATES:
        if pt != which:
            continue
        sg = -1.0 if leg == 'neck' else 1.0          # the head prints with -Y up
        U, h_fin = (0.0, sg, 0.0), WOOL_NECK_H if leg == 'neck' else WOOL_H
        zc = Z4 if leg in ('head_leg', 'neck') else Z3
        if leg == 'run3':
            y_end = YJ - (WOOL_S_END - s3)              # the hooks' points sit where the fill zone ends
            u_b = y_end - (WOOL_RAMP * WOOL_H + 8.0)
        elif leg.startswith('bend'):                    # on the bend's centre line, where the side walls are widest
            fr = cap_frames(180)[int(leg[4:])]
            zc = fr['c'][1]
            u_b = fr['c'][0] - (WOOL_RAMP * WOOL_H + 8.0) / 2
        elif leg == 'neck':
            u_b = None                                  # found per fin: its eye at WOOL_NECK_S
        else:
            u_b = YJC + WOOL_CAP_U0
        fins = []
        for k, al in enumerate(azs):
            ar = radians(al)
            V = (-cos(ar), 0.0, -sin(ar))               # inwards
            W = (sg * V[2], 0.0, -sg * V[0])            # U x V
            Vv = Vector(V)

            def wall(u, Vv=Vv):
                o = Vector((0.0, sg * u, zc))
                h = bvh.ray_cast(o, -Vv, 200.0)
                if h[0] is None:
                    raise RuntimeError('wool %s %s: no wall at y %.1f' % (leg, al, u))
                return (h[0] - o).dot(Vv)
            if leg == 'neck':                           # move the foot until the eye lies at WOOL_NECK_S
                u_b = -(Y_SEAT + WOOL_NECK_S) - 20.0
                for _ in range(25):
                    outline, eye, n_exp = wool_fin_outline(wall, u_b, h_fin)
                    u_b += 0.7 * (-(Y_SEAT + WOOL_NECK_S) - (eye[0][0] + eye[2][0]) / 2)
            outline, eye, n_exp = wool_fin_outline(wall, u_b, h_fin)
            name = 'wool_%s%d' % (leg, k)
            chk = wool_fin_checks(name, outline, eye, n_exp, wall)
            fin = plate_mesh(name, outline, (0.0, 0.0, zc), U, V, W, WOOL_T)
            boolean(fin, plate_mesh(name + '_eye', eye, (0.0, 0.0, zc), U, V, W, WOOL_T + 2.0), 'DIFFERENCE')
            v0 = volume(part)
            boolean(part, fin, 'UNION')
            ec = ((eye[0][0] + eye[2][0]) / 2, (eye[1][1] + eye[3][1]) / 2)
            fins.append(dict(azimuth_deg=al, added_cm3=round((volume(part) - v0) / 1000.0, 3), **chk,
                             y_range=[round(sg * outline[0][0], 1), round(sg * outline[3][0], 1)],
                             eye_world=[round(c_, 2) for c_ in (Vector((0.0, sg * ec[0], zc)) + ec[1] * Vv)],
                             eye_dir=[round(c_, 4) for c_ in W],
                             root_world=[round(c_, 2) for c_ in (Vector((0.0, sg * (outline[0][0] + outline[5][0]) / 2, zc))
                                                                 + (wall((outline[0][0] + outline[5][0]) / 2) + 1.5) * Vv)]))
        WOOL_REPORT.append(dict(part=pt, leg=leg, zc=round(zc, 2), hooks_y=round(fins[0]['y_range'][1], 1),
                                s_hooks_mm=(round(s3 + YJ - fins[0]['y_range'][1]) if leg == 'run3' else
                                            round(fins[0]['y_range'][1] - Y_SEAT) if leg == 'neck' else None),
                                fins=fins))


def add_crown_eyes(cap):
    """the thread eyes on the dome's outer wall, in the plane x = 0; ang: how far the bend has turned"""
    ro = R0C + 2 * RB                              # the outer wall's radius round the pivot
    on = lambda ang, off=0.0: (YJC + (ro + off) * sin(radians(ang)), ZMID + (ro + off) * cos(radians(ang)))    # (y, z); off > 0: into the wall
    r = CROWN_EYE[0] + CROWN_WEB
    fins = []
    for k, ang in enumerate(CROWN_EYES):
        c = on(ang, -r)                            # the hole's centre
        lean = None
        for grow in range(0, 25):                  # lengthen the lower ramp until it is steep enough to print on its own
            a0, a1 = ang - math.degrees((CROWN_FOOT + grow) / ro), ang + math.degrees(CROWN_FOOT / ro)
            F0, F1 = on(a0), on(a1)
            def tangent(F, side):                  # where the line from a foot touches the circle round the hole
                d = math.atan2(F[1] - c[1], F[0] - c[0]); b = math.acos(r / hypot(F[0] - c[0], F[1] - c[1]))
                return d + side * b
            inner = (math.atan2(-cos(radians(ang)), -sin(radians(ang))))          # direction from the hole away from the wall
            pick = lambda F: min((tangent(F, 1), tangent(F, -1)), key=lambda t: abs((t - inner + pi) % (2 * pi) - pi))
            t0, t1 = pick(F0), pick(F1)
            T0 = (c[0] + r * cos(t0), c[1] + r * sin(t0))
            lean = math.degrees(math.atan2(F0[1] - T0[1], T0[0] - F0[0]))          # from the print direction (+Y)
            if lean <= CROWN_LEAN:
                break
        own = lean <= CROWN_LEAN
        if not own:                                # a ceiling: the ear stands on the crown's supports, short ramp on both sides
            a0 = ang - math.degrees(CROWN_FOOT / ro); F0 = on(a0); t0 = pick(F0)
        sweep = (t1 - t0 + pi) % (2 * pi) - pi
        arc = [(c[0] + r * cos(t0 + sweep * i / 16), c[1] + r * sin(t0 + sweep * i / 16)) for i in range(17)]
        n = 14
        outline = [F0] + arc + [F1] + [on(a1 + (a0 - a1) * i / n, 2.0) for i in range(n + 1)]
        ey, ez = CROWN_EYE
        hole = [(c[0] - ey, c[1]), (c[0], c[1] - ez), (c[0] + ey, c[1]), (c[0], c[1] + ez)]
        U, V, W = (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0)
        ear = plate_mesh('crown_eye%d' % k, outline, (0.0, 0.0, 0.0), U, V, W, CROWN_T)
        boolean(ear, plate_mesh('crown_hole%d' % k, hole, (0.0, 0.0, 0.0), U, V, W, CROWN_T + 2.0), 'DIFFERENCE')
        v0 = volume(cap)
        boolean(cap, ear, 'UNION')
        root = on(ang, 1.0)
        fins.append(dict(azimuth_deg=ang, added_cm3=round((volume(cap) - v0) / 1000.0, 3), overhang_deg=round(lean, 1) if own else None,
                         stands_on_supports=not own, eye_web_mm=CROWN_WEB, height_mm=round(2 * r, 1), feet_deg=[round(a0, 1), round(a1, 1)],
                         y_range=[round(min(p[0] for p in outline), 1), round(max(p[0] for p in outline), 1)],
                         eye_world=[0.0, round(c[0], 2), round(c[1], 2)], eye_dir=[1.0, 0.0, 0.0], root_world=[0.0, round(root[0], 2), round(root[1], 2)]))
    WOOL_REPORT.append(dict(part='cap', leg='crown', zc=None, hooks_y=fins[-1]['y_range'][1], s_hooks_mm=None, fins=fins))


def check_wool(parts):
    """after the build: every fin's eye is open (a ray through it along the fin's normal meets nothing within 8 mm)
    and every fin is joined to its wall (a point 1.5 mm above the wall in the fin's root is inside the part)"""
    bvhs = {pt: part_bvh(ob) for pt, ob in parts.items()}
    n = 0
    for g in WOOL_REPORT:
        t = bvhs[g['part']]
        for f in g['fins']:
            e, w = Vector(f['eye_world']), Vector(f['eye_dir'])
            for sgn in (1.0, -1.0):
                h = t.ray_cast(e, sgn * w, 8.0)
                if h[0] is not None:
                    raise RuntimeError('wool %s %s: eye blocked %.2f mm from its centre' % (g['leg'], f['azimuth_deg'], h[3]))
            if not is_inside(t, Vector(f['root_world'])):
                raise RuntimeError('wool %s %s: fin not joined to the wall' % (g['leg'], f['azimuth_deg']))
            n += 1
    return dict(fins=n, gates=len(WOOL_REPORT), added_cm3=round(sum(f['added_cm3'] for g in WOOL_REPORT for f in g['fins']), 2))


def build_cap():
    C = cap_frames()
    air = sweep_mesh('air_cap', [se_ring(C[0], shift=(-1.0, 0.0))] + [se_ring(f) for f in C] + [se_ring(C[-1], shift=(-1.0, 0.0))])
    outer = sweep_mesh('TL2_RearCap', [se_ring(f, WALL, WALL, WALL, clamp=0.5) for f in C])
    st = []
    for i in range(M):
        ph = 2 * pi * i / M
        zc = Z4 if sin(ph) >= 0 else Z3
        st.append((COLLAR_R * cos(ph), zc + COLLAR_R * sin(ph)))
    flange = sweep_mesh('flange', [[(x, y, z) for (x, z) in st] for y in (YJC, YJC + FLANGE_T)])
    boolean(outer, flange, 'UNION')
    boolean(outer, cable_boss(), 'UNION')         # before the fill, which rounds its corners into the flange and the leg
    yb = YJC + FLANGE_T
    crop = (CAP_FILL_CROP[0], (yb - 2.0, yb + CAP_FILL_CROP[1][1]), (ZMID + CAP_FILL_CROP[2][0], ZMID + CAP_FILL_CROP[2][1]))
    v0 = volume(outer)
    fill, _ = crevice_fill(outer, crop, CAP_FILL_R)
    boolean(outer, fill, 'UNION')
    CAP_FILL_REPORT.update(added_cm3=round((volume(outer) - v0) / 1000.0, 2), radius_mm=CAP_FILL_R)
    for sx in (1.0, -1.0):                        # handles, before the air is cut (their roots run into the legs)
        boolean(outer, handle_bow(sx), 'UNION')
    boolean(outer, air, 'DIFFERENCE')
    add_wool_gates(outer, 'cap')
    add_crown_eyes(outer)
    bolt_holes(outer, 'cap')
    cable_bores(outer)
    for nm, zc, up in (('body', Z3, 1.0), ('head', Z4, -1.0)):
        boolean(outer, groove_solid(nm, zc, up), 'DIFFERENCE')
    return outer, C


def mass_props(ob):
    """volume (mm3) and centroid of a closed mesh, uniform density"""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    vt = 0.0; cx = cy = cz = 0.0
    for f in bm.faces:
        a, b, c_ = (v.co for v in f.verts)
        v = a.dot(b.cross(c_)) / 6.0
        vt += v; cx += v * (a.x + b.x + c_.x) / 4.0; cy += v * (a.y + b.y + c_.y) / 4.0; cz += v * (a.z + b.z + c_.z) / 4.0
    bm.free()
    return vt, (cx / vt, cy / vt, cz / vt)


def self_crossings(bm):
    """pairs of triangles of the same mesh that cross without sharing a corner (the shape audit's test,
    analysis/audit_shape.py; corners within 0.01 mm count as shared, where surfaces only touch): for each pair, the
    six corners. Not the triangles' centres: a sliver 4 mm long has its centre more than 1 mm from every corner, and
    the clean-up below then found no edge near it (2026-12-10, X 93.5, Y 48, where run 2's outer solid ends)."""
    tb = bm.copy()
    bmesh.ops.triangulate(tb, faces=tb.faces[:]); tb.faces.ensure_lookup_table()
    tree = BVHTree.FromBMesh(tb, epsilon=0.0)
    out = []
    for i, j in tree.overlap(tree):
        if i < j and min((p.co - q.co).length for p in tb.faces[i].verts for q in tb.faces[j].verts) >= 0.01:
            out.append([v.co.copy() for f in (tb.faces[i], tb.faces[j]) for v in f.verts])
    tb.free()
    return out


# ============================== driver protector and its magnets (decision 45, 2026-12-10) ==============================
# A removable guard in front of the driver, four arms (three before the petal rim, 2026-12-13) with a round foot each (after SB Acoustics' Satori tweeter
# guard); it keeps a hand off, not a finger. It is held by magnets 20 x 6 that are glued, after printing, into pockets
# bored from the outside behind the flare, at most 3 mm from its surface. Since 2026-12-18 each foot carries a steel
# disc 20 x 2, and no glue (it holds poorly on PETG): a lip round the pocket's mouth takes the magnet's pull, the disc
# goes in from behind through the foot, and a printed plug closes the foot again. The protector will be pulled off by
# its middle, all four feet at once, so the hold must stay well under what the arms take: a beam estimate gives about
# 12.5 kg at the hub for printed PETG at 40 MPa along its lines. The lip's thickness sets the gap and so the hold: at
# 2.5 mm (a gap of about 4.8 mm, foot resting on the waveguide) an N42 magnet in the head pulls a 2 mm disc with about
# 0.8 kg (charge model, scaled to a thin disc), at most 1.2 kg on thick steel: 3.3 to 4.9 kg for the four feet. Magnets
# in the feet would hold about 11 kg: not offered.
# Prior art checked: the Satori guard (shape only); magnet pockets in printed parts (maker guides: pocket = magnet
# + 0.2 to 0.4 mm, test print first); magnetic speaker grilles with magnets on one side and steel on the other
# (US 7,856,114). Nothing to reuse as code.
GUARD_AZ = (20.0, 110.0, 200.0, 290.0)   # seats: degrees from straight up, positive towards +x. One on the flank of each petal, 25 degrees
                                 # beside its rib: there the back is nearer, so a magnet goes 39 to 54 mm deep instead of over 70 (2026-12-13)
GUARD_R = 107.0                  # seat centre on the waveguide. The magnet's rim then stays 10.7 mm outside the driver
                                 # recess (r 88) and the magnet about 80 mm from the driver's ferrite, 105 mm from its gap
MAG_D, MAG_T = 20.0, 6.0         # the magnets
MAG_POCKET_D = 20.5              # pocket in the head, on a slant: 0.25 mm play all round
MAG_SKIN, MAG_SKIN_MAX = 2.0, 3.0  # plastic left between the pocket's end and the waveguide: thinnest, and the limit
MAG_ACCESS_CLEAR = 30.0          # air behind each pocket's opening along its axis, at least: room to set a magnet in and start a rod.
                                 # The head lies waveguide down and the magnet drops to the end (2026-12-17: channels about 7 cm deep)
MAG_SEAM_WEB = 2.0               # plastic between a pocket and the ring's seam wall (2026-12-17; the ring lies against that wall)
GUARD_FACE_GAP = 0.25            # the foot's face stands this far off the waveguide's highest point under it (in the model; the magnet closes it)
GUARD_LIP_T, GUARD_LIP_D = 2.5, 19.0   # the disc's face behind the foot's face (sets the hold, see above), and the lip's opening (0.5 mm over the disc's edge)
GUARD_LIP_MIN_OVER = 0.4         # the lip overlaps the disc's edge by at least this much all round (checked)
GUARD_SEAT_SLOPE = 65.0          # the lip's underside, where the disc's edge rests, is a cone this steep against the pocket's cross-section: in
                                 # print the pocket leans 18 degrees, so it stays 47 degrees from level and needs no support (a flat one did)
GUARD_PLUG_D, GUARD_PLUG_PLAY = MAG_POCKET_D - 0.2, 0.1   # plug that closes a foot behind its piece: diameter, and axial play to the piece
GUARD_FOOT_D, GUARD_FOOT_T = 25.0, 8.0     # foot: a round pocket with 2.25 mm of wall; from its face to its back
GUARD_ARM_W, GUARD_ARM_H = 4.0, 12.0   # arm: thin across the sound, deep along it (pressed at the hub with 5 kg it gives about 4 mm)
GUARD_CLEAR = 22.0               # the arms pass this far in front of the driver's flange face (cone travel 5.7 mm, surround)
GUARD_HUB_R = 6.0
GUARD_PAD = (10.0, 16.0)         # each arm ends in a pad this wide and long on the bed; the foot rises from it at 45 degrees or steeper
GUARD_DISC_T = 2.0               # the steel discs in the feet, 20 x 2
GUARD_REPORT = {}


def guard_frame(az):
    """seat on the waveguide at radius GUARD_R: point P, unit normal n into the air, meridian tangent t (outwards),
    tangent round the axis ec, radial unit er. From the curve itself, not the mesh."""
    a = radians(az)
    er, ec, ey = Vector((sin(a), 0.0, cos(a))), Vector((cos(a), 0.0, -sin(a))), Vector((0.0, 1.0, 0.0))
    h = 1e-3
    dz = (es.surface_y(GUARD_R + h) - es.surface_y(GUARD_R - h)) / (2 * h)
    k = sqrt(1 + dz * dz)
    return Vector((0.0, es.surface_y(GUARD_R), Z4)) + er * GUARD_R, (er * dz - ey) / k, (er + ey * dz) / k, ec, er


def seat_height(fr, u, v):
    """how far the waveguide stands above the seat's tangent plane, towards the air, at the offsets u (along the
    meridian) and v (round the axis) in that plane"""
    P, n, t, ec, er = fr
    q, hgt = P + t * u + ec * v, 0.0
    for _ in range(12):
        c = q + n * hgt
        hgt += (c.y - es.surface_y(hypot(c.x, c.z - Z4))) * -n.y
    return hgt


def seat_extremes(fr, rad):
    hs = [seat_height(fr, q * rad * cos(k * pi / 18), q * rad * sin(k * pi / 18)) for q in (0.0, 0.25, 0.5, 0.75, 1.0) for k in range(36)]
    return min(hs), max(hs)


def tilted_cylinder(name, C, axis, e1, e2, r, s0, s1, n=48):
    return sweep_mesh(name, [[tuple(C + axis * sa + e1 * (r * cos(2 * pi * k / n)) + e2 * (r * sin(2 * pi * k / n))) for k in range(n)]
                             for sa in (s0, s1)])


def magnet_pockets(head):
    """bore the magnet pockets into the head, each square to the waveguide at its seat, from the outside
    behind the flare to MAG_SKIN short of the waveguide. The waveguide's surface is not touched. Raises if the skin
    would pass the 3 mm limit anywhere, if a pocket comes near anything but the surface it aims at and the outside
    it starts from, or if it does not open to the outside."""
    bvh = part_bvh(head)
    rp, out = MAG_POCKET_D / 2, []
    for i, az in enumerate(GUARD_AZ):
        fr = guard_frame(az); P, n, t, ec, er = fr; w = -n
        lo, hi = seat_extremes(fr, rp)
        s_end = MAG_SKIN - lo                     # the surface dips 0.14 mm towards the pocket along the meridian
        if s_end + hi > MAG_SKIN_MAX:
            raise RuntimeError('magnet pocket %d: skin up to %.2f mm, more than %.1f' % (i, s_end + hi, MAG_SKIN_MAX))
        rim = [t * (rp * cos(k * pi / 12)) + ec * (rp * sin(k * pi / 12)) for k in range(24)]
        exits = []
        for d in rim:
            h = bvh.ray_cast(P + d + w * 1.0, w, 400.0)
            if h[0] is None:
                raise RuntimeError('magnet pocket %d: no way out behind the flare' % i)
            exits.append(h[3] + 1.0)
        hc = bvh.ray_cast(P + w * 1.0, w, 400.0)     # where the pocket's axis leaves the plastic behind the flare
        if hc[0] is None:
            raise RuntimeError('magnet pocket %d: no way out behind the flare' % i)
        sa, wall, web = s_end, 99.0, 99.0
        while sa <= min(exits) - 8.0:             # nothing but the waveguide in front and the outside behind may be near
            for d in rim:
                q = bvh.find_nearest(P + d + w * sa)
                dist = q[3]
                if hypot(q[0].x, q[0].z - Z4) <= es.R_SEAM + 0.05:     # the seam wall or the ledge under the ring
                    web = min(web, dist)
                    if dist < MAG_SEAM_WEB:
                        raise RuntimeError('magnet pocket %d: only %.1f mm of plastic to the ring %.0f mm deep (need %.1f)' % (i, dist, sa, MAG_SEAM_WEB))
                elif dist < min(0.9 * sa, 6.0):
                    raise RuntimeError('magnet pocket %d: only %.1f mm of plastic beside it %.0f mm deep' % (i, dist, sa))
                if sa > 8.0:
                    wall = min(wall, dist)
            sa += 2.0
        boolean(head, tilted_cylinder('magpocket%d' % i, P, w, t, ec, rp, s_end, max(exits) + 10.0), 'DIFFERENCE')
        mc = P + w * (s_end + MAG_T / 2)
        out.append(dict(azimuth_deg=az, seat_xyz=[round(c, 2) for c in P], normal_off_axis_deg=round(math.degrees(math.acos(-n.y)), 1),
                        skin_mm=[round(s_end + lo, 2), round(s_end + hi, 2)], pocket_end_behind_tangent_plane_mm=round(s_end, 2),
                        pocket_length_mm=[round(min(exits) - s_end, 1), round(max(exits) - s_end, 1)], channel_mm=round(hc[3] + 1.0 - s_end, 1),
                        plastic_beside_it_mm=round(wall, 1), web_to_ring_mm=round(web, 2), magnet_centre_r_y=[round(hypot(mc.x, mc.z - Z4), 1), round(mc.y, 1)],
                        magnet_rim_outside_recess_mm=round(GUARD_R - rp * t.dot(er) - RECESS_R, 1)))
    bvh = part_bvh(head)
    for i, az in enumerate(GUARD_AZ):
        P, n, t, ec, er = guard_frame(az); w = -n
        a = bvh.ray_cast(P + n * 5.0, w, 60.0)
        if a[0] is None or abs(a[3] - 5.0) > 0.05:
            raise RuntimeError('magnet pocket %d: the waveguide surface is not where it was (%s)' % (i, a[3]))
        skin = bvh.ray_cast(a[0] + w * 0.01, w, 60.0)
        s_end = out[i]['pocket_end_behind_tangent_plane_mm']
        if skin[0] is None or abs(skin[3] + 0.01 - s_end) > 0.1:
            raise RuntimeError('magnet pocket %d: skin at the centre %s, meant %.2f' % (i, skin[3], s_end))
        # open to the outside, with MAG_ACCESS_CLEAR of air behind the opening (2026-12-17: since the flower is flatter the pockets
        # point more steeply back, and their axis meets the bulb some way behind the opening)
        h = bvh.ray_cast(P + w * (s_end + 0.5), w, 400.0)
        clear = (400.0 if h[0] is None else h[3] + 0.5) - out[i]['channel_mm']
        if clear < MAG_ACCESS_CLEAR:
            raise RuntimeError('magnet pocket %d: only %.0f mm clear behind its opening (need %.0f)' % (i, clear, MAG_ACCESS_CLEAR))
        out[i]['clear_behind_opening_mm'] = round(min(clear, 400.0), 1)
        out[i]['skin_centre_measured_mm'] = round(skin[3] + 0.01, 2)
    return out


# ============================== ring (2026-12-17) ==============================
# A separate ring carries the ES curve from the top edge of the driver's frame (es.R_S) to the seam (es.R_SEAM) and hides the
# driver's 8 screws. It rests on the flange and on the head's ledge. Three keys on the head's seam wall, unevenly spaced, let it in
# one way only; a dot of neutral silicone on each key keeps it. It prints on its back: the slots over the keys have 45-degree roofs.
KEY_AZ = (0.0, 100.0, 230.0)     # deg from "towards body", as HOLE_AZ
KEY_W, KEY_DEPTH = 6.0, 3.0      # across, and in from the seam wall
KEY_TOP_BELOW_SURFACE = 1.5      # the slots' roofs stay this far under the ring's surface
KEY_LEAD = 0.5                   # 45-degree lead-in on each key's top corners
RING_PLAY = 0.2                  # on the seam radius and round each key
RING_MARK_AZ, RING_MARK_W, RING_MARK_D = 15.0, 1.0, 0.5    # a groove on the ring's rim and one in the seam wall, beside key 0
RING_N = 360                     # straight pieces round the ring
RING_REPORT = {}


def ring_slot_dims():
    """slot over each key, in the ring's back: inner radius, half width, eave and peak heights above the driver's front plane;
    and the key's top"""
    r_in = es.R_SEAM - KEY_DEPTH - RING_PLAY
    half = KEY_W / 2 + RING_PLAY
    peak = es.height(r_in) - KEY_TOP_BELOW_SURFACE       # the surface rises outwards: lowest over the slot's inner end
    eave = peak - half                                   # 45-degree roof from both sides
    return dict(r_in=r_in, half=half, eave=eave, peak=peak, key_top=eave - RING_PLAY)


def az_frame(az, r=0.0):
    """azimuth az (deg from towards the body, as HOLE_AZ): point at radius r on the driver's front plane, radial unit, unit round the axis"""
    a = radians(az)
    er, ec = Vector((sin(a), 0.0, -cos(a))), Vector((cos(a), 0.0, sin(a)))
    return Vector((0.0, RECESS_FRONT, Z4)) + er * r, er, ec


def ring_screws():
    """the driver's 8 screw heads on its flange (es.SCREW), for the fit checks only"""
    out = []
    for k, az in enumerate(HOLE_AZ):
        c, er, ec = az_frame(az, HOLE_PCR)
        d = es.SCREW['d'] / 2
        out.append(sweep_mesh('screwhead%d' % k, [[tuple(c + Vector((0.0, -h, 0.0)) + er * (d * cos(2 * pi * i / 32)) + ec * (d * sin(2 * pi * i / 32)))
                                                   for i in range(32)] for h in (0.0, es.SCREW['h'])]))
    return out


def ring_bvh(ring, rot=0.0, lift=0.0):
    """the ring's BVH turned by rot degrees about the axis and moved lift mm forward"""
    a = radians(rot)
    bm = bmesh.new(); bm.from_mesh(ring.data)
    for v in bm.verts:
        x, z = v.co.x, v.co.z - Z4
        v.co.x, v.co.z, v.co.y = x * cos(a) - z * sin(a), Z4 + z * cos(a) + x * sin(a), v.co.y - lift
    t = BVHTree.FromBMesh(bm); bm.free()
    return t


def build_ring(head):
    """TL2_Ring, revolved: lip at es.R_S from the flange up to the curve, the ES curve out to the seam less the play, the outer
    wall down to the driver's front plane, the back face on the flange and the ledge. Then 8 pockets over the screw heads,
    3 slots over the head's keys, the keys on the head's seam wall, and a mark on both. Returns the ring."""
    ro, cb = es.R_SEAM - RING_PLAY, es.BACK_CHAMFER
    if es.height(es.R_S) < cb + 0.5:
        raise RuntimeError('ring: the lip is only %.2f mm tall, too little for its %.1f mm chamfer' % (es.height(es.R_S), cb))
    rs = np.linspace(ro, es.R_S, int(round((ro - es.R_S) / 0.25)) + 1)
    prof = [(RECESS_FRONT - cb, es.R_S, 'x'), (RECESS_FRONT, es.R_S + cb, 'x'), (RECESS_FRONT, ro - cb, 'x'), (RECESS_FRONT - cb, ro, 'x')] + \
           [(float(es.surface_y(r)), float(r), 'f') for r in rs]           # back edges chamfered: the first layers spread
    ring = revolve_mesh('TL2_Ring', prof, Z4, -1.0, thetas=[2 * pi * k / RING_N for k in range(RING_N)])
    if volume(ring) <= 0.0:
        raise RuntimeError('ring: the revolved outline is inside out')
    up = Vector((0.0, -1.0, 0.0))                 # "height": forward, out of the driver's front plane
    rad = es.POCKET['d'] / 2 / cos(pi / 48)       # 48 sides drawn round the circle, so the pocket is never smaller than its diameter
    for k, az in enumerate(HOLE_AZ):
        c, er, ec = az_frame(az, HOLE_PCR)
        rings = [[(c.x + q * cos(2 * pi * i / 48), y, c.z + q * sin(2 * pi * i / 48)) for i in range(48)]
                 for y, q in ((RECESS_FRONT - es.POCKET['depth'], rad), (RECESS_FRONT - cb, rad), (RECESS_FRONT + 1.0, rad + cb + 1.0))]
        boolean(ring, sweep_mesh('ringpocket%d' % k, rings), 'DIFFERENCE')        # 45-degree mouth
    d = ring_slot_dims()
    r_out = es.R_SEAM + 1.0
    for k, az in enumerate(KEY_AZ):
        c, er, ec = az_frame(az, (d['r_in'] + r_out) / 2)
        h = d['half']
        slot = [(-h - cb - 1.0, -1.0), (h + cb + 1.0, -1.0), (h, cb), (h, d['eave']), (0.0, d['peak']), (-h, d['eave']), (-h, cb)]
        boolean(ring, plate_mesh('ringslot%d' % k, slot, c, ec, up, er, r_out - d['r_in']), 'DIFFERENCE')
        c0, er, ec = az_frame(az, d['r_in'])     # the slot's inner end gets the same 45-degree mouth
        boolean(ring, plate_mesh('ringslotend%d' % k, [(-cb - 1.0, -1.0), (1.0, -1.0), (1.0, cb), (0.0, cb)], c0, er, up, ec, 2 * (h + cb)), 'DIFFERENCE')
        c, er, ec = az_frame(az, es.R_SEAM - KEY_DEPTH / 2 + 0.25)
        h, t = KEY_W / 2, d['key_top']
        key = [(-h, -1.0), (h, -1.0), (h, t - KEY_LEAD), (h - KEY_LEAD, t), (-h + KEY_LEAD, t), (-h, t - KEY_LEAD)]
        boolean(head, plate_mesh('ringkey%d' % k, key, c, ec, up, er, KEY_DEPTH + 0.5), 'UNION')    # 0.5 into the seam wall
    RING_REPORT['marks'] = []                     # grooves on purpose: the audit leaves them out of its surface check
    for ob, r0, r1 in ((ring, ro - 2.3, ro - 0.5), (head, es.R_SEAM + 0.5, es.R_SEAM + 2.5)):
        RING_REPORT['marks'].append(dict(part=ob.name, az=RING_MARK_AZ, w=RING_MARK_W, depth=RING_MARK_D, r=[round(r0, 2), round(r1, 2)]))
        c, er, ec = az_frame(RING_MARK_AZ)
        mark = [(r0, es.height(r0) - RING_MARK_D), (r1, es.height(r1) - RING_MARK_D), (r1, es.height(r1) + 3.0), (r0, es.height(r0) + 3.0)]
        boolean(ob, plate_mesh('ringmark', mark, c, er, up, -ec, RING_MARK_W), 'DIFFERENCE')
    ring.color = (0.75, 0.75, 0.8, 1.0)
    return ring


def check_ring_back(ring):
    """the ring prints on its back, and the first layers spread on the bed: every edge of the back (inner lip, outer rim, the
    pockets' and the slots' mouths) is chamfered es.BACK_CHAMFER at 45 degrees. Rays 0.05 mm in front of the back find each
    edge cut back by the chamfer, and the plastic between a pocket and the lip there is at least es.LIP_WALL_MIN."""
    t, c, y0 = part_bvh(ring), es.BACK_CHAMFER, RECESS_FRONT - 0.05
    want, tol = c - 0.05, 0.1                     # the chamfer's width 0.05 mm in front of the back, and the facets' error
    ro, d = es.R_SEAM - RING_PLAY, ring_slot_dims()
    rad = es.POCKET['d'] / 2

    def hit(o, v):
        o = Vector((o.x, y0, o.z))
        h = t.ray_cast(o, v, 300.0)
        if h[0] is None:
            raise RuntimeError('ring back: a ray from %s found no plastic' % tuple(round(q, 1) for q in o))
        return h[3]
    lip, mouth, walls, outer, sides, ends = [], [], [], [], [], []
    for az in HOLE_AZ:
        o, er, ec = az_frame(az)
        r_lip = hit(o, er); lip.append(r_lip - es.R_S)
        o, er, ec = az_frame(az, HOLE_PCR)
        ds = [hit(o, er * cos(2 * pi * i / 8) + ec * sin(2 * pi * i / 8)) for i in range(8)]
        mouth.append(min(ds) - rad)
        walls.append(HOLE_PCR - ds[4] - r_lip)    # direction 4 points to the axis
    for az in (45.0, 135.0, 195.0, 315.0):        # clear of the slots (0, 100, 230) and the mark (15)
        o, er, ec = az_frame(az, ro + 5.0)
        outer.append(ro - (ro + 5.0 - hit(o, -er)))
    for az in KEY_AZ:
        o, er, ec = az_frame(az, (d['r_in'] + ro) / 2)
        sides += [hit(o, ec) - d['half'], hit(o, -ec) - d['half']]
        ends.append(d['r_in'] - ((d['r_in'] + ro) / 2 - hit(o, -er)))
    got = dict(inner_lip=min(lip), pocket_mouths=min(mouth), outer_rim=min(outer), slot_sides=min(sides), slot_ends=min(ends))
    short = {k: round(v, 3) for k, v in got.items() if v < want - tol}
    if short:
        raise RuntimeError('ring back: edges not chamfered %.2f mm: %s' % (c, short))
    wall = min(walls)
    if wall < es.LIP_WALL_MIN:
        raise RuntimeError('ring back: only %.2f mm between a screw pocket and the inner lip (%.1f needed)' % (wall, es.LIP_WALL_MIN))
    return dict(chamfer_mm=c, chamfer_found_mm=dict((k, round(v, 3)) for k, v in got.items()), pocket_to_lip_wall_mm=round(wall, 3))


def check_ring(head, ring):
    """the ring against the head and the driver: seam step, plastic over the screw pockets, one way in, keys engaged before the
    pockets reach the screws, the seam with the ring 0.2 mm over or under size, the surround, the magnets' web, its mass"""
    if ring is None:
        raise RuntimeError('ring missing')
    d = ring_slot_dims()
    rb, hb = part_bvh(ring), part_bvh(head)
    # seam step, every degree: the ring's surface at its edge against the head's just outside the gap
    step = 0.0
    for k in range(360):
        p_r, er, _ = az_frame(k, es.R_SEAM - RING_PLAY - 0.05)
        p_h = Vector((p_r.x, p_r.y, p_r.z)) + er * (RING_PLAY + 0.1)
        a, b = rb.ray_cast(p_r - Vector((0.0, 60.0, 0.0)), Vector((0.0, 1.0, 0.0)), 80.0), hb.ray_cast(p_h - Vector((0.0, 60.0, 0.0)), Vector((0.0, 1.0, 0.0)), 80.0)
        if a[0] is None or b[0] is None:
            raise RuntimeError('ring: no surface at the seam at %d deg' % k)
        step = max(step, abs(a[0].y - b[0].y))
    if step > 0.3:
        raise RuntimeError('ring: the seam steps %.2f mm (0.3 allowed)' % step)
    # plastic over the screw pockets, square to the surface: from the pockets' ceilings to the ring's front faces
    bm = bmesh.new(); bm.from_mesh(ring.data)
    front = [f for f in bm.faces if f.normal.y < -0.3 and es.R_S + 0.3 < hypot(f.calc_center_median().x, f.calc_center_median().z - Z4) < es.R_SEAM - RING_PLAY - 0.3]
    ceil = {v.index: v.co.copy() for f in bm.faces if f.normal.y > 0.99 and f.calc_center_median().y < RECESS_FRONT - 0.5 for v in f.verts}
    fb = bmesh.new()
    vm = {}
    for f in front:
        fb.faces.new([vm.setdefault(v.index, fb.verts.new(v.co)) for v in f.verts])
    ft = BVHTree.FromBMesh(fb); fb.free(); bm.free()
    if len(ceil) < 8 * 48:
        raise RuntimeError('ring: found %d pocket ceiling corners, 8 x 48 expected' % len(ceil))
    cover = min(ft.find_nearest(p)[3] for p in ceil.values())          # flat ceiling under a gentle slope: thinnest at a corner
    if cover < es.COVER_MIN:
        raise RuntimeError('ring: only %.2f mm of plastic over a screw (%.1f needed)' % (cover, es.COVER_MIN))
    # one way in: turned to each angle, lifted 0.05 mm off the ledge, does it run into a key or a screw head?
    screws = ring_screws()
    sb = [part_bvh(o) for o in screws]
    for o in screws:
        bpy.data.objects.remove(o, do_unlink=True)
    fits = []
    for rot in (0.0, 1.0, -1.0, 90.0, 180.0, 270.0):
        t = ring_bvh(ring, rot, 0.05)
        if not t.overlap(hb) and not any(t.overlap(o) for o in sb):
            fits.append(rot)
    if fits != [0.0]:
        raise RuntimeError('ring: it fits at %s degrees, only 0 wanted' % fits)
    # the keys engage before the ring's pockets reach the screw heads
    tops = []
    for az in KEY_AZ:
        c, er, ec = az_frame(az, es.R_SEAM - KEY_DEPTH / 2)
        h = hb.ray_cast(c - Vector((0.0, 40.0, 0.0)), Vector((0.0, 1.0, 0.0)), 60.0)
        if h[0] is None or not (RECESS_FRONT - 20.0 < h[0].y < RECESS_FRONT - 0.5):
            raise RuntimeError('ring: no key at %.0f degrees' % az)
        tops.append(RECESS_FRONT - h[0].y)
    engage = min(tops) - es.SCREW['h']
    if engage < 1.0:
        raise RuntimeError('ring: the keys engage only %.2f mm before the screws (1.0 wanted)' % engage)
    # printed 0.2 mm too big across (0.1 on the radius): still goes in at 0 degrees; 0.2 too small: the seam steps at most 0.3 mm
    def scaled(dr):
        f = (es.R_SEAM - RING_PLAY + dr) / (es.R_SEAM - RING_PLAY)
        bm = bmesh.new(); bm.from_mesh(ring.data)
        for v in bm.verts:
            v.co.x, v.co.z, v.co.y = v.co.x * f, Z4 + (v.co.z - Z4) * f, v.co.y - 0.05
        t = BVHTree.FromBMesh(bm); bm.free()
        return t
    big_in = not scaled(0.1).overlap(hb) and not any(scaled(0.1).overlap(o) for o in sb)
    small = scaled(-0.1)
    tight = 0.0
    for k in range(360):
        p_r, er, _ = az_frame(k, es.R_SEAM - RING_PLAY - 0.15)
        a, b = small.ray_cast(p_r - Vector((0.0, 60.0, 0.0)), Vector((0.0, 1.0, 0.0)), 80.0), hb.ray_cast(p_r + er * (RING_PLAY + 0.25) - Vector((0.0, 60.0, 0.0)), Vector((0.0, 1.0, 0.0)), 80.0)
        tight = max(tight, abs(a[0].y + 0.05 - b[0].y))
    plus_minus = big_in and tight <= 0.3
    if not plus_minus:
        raise RuntimeError('ring: 0.2 mm too big it goes in: %s; 0.2 mm too small the seam steps %.2f mm' % (big_in, tight))
    guard = bpy.data.objects.get('TL2_Guard')
    if guard is None:
        raise RuntimeError('ring: build the guard first, it stands in front of the ring')
    gclear = min(rb.find_nearest(v.co)[3] for v in guard.data.vertices)
    if gclear < 0.15:                             # as for the head (build_guard)
        raise RuntimeError('ring: the guard comes within %.2f mm of it' % gclear)
    # the surround: nothing of the ring inside the frame's edge
    inner = min(hypot(v.co.x, v.co.z - Z4) for v in ring.data.vertices)
    if inner < es.R_S - 0.01:
        raise RuntimeError('ring: reaches r %.2f, inside the frame edge %.1f' % (inner, es.R_S))
    web = min(p['web_to_ring_mm'] for p in GUARD_REPORT['pockets'])
    if web < MAG_SEAM_WEB:
        raise RuntimeError('ring: %.2f mm between the seam wall and a magnet pocket' % web)
    back = check_ring_back(ring)
    return dict(seam_step_mm=round(step, 3), magnet_web_mm=web, pocket_cover_mm=round(cover, 3), fits_at_deg=fits,
                key_engage_before_pockets_mm=round(engage, 2), key_top_mm=round(min(tops), 2), slot=dict((k, round(v, 2)) for k, v in d.items()),
                fit_at_plus_minus_0_2=plus_minus, seam_step_at_minus_0_2_mm=round(tight, 3), inner_r=round(inner, 2), guard_clear_mm=round(gclear, 2),
                back=back, mass_g=round(volume(ring) * PETG * 1000.0, 1))


def hull_object(name, pts):
    bm = bmesh.new()
    for c in pts:
        bm.verts.new(c)
    r = bmesh.ops.convex_hull(bm, input=bm.verts[:])
    junk = list({e for e in r['geom_interior'] + r['geom_unused'] if isinstance(e, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(bm, geom=junk, context='VERTS')
    return new_object(name, bm)


def build_guard(head):
    """the driver protector, in place on the waveguide. Printed with its front face on the bed (print-up = +y), so
    every face that looks towards the front must rise at 45 degrees or steeper and nothing may start in the air; checked.
    Raises if it touches the head, comes nearer the driver than GUARD_CLEAR, or a foot has no lip in front of its disc
    or no way in from behind.
    Returns the guard and its report; makes the plugs that close the feet (guard_plugs)."""
    H, W = GUARD_ARM_H, GUARD_ARM_W
    yf = RECESS_FRONT - GUARD_CLEAR - H           # front face: the bed
    sec = [(-W / 2, 0.0), (W / 2, 0.0), (W / 2, H - 2.5), (W / 2 - 1.2, H), (-W / 2 + 1.2, H), (-W / 2, H - 2.5)]   # (round the axis, depth)
    ax = Vector((0.0, 0.0, Z4))
    guard = sweep_mesh('TL2_Guard', [[(GUARD_HUB_R * q * cos(2 * pi * k / 24), yf + dy, Z4 + GUARD_HUB_R * q * sin(2 * pi * k / 24))
                                      for k in range(24)] for dy, q in ((0.0, 1.0), (H - 2.5, 1.0), (H, 0.8))])
    rf, rp, feet, steep, seats = GUARD_FOOT_D / 2, MAG_POCKET_D / 2, [], 90.0, []
    for i, az in enumerate(GUARD_AZ):
        fr = guard_frame(az); P, n, t, ec, er = fr
        rim = seat_extremes(fr, rf)[1] + GUARD_FACE_GAP   # the foot's face, resting on the highest points of the waveguide under it
        face, back = rim + GUARD_LIP_T, rim + GUARD_FOOT_T   # the piece's face, behind the lip; the foot's back
        puck = [P + n * o + t * (rf * cos(2 * pi * k / 40)) + ec * (rf * sin(2 * pi * k / 40)) for o in (rim, back) for k in range(40)]
        low = min(puck, key=lambda c: c.y)        # the foot's corner nearest the bed
        r_end = hypot(low.x, low.z - Z4) - 0.8 * (low.y - yf)
        pad = [ax + er * r + ec * c + Vector((0.0, yf + d, 0.0)) for r in (r_end - GUARD_PAD[1], r_end)
               for c in (-GUARD_PAD[0] / 2, GUARD_PAD[0] / 2) for d in (0.0, 1.0)]
        ring = [t * cos(2 * pi * k / 40) + ec * sin(2 * pi * k / 40) for k in range(40)]   # the foot's tube, along its pocket down to the bed,
        bed = [P + u * rf + n * ((yf - (P + u * rf).y) / n.y) for u in ring]   # so the pocket comes out on the bed and no sliver of it starts in the air
        foot = hull_object('guardfoot%d' % i, puck + pad + bed)
        for f in foot.data.polygons:              # printed front face down: no face may hang flatter than 45 degrees
            if f.normal.y < -1e-4 and max(foot.data.vertices[v].co.y for v in f.vertices) > yf + 1e-3:
                steep = min(steep, math.degrees(math.acos(min(1.0, -f.normal.y))))
        a = math.radians(GUARD_SEAT_SLOPE)        # the lip's underside: its face looks into the pocket, n cos a - (radial) sin a
        under = min(math.degrees(math.acos(min(1.0, -g.y))) for g in
                    (n * cos(a) - (t * cos(2 * pi * k / 360) + ec * sin(2 * pi * k / 360)) * sin(a) for k in range(360)) if g.y < -1e-4)
        if under < 44.5:
            raise RuntimeError('guard foot %d: the lip under its disc hangs at %.1f degrees from level in print' % (i, under))
        steep = min(steep, under)
        boolean(guard, foot, 'UNION')
        arm = sweep_mesh('guardarm%d' % i, [[tuple(ax + er * r + ec * c + Vector((0.0, yf + d, 0.0))) for (c, d) in sec] for r in (1.0, r_end)])
        boolean(guard, arm, 'UNION')
        seats.append((fr, rim, face))
        feet.append(dict(azimuth_deg=az, foot_face_above_tangent_plane_mm=round(rim, 2), arm_end_r=round(r_end, 1)))
    if steep < 44.5:
        raise RuntimeError('guard: a foot hangs at %.1f degrees from level in print' % steep)
    whole = bpy.data.objects.new('guard_whole', guard.data.copy()); bpy.context.scene.collection.objects.link(whole)
    plugs = guard_plugs(whole, seats[0])          # the four seats are alike (90 degrees apart on a waveguide with four petals)
    bpy.data.objects.remove(whole)
    ts = math.tan(math.radians(GUARD_SEAT_SLOPE))
    for i, (fr, rim, face) in enumerate(seats):   # the lip's opening, the cone under it, then the pocket right through the foot
        P, n, t, ec, er = fr
        top = face - (MAG_D - GUARD_LIP_D) / 2 * ts   # the cone meets the disc's edge exactly at its face
        prof = [(rim - 3.0, GUARD_LIP_D / 2), (top, GUARD_LIP_D / 2), (top + (rp - GUARD_LIP_D / 2) * ts, rp), (face + 60.0, rp)]
        boolean(guard, sweep_mesh('guardpocket%d' % i, [[tuple(P + n * so + t * (r * cos(2 * pi * k / 96)) + ec * (r * sin(2 * pi * k / 96)))
                                                        for k in range(96)] for so, r in prof]), 'DIFFERENCE')
    bm = bmesh.new(); bm.from_mesh(guard.data); bm.normal_update()   # printed front face down: no face above the bed hangs flatter
    flat = [(math.degrees(math.acos(min(1.0, -f.normal.y))), f.calc_center_median()) for f in bm.faces   # than 45 degrees, and nothing
            if f.normal.y < -math.cos(math.radians(44.5)) and min(v.co.y for v in f.verts) > yf + 0.05]     # starts in the air
    lows = [v.co.copy() for v in bm.verts if v.co.y > yf + 0.05 and v.link_edges and all(e.other_vert(v).co.y > v.co.y + 1e-4 for e in v.link_edges)]
    bm.free()
    if flat:
        a, c = min(flat, key=lambda x: x[0])
        raise RuntimeError('guard: %d faces hang flatter than 45 degrees in print, the flattest %.1f at (%.1f, %.1f, %.1f)' % (len(flat), a, c.x, c.y, c.z))
    if lows:
        raise RuntimeError('guard: %d points start in the air in print, the first %.1f mm above the bed' % (len(lows), min(c.y for c in lows) - yf))
    gt = part_bvh(guard)
    for i, (fr, rim, face) in enumerate(seats):
        P, n, t, ec, er = fr
        if gt.ray_cast(P + n * (face + 1.0), n, 100.0)[0] is not None:
            raise RuntimeError('guard foot %d: its pocket does not open behind' % i)
        for k in range(8):                        # the lip must stand in front of the disc's edge all round, where the disc's face is
            edge = P + n * (face + 1.0) + (t * cos(k * pi / 4) + ec * sin(k * pi / 4)) * (MAG_D / 2 - 0.02)
            h = gt.ray_cast(edge, -n, 3.0)
            if h[0] is None or abs(h[3] - 1.0 - 0.02 * ts) > 0.05:
                raise RuntimeError('guard foot %d: no lip in front of the piece\'s edge at %d degrees' % (i, k * 45))
            inner = P + n * (face + 1.0) + (t * cos(k * pi / 4) + ec * sin(k * pi / 4)) * (MAG_D / 2 - GUARD_LIP_MIN_OVER)
            if gt.ray_cast(inner, -n, 3.0)[0] is None:
                raise RuntimeError('guard foot %d: the lip overlaps the disc by less than %.1f mm at %d degrees' % (i, GUARD_LIP_MIN_OVER, k * 45))
    hb, gb = part_bvh(head), part_bvh(guard)
    if hb.overlap(gb):
        raise RuntimeError('guard: it cuts into the head')
    near, worst_y = 99.0, -1e9
    for v in guard.data.vertices:
        near = min(near, hb.find_nearest(v.co)[3])
        if hypot(v.co.x, v.co.z - Z4) < RECESS_R:
            worst_y = max(worst_y, v.co.y)
    if near < 0.15:
        raise RuntimeError('guard: only %.2f mm from the head' % near)
    if worst_y > RECESS_FRONT - GUARD_CLEAR + 0.01:
        raise RuntimeError('guard: %.1f mm in front of the flange, less than %.1f' % (RECESS_FRONT - worst_y, GUARD_CLEAR))
    bb = bbox(guard)
    vol = volume(guard) / 1000.0
    guard.color = (0.95, 0.5, 0.1, 1.0); guard.hide_render = True
    return guard, dict(feet=feet, front_face_y=round(yf, 2), front_face_behind_head_front_mm=round(yf - bbox(head)[2], 1),
                       arms_in_front_of_flange_mm=round(RECESS_FRONT - (yf + H), 1), nearest_to_head_mm=round(near, 2),
                       flattest_face_in_print_deg=round(steep, 1), plastic_cm3=round(vol, 1), grams=round(vol * PETG * 1e6),
                       size_xz_mm=[round(bb[1] - bb[0], 1), round(bb[5] - bb[4], 1)], height_in_print_mm=round(bb[3] - bb[2], 1),
                       lip=dict(disc_face_behind_foot_face_mm=GUARD_LIP_T, opening_d_mm=GUARD_LIP_D, over_disc_edge_mm=round((MAG_D - GUARD_LIP_D) / 2, 2),
                                underside_cone_deg=GUARD_SEAT_SLOPE),
                       pocket=dict(d_mm=MAG_POCKET_D, through=True), plugs=plugs,
                       magnet_to_piece_gap_mm=round(MAG_SKIN - seat_extremes(seats[0][0], MAG_POCKET_D / 2)[0] + seats[0][2], 2))


def guard_plugs(whole, seat):
    """what the pocket takes out of a foot behind its disc, as plugs that close the foot again, flush with its
    outside: four in a row, turned to stand on their flat end in print (print-up = +y, like the guard); hidden;
    exported by analysis/export_stl.py. A plug carries only the disc's weight: a snug fit or a dab of silicone holds it."""
    fr, rim, face = seat; P, n, t, ec, er = fr
    R = n.rotation_difference(Vector((0.0, 1.0, 0.0))).to_matrix()
    s0 = face + GUARD_DISC_T + GUARD_PLUG_PLAY
    src = bpy.data.objects.new('plugsrc', whole.data.copy()); bpy.context.scene.collection.objects.link(src)
    boolean(src, tilted_cylinder('plugcyl', P, n, t, ec, GUARD_PLUG_D / 2, s0, face + 60.0), 'INTERSECT')
    if nonmanifold(src) or volume(src) < 100.0:
        raise RuntimeError('guard plug: not a closed solid (%s open edges)' % nonmanifold(src))
    one = [R @ (v.co - (P + n * s0)) for v in src.data.vertices]
    bm = bmesh.new()                              # the boolean's faces are copied as they are, not triangulated again
    for k in range(len(GUARD_AZ)):
        off = Vector((30.0 * (k - (len(GUARD_AZ) - 1) / 2), 0.0, Z4 - 150.0))
        part = bmesh.new(); part.from_mesh(src.data)
        for v, c in zip(part.verts, one):
            v.co = c + off
        me = bpy.data.meshes.new('plugpart'); part.to_mesh(me); part.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new('TL2_GuardPlugs'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('TL2_GuardPlugs', me); bpy.context.scene.collection.objects.link(ob)
    if nonmanifold(ob):
        raise RuntimeError('guard plugs: %d open edges' % nonmanifold(ob))
    ob.hide_render = True; ob.hide_viewport = True
    out = dict(count=len(GUARD_AZ), d_mm=GUARD_PLUG_D, length_mm=round(max(c.y for c in one), 1), cm3_each=round(volume(src) / 1000.0, 2),
               behind_disc_mm=[MAG_D, GUARD_DISC_T])
    bpy.data.objects.remove(src)
    return out


def guard_extras(head):
    """a piece of the head round the first seat, with its pocket, to try magnets and discs on before the head is
    printed. Hidden; exported by analysis/export_stl.py."""
    P, n, t, ec, er = guard_frame(GUARD_AZ[0])
    test = bpy.data.objects.new('TL2_MagnetTest', head.data.copy()); bpy.context.scene.collection.objects.link(test)
    box = sweep_mesh('magtestbox', [[tuple(Vector((0.0, y, Z4)) + ec * c + er * r) for (c, r) in ((-20.0, 92.0), (20.0, 92.0), (20.0, 142.0), (-20.0, 142.0))]
                                    for y in (P.y - 26.0, P.y + 33.0)])
    boolean(test, box, 'INTERSECT')
    if nonmanifold(test) or volume(test) < 20000.0:
        raise RuntimeError('magnet test piece: not a closed solid (%s open edges, %.1f cm3)' % (nonmanifold(test), volume(test) / 1000.0))
    test.hide_render = True; test.hide_viewport = True
    return dict(test_piece_cm3=round(volume(test) / 1000.0, 1), test_piece_bbox=[round(c, 1) for c in bbox(test)])


# ============================== ornament (2026-12-14) ==============================
# A Greek key, engraved: a stripe along the spine (head, rear cap, back of the body) and a ring round the name on the base.
# Engraved and not raised, because a ledge that stands out in print calls for supports, and the cap has 2 mm to spare on the bed.
# Only the outside is cut, 1 mm of the 6 mm wall. The drawing and the cutting tools are in ornament.py; leave out of this list
# what you do not want, or set TL2_ORNAMENT (empty: none).
ORNAMENT = tuple(k for k in os.environ.get('TL2_ORNAMENT', 'stripe,ring,name').split(',') if k)
# from just behind the waveguide's edge, where its back begins, to the cone under the rear collar. The start follows the edge above
# the driver (2026-12-17). 14.3 mm behind it along Y: the stripe is shorter than on 2026-12-14 (then 12.6, Y -127.5), and at 12.6 its
# 20 keys stood 4.02 mm apart, more than ornament.STEP; the grooves' lean on the 45-degree cone then folded a line's floor.
# At 14.3 they stand 3.99 apart.
STRIPE_HEAD_Y = (float(front_y(RIM_LO, pi)) + 14.3, 172.6)
STRIPE_CAP_DEG = 83.0            # up and down from straight back, seen from the middle of the cap's joint face: short of the flange
STRIPE_BODY = (125.0, 104.0, 88.0, -29.0, 45.0)   # rear lower bend: centre y and z, start radius (inside the bay's bars), angles
#                                  from straight back: from the bay's bars up to where the collar covers it
ORNAMENT_REPORT = {}


def engrave(head, body, cap):
    """cut the ornament into the three parts and check it: depth, wall left behind it, distance to the waveguide's front
    edge, ring in the middle of the base's flat roof"""
    def radial(cy, cz, r, a0, a1):
        return [((0.01, cy + r * cos(a), cz + r * sin(a)), (0.0, -cos(a), -sin(a))) for a in np.radians(np.arange(a0, a1, 0.1))]

    def cut(part, label, made):
        bm, info, floor = made
        tool = bpy.data.objects.new('ornament_' + label, bpy.data.meshes.new('ornament_' + label))
        bm.to_mesh(tool.data); bm.free()
        bpy.context.scene.collection.objects.link(tool)
        tool.data.materials.append(groove)         # for pictures only: the grooves as if filled with paint
        if len(part.data.materials) == 0:
            part.data.materials.append(plastic)
        part.data.materials[0] = plastic           # the booleans before this one may have left an empty slot
        skin = part_bvh(part)
        # what is cut away, measured by itself. The part's volume before and after says nothing about so little: each boolean splits
        # the part's slightly twisted faces along other diagonals, which moves the total by more than the letters hold.
        piece = bpy.data.objects.new('ornament_piece', part.data.copy()); bpy.context.scene.collection.objects.link(piece)
        boolean(piece, tool, 'INTERSECT', keep_tool=True)
        removed = volume(piece)
        me = piece.data; bpy.data.objects.remove(piece); bpy.data.meshes.remove(me)
        boolean(part, tool, 'DIFFERENCE')
        now = part_bvh(part)
        left, deep = 99.0, []
        for p in floor:
            near = skin.find_nearest(p)
            deep.append(near[3])
            h = now.ray_cast(p - near[1] * 0.05, -near[1], 100.0)
            if h[0] is not None:
                left = min(left, h[3] + 0.05)
        info.update(removed_cm3=round(removed / 1000.0, 2), wall_left_mm=round(left, 2),
                    floor_below_surface_mm=[round(min(deep), 2), round(max(deep), 2)])
        share = removed / (info['area_mm2'] * info['depth_mm'])            # below 1: the grooves' walls lean inwards
        info['area_mm2'] = round(info['area_mm2'], 1)
        if not 0.6 < share < 1.02 or left < 4.5 or min(deep) < 0.8 * info['depth_mm'] or max(deep) > 1.1 * info['depth_mm']:
            raise RuntimeError('ornament %s: cut %.2f of its volume, %s' % (label, share, info))
        ORNAMENT_REPORT[label] = info

    plastic, groove = bpy.data.materials.new('plastic'), bpy.data.materials.new('groove')
    plastic.diffuse_color, groove.diffuse_color = (0.80, 0.78, 0.74, 1.0), (0.03, 0.03, 0.035, 1.0)
    if 'stripe' in ORNAMENT:
        bvh = part_bvh(head)
        tops = [bvh.ray_cast(Vector((0.01, y, Z4 + 700.0)), Vector((0.0, 0.0, -1.0)))[0] for y in np.arange(YM, -100.0, 0.25)]
        crest = max((p for p in tops if p is not None), key=lambda p: p.z)          # the waveguide's edge straight above the driver
        cut(head, 'stripe_head', ornament.stripe(bvh, [((0.01, y, Z4 + 700.0), (0.0, 0.0, -1.0)) for y in np.arange(*STRIPE_HEAD_Y, 0.5)], -1))      # the head prints with -Y up
        y, z = ORNAMENT_REPORT['stripe_head']['from_yz']
        gap = hypot(y - crest.y, z - crest.z)
        ORNAMENT_REPORT['stripe_head']['behind_front_edge_mm'] = round(gap, 1)
        if gap < 8.0 or y < crest.y:
            raise RuntimeError('ornament: the stripe comes within %.1f mm of the waveguide' % gap)
        cut(cap, 'stripe_cap', ornament.stripe(part_bvh(cap), radial(JOINT_Y, ZMID, 400.0, -STRIPE_CAP_DEG, STRIPE_CAP_DEG), 1))
        cut(body, 'stripe_body', ornament.stripe(part_bvh(body), radial(*STRIPE_BODY), 1))
    if 'ring' in ORNAMENT or 'name' in ORNAMENT:
        bvh, z0 = part_bvh(body), FLOOR + 2 * BM + WALL                # before either is cut: both follow the bare roof
        front, rear = ornament.flat_ends(bvh, YMB + 3.0, z0)
        yc = (front + rear) / 2
        for label, make in (('ring', ornament.ring), ('name', ornament.name)):
            if label in ORNAMENT:
                cut(body, label, make(bvh, yc, z0))
        ORNAMENT_REPORT['centre'] = dict(y=round(yc, 1), flat_from_to=[round(front, 1), round(rear, 1)],
                                         free_in_front_and_behind_mm=[round(yc - ornament.RING_R - front, 1), round(rear - yc - ornament.RING_R, 1)])
    # No ceilings in the grooves of the two parts that print with supports: the slicer would put trees under them. The head prints
    # without. Its outside overhangs by itself behind the waveguide (45 degrees) and on the lower bulb (30), so the upper edges of
    # the keys stay ledges there, 1 mm deep at most: reported, not refused.
    for part, up in ((head, -1), (body, 1), (cap, 1)):
        slots = [m.name if m else '' for m in part.data.materials]
        flat = [p.area for p in part.data.polygons if 'groove' in slots and slots[p.material_index] == 'groove' and -up * p.normal.y > cos(radians(32.0))]
        ORNAMENT_REPORT.setdefault('ceilings_mm2', {})[part.name] = round(sum(flat), 1)
        if part is not head and sum(flat) > 3.0:
            raise RuntimeError('ornament: %.1f mm2 of ceilings in the grooves of %s' % (sum(flat), part.name))
    print('ORNAMENT', json.dumps(ORNAMENT_REPORT))


def clean(ob):
    """merge near-duplicate vertices and drop sliver faces left by the booleans; keep the result only if still closed"""
    backup = ob.data.copy()
    n0, leave = len(ob.data.polygons), []
    bm = bmesh.new(); bm.from_mesh(ob.data); crossed = bool(self_crossings(bm)); bm.free()     # did the booleans leave any?
    for rad in (3.0, 3.0, 6.0, 12.0, 24.0):                            # dissolving a row of slivers can tear a long thin hole (version 3's body, along
        # the fill's roof, 2026-12-12) or fold neighbours through each other where there was no crossing before (same roof).
        # Leave the slivers round such a spot as they are (3 mm, more if that is not enough) and start again.
        bm = bmesh.new(); bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if not any((v.co - c).length < rad for c in leave)], dist=0.003)
        bmesh.ops.dissolve_degenerate(bm, dist=0.003, edges=[e for e in bm.edges if not any((v.co - c).length < rad for v in e.verts for c in leave)])
        torn = [e for e in bm.edges if len(e.link_faces) == 1 and e.calc_length() > 0.15]
        bad = [v.co.copy() for e in torn for v in e.verts]
        if not bad and not crossed:
            bad = [c.copy() for pr in self_crossings(bm) for c in pr]
        if not bad:
            break
        leave += bad
        bm.free()
    else:
        raise RuntimeError('%s: the clean-up tears the surface at %s' % (ob.name, tuple(round(c, 1) for c in leave[-1])))
    if leave:
        print('clean', ob.name, 'left slivers alone near', sorted({tuple(round(c) for c in v) for v in leave}))
    # where coplanar walls of two outer solids were united, zero-area slivers can cross their neighbours (the
    # 2026-12-08 shape audit found two crossing triangle pairs at X 93.5, Y 104, where run 2's outer solid ends):
    # collapse the short edges within 0.5 mm of such a crossing's corners only. Collapsing round every zero-area face instead
    # folded one at the tray's rear corner into a sheet of no thickness.
    pairs = self_crossings(bm)
    if pairs:
        spots = [c for pr in pairs for c in pr]
        near = [e for e in bm.edges if any((e.verts[0].co - c).length < 0.5 or (e.verts[1].co - c).length < 0.5 for c in spots)]
        bmesh.ops.dissolve_degenerate(bm, edges=near, dist=0.25)
        left = self_crossings(bm)
        print('clean', ob.name, 'crossing triangle pairs', len(pairs), '->', len(left))
        if left:
            raise RuntimeError('%s: %d triangle pairs still cross after the clean-up, e.g. at %s' % (ob.name, len(left), tuple(round(c, 2) for c in left[0][0])))
    # dissolving a sliver can leave a hole a few hundredths of a millimetre across, with a loose edge beside it (the
    # body at X +-39.8 on the fill's roof, 2026-12-10; the whole clean-up was then thrown away and the crossing
    # triangles stayed in the part). Close such holes by merging their corners; anything larger is left to fail below.
    wire = [e for e in bm.edges if not e.link_faces]
    if wire:
        bmesh.ops.delete(bm, geom=wire, context='EDGES')
    open_v = {}
    for e in bm.edges:
        if len(e.link_faces) == 1:
            for v in e.verts:
                open_v.setdefault(v, []).append(e.other_vert(v))
    seen, holes = set(), 0
    for v0 in list(open_v):
        if v0 in seen:
            continue
        group, stack = [], [v0]
        while stack:
            v = stack.pop()
            if v in seen:
                continue
            seen.add(v); group.append(v)
            stack.extend(open_v[v])
        mid = sum((v.co for v in group), Vector()) / len(group)
        if max((v.co - mid).length for v in group) < 0.15:
            bmesh.ops.pointmerge(bm, verts=group, merge_co=mid); holes += 1
    if holes:
        print('clean', ob.name, 'micro-holes closed', holes)
    loose = [v for v in bm.verts if not v.link_edges]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ok = all(e.is_manifold for e in bm.edges) and len(bm.faces) > 0 and not self_crossings(bm)
    n1 = len(bm.faces)
    if ok:
        bm.to_mesh(ob.data); bm.free()
        bpy.data.meshes.remove(backup)
    else:
        raise RuntimeError('%s: not closed after the clean-up' % ob.name)
    print('clean', ob.name, 'faces', n0, '->', n1)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.001; sc.unit_settings.length_unit = 'MILLIMETERS'
    head, head_info = build_head()
    GUARD_REPORT.update(pockets=magnet_pockets(head))
    body, F = build_body()
    cap, C = build_cap()
    engrave(head, body, cap)
    if os.environ.get('TL2_PRECLEAN'):            # diagnosis only: the parts as the booleans left them
        bpy.ops.wm.save_as_mainfile(filepath=os.environ['TL2_PRECLEAN'], copy=True)
    for ob in (head, body, cap):
        clean(ob)
    guard, ginfo = build_guard(head)
    clean(guard)
    GUARD_REPORT.update(guard=ginfo, **guard_extras(head))
    print('GUARD', json.dumps(GUARD_REPORT))
    ring = build_ring(head)
    clean(ring); clean(head)
    RING_REPORT.update(check_ring(head, ring))
    print('RING', json.dumps(RING_REPORT))
    fm, e = F[-1], lip_e(YMB + PRINT_FILM_T) - PRINT_FILM_GAP          # the loose plate inside the mouth, for printing only
    film = sweep_mesh('TL2_PrintFilm', [se_ring(dict(fm, c=(y, fm['c'][1])), da=e, dt=e, db=e) for y in (YMB, YMB + PRINT_FILM_T)])
    for k, x0 in enumerate(RIB_X + FIN_X):       # the ribs and fins stand on the bed too: the plate leaves them room
        slot = [(YMB - 1.0, -50.0), (YMB + PRINT_FILM_T + 1.0, -50.0), (YMB + PRINT_FILM_T + 1.0, 200.0), (YMB - 1.0, 200.0)]
        boolean(film, plate_mesh('filmslot%d' % k, slot, (x0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0),
                                 LONG_T + 2 * PRINT_FILM_GAP), 'DIFFERENCE')
    film.hide_render = True; film.hide_viewport = True
    joint = check_joint((head, body, cap))
    pads = check_pads(head, body)
    head_wall = check_head_wall(head)
    board = check_board(body)
    handles = check_handles((head, body, cap))
    print('HANDLES', json.dumps(handles))
    pods = check_pods(body)
    grooves = check_grooves(head, body, cap)
    cable = check_cable(cap)
    wool = check_wool({'cap': cap, 'body': body, 'head': head})
    print('WOOL', json.dumps(wool), json.dumps([(g['leg'], g['hooks_y'], g['s_hooks_mm'], len(g['fins']),
                                                   max(f['overhang_deg'] or 0.0 for f in g['fins']),
                                                   min(f['eye_web_mm'] for f in g['fins'])) for g in WOOL_REPORT]))
    print('GROOVES', json.dumps(grooves)); print('CABLE', json.dumps(cable)); print('CAPFILL', json.dumps(CAP_FILL_REPORT))
    print('HEADINFO', json.dumps(head_info)); print('JOINT', json.dumps(joint)); print('PADS', json.dumps(pads)); print('HEADWALL', json.dumps(head_wall))
    print('BOARD', json.dumps(board)); print('PODS', json.dumps(pods))
    print('RIBHOLES', json.dumps([(r['rib'], r['part'], r['where'], len(r['holes']), r['removed_cm3']) for r in RIB_HOLES]))
    # the board itself, for looking at only (not printed): its parts' boxes at rest
    bm = bmesh.new()
    for part in BOARD_PARTS:
        x0, x1, y0, y1, z0, z1 = board_box(part)
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @
                              Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1.0)))
    me = bpy.data.meshes.new('TL2_BoardProxy'); bm.to_mesh(me); bm.free()
    proxy = bpy.data.objects.new('TL2_BoardProxy', me); sc.collection.objects.link(proxy)
    proxy.color = (0.15, 0.45, 0.2, 1.0); proxy.hide_render = True

    # ---- stations along the air path (s = 0 at the driver seat)
    def dist(f, g):
        return sqrt((f['c'][0] - g['c'][0]) ** 2 + (f['c'][1] - g['c'][1]) ** 2)

    stations = []
    y = BULB[0][0]                                # first station where the bore is back to full size
    while y < YJ:
        stations.append(dict(part='head', seg='bulb', s=y - Y_SEAT, c=[0.0, y, Z4], tan=[0.0, 1.0, 0.0], hd=[0.0, 0.0, 1.0],
                             area=head_area(y), half_w=bulb_r(y), half_h=bulb_r(y), ribs=0, n=2.0))
        y += 12.0
    s = (YJ - Y_SEAT) + GASKET
    for i, f in enumerate(C):
        if i > 0:
            s += dist(f, C[i - 1])
        if i % 4 == 2:
            stations.append(dict(part='cap', seg='cap', s=s, c=[0.0, f['c'][0], f['c'][1]], tan=[0.0, f['tan'][0], f['tan'][1]],
                                 hd=[0.0, f['hd'][0], f['hd'][1]], area=fr_area(f), half_w=f['a'], half_h=f['bt'], ribs=0, n=f['n']))
    cable['s_from_seat_mm'] = round(s - (cable['centres_xy'][0][1] - YJC))   # the cap's centre line ends at the joint, running along -y
    print('CABLE s', cable['s_from_seat_mm'])
    s += GASKET
    for i, f in enumerate(F):
        if i > 0:
            s += dist(f, F[i - 1])
        ribs = 0.0
        if f['seg'] == 'front_bend':
            ribs = float(len(FRONT_RIB_X))
        if f['seg'] in ('rear_bend', 'run1'):
            ribs = len(RIB_X) * (rib_share(f) if f['seg'] == 'rear_bend' else 1.0)
            if f['seg'] == 'run1':                # short fins: full height up to y1, then a 45-degree slanted end
                y1 = YMB + 4.0 + FIN_LEN; h2 = 2 * run1_b(y1, YT)[0]
                yy = f['c'][0]
                ribs += len(FIN_X) * (1.0 if yy <= y1 else max(0.0, (y1 + h2 - yy) / h2))
        take = (f['seg'] in ('run3', 'run2') and i % 2 == 1) or (f['seg'] in ('front_bend', 'rear_bend') and i % 4 == 2) or                (f['seg'] == 'run1' and i % 3 == 0 and f['c'][0] > YMB + 6.0)
        if take:
            stations.append(dict(part='body', seg=f['seg'], s=s, c=[0.0, f['c'][0], f['c'][1]], tan=[0.0, f['tan'][0], f['tan'][1]],
                                 hd=[0.0, f['hd'][0], f['hd'][1]], area=fr_area(f), half_w=f['a'], half_h=f['bt'], ribs=ribs, n=f['n']))
    path_len_frames = s
    line_len = sum(LENGTHS.values())

    report = dict(
        blender=bpy.app.version_string,
        params=dict(Z3=Z3, Z4=Z4, ZMID=ZMID, YF=YF, YR=YR, YT=YT, YM=YM, YJ=YJ, YJC=YJC, B1=B1, B2=B2, BM=BM, D_AX=D_AX,
                    PVF_Z=PVF_Z, PVR_Z=PVR_Z, WALL=WALL, FLOOR=FLOOR, RIM_LO=RIM_LO, RIM_HI=RIM_HI, RIM_BEND_W=RIM_BEND_W, RIM_BEND_R=RIM_BEND_R, YMB=YMB, REAR_SHIFT=REAR_SHIFT, MOUTH_RECESS=MOUTH_RECESS,
                    TRAY_RIM=TRAY_RIM, TRAY_YR=TRAY_YR, TRAY_END=TRAY_END, BOARD_Y=BOARD_Y, BOARD_Z=BOARD_Z, POD_X=POD_X, POD_Y=list(POD_Y),
                    mouth_inner_w=2 * A_MOUTH, A_W=A_W, A_REAR=A_REAR, A_MOUTH=A_MOUTH, RIB_X=list(RIB_X), FIN_X=list(FIN_X), mouth_inner_h=2 * BM),
        lengths=LENGTHS, line_length=line_len, line_length_from_frames=path_len_frames, head_info=head_info,
        stations=stations, joint=joint, pads=pads, head_wall=head_wall, board=board, floor_pods=pods, handles=handles, crevice_fill=FILL_REPORT, cap_crotch_fill=CAP_FILL_REPORT, tray_fill=TRAY_FILL_REPORT, grooves=grooves, cable=cable,
        wool=dict(summary=wool, gates=WOOL_REPORT, t_mm=WOOL_T, h_mm=WOOL_H, ramp_deg_from_vertical=round(math.degrees(math.atan(1.0 / WOOL_RAMP)), 1),
                  eye_mm=[2 * WOOL_EYE[0], 2 * WOOL_EYE[1]], s_end_mm=WOOL_S_END),
        rib_holes=dict(rim_mm=RIB_HOLE_RIM, web_mm=RIB_HOLE_WEB, aspect=RIB_HOLE_ASPECT, ribs=RIB_HOLES,
                       count=sum(len(r['holes']) for r in RIB_HOLES),
                       removed_cm3={pt: round(sum(r['removed_cm3'] for r in RIB_HOLES if r['part'] == pt), 1) for pt in ('head', 'body')}),
        guard=GUARD_REPORT, ring=RING_REPORT, cage_hooks=HOOK_REPORT, ornament=ORNAMENT_REPORT,
        booleans=dict(total=len(BOOL_LOG), fallbacks=[b for b in BOOL_LOG if b[3] != 'MANIFOLD' or b[4] != 'ok']),
        parts={})
    for ob in (head, body, cap, guard, ring):
        report['parts'][ob.name] = dict(nonmanifold=nonmanifold(ob), plastic_cm3=volume(ob) / 1000.0, bbox=bbox(ob),
                                        verts=len(ob.data.vertices), faces=len(ob.data.polygons))
        print(ob.name, json.dumps(report['parts'][ob.name]))
    # ---- mass and centre of gravity (longitudinal = Y)
    items = []
    vw, yw = back_fill_props()
    for ob in (head, body, cap, ring):
        v, cg = mass_props(ob)
        v, cy_, cz_ = abs(v), cg[1], cg[2]
        if ob is head:                            # the space behind the flare is infill, not solid plastic
            less = (1.0 - BACK_FILL) * vw
            cy_, cz_, v = (v * cy_ - less * yw) / (v - less), (v * cz_ - less * Z4) / (v - less), v - less
        items.append(dict(name=ob.name, kg=v * PETG, y=cy_, z=cz_))
    items.append(dict(name='driver', kg=DRIVER_KG, y=Y_SEAT + DRIVER_CG_BEHIND_SEAT, z=Z4))
    for nm, kg, yy in EXTRAS:
        items.append(dict(name=nm, kg=kg, y=yy, z=Z4 if yy < 190 else ZMID))
    for nm, kg, yy, zz in EXTRAS_Z:
        items.append(dict(name=nm, kg=kg, y=yy, z=zz))
    mt = sum(i['kg'] for i in items)
    cgy = sum(i['kg'] * i['y'] for i in items) / mt; cgz = sum(i['kg'] * i['z'] for i in items) / mt
    flat0, flat1 = POD_Y                          # where it stands: the front and rear rows of floor pods
    bb_ = bbox(body)
    report['mass'] = dict(items=items, total_kg=mt, cg_y=cgy, cg_z=cgz,
                          base_flat=[flat0, flat1], base_flat_mid=(flat0 + flat1) / 2, base_flat_len=flat1 - flat0,
                          offset_mm=cgy - (flat0 + flat1) / 2, offset_pct_of_base=100.0 * (cgy - (flat0 + flat1) / 2) / (flat1 - flat0),
                          body_extent_y=[bb_[2], bb_[3]],
                          # sideways tipping: about the outer edge of the floor pads, from the floor they stand on
                          tip_sideways_deg=math.degrees(math.atan2(POD_X + PAD_W / 2, cgz + POD_DROP + PAD_T - PAD_POCKET)),
                          assumptions='PETG 1.27 g/cm3 solid, except the space behind the flare, counted at %d %% (sparse infill); driver 1.7 kg' % round(100 * BACK_FILL) + ' with its centre of gravity 45 mm behind the seat face; wool, fill, fasteners and the board estimated')
    print('MASS', json.dumps([dict(n=i['name'], kg=round(i['kg'], 2), y=round(i['y'], 1)) for i in items]))
    print('CG total %.2f kg  y=%.1f z=%.1f | flat base y %.1f..%.1f mid %.1f len %.1f | offset %.1f mm = %.1f %% of base | body y extent %.1f..%.1f' % (
        mt, cgy, cgz, flat0, flat1, (flat0 + flat1) / 2, flat1 - flat0, report['mass']['offset_mm'], report['mass']['offset_pct_of_base'], bb_[2], bb_[3]))
    print('LAYOUT', json.dumps(dict(report['params'])))
    print('LENGTHS', json.dumps(LENGTHS), 'TOTAL', round(line_len, 1))
    print('BOOLEANS', len(BOOL_LOG), 'fallbacks', report['booleans']['fallbacks'])
    json.dump(report, open(os.path.join(HERE, 'tl_v2_report.json'), 'w'), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'tl_v2.blend'))
    print('SAVED', os.path.join(HERE, 'tl_v2.blend'))


if __name__ == '__main__':
    main()
