"""The board bay keeps the shape that passed two slicer rounds (2026-12-10): moving to the TSA7802B (2026-12-18) changes
only the board's place and its pins and bosses. tl_v2_report.json's guard_bars must stay as built for the TSA7804B."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

AS_SLICED = {  # tl_v2_report.json, board.guard_bars, at 312b574
    'solid_at_points': {'arrows across, front row': 40, 'arrows across, rear row': 40, 'side rail': 5, 'middle arrow': 5,
                        'rear arrows': 20, 'rear arrows over the pads': 10, 'ribs to the pads': 20},
    'open_side': '+x', 'side_rail_above_raised_rca_mm': 2.3, 'arrows_across_above_raised_heatsink_mm': 3.9,
    'spans_across_mm': [50.0, 25.0, 50.0], 'rear_arrow_peak_yz': [307.03, 32.8], 'pad_arrow_peak_yz': [302.03, 37.8],
    'pad_rib_mm': [8.0, 18.5], 'rear_arrow_tip_y': 307.03, 'middle_arrow_peak_yz': [249.14, 35.0],
    'middle_arrow_room_y': [243.07, 255.2], 'side_rail_z': [47.0, 52.0], 'side_rail_y': [186.7, 290.33],
    'arrows_across_z': [63.5, 70.5], 'arrows_across_leave_beams_at_y': [230.0, 271.63], 'arrows_across_tips_y': [259.97, 301.61],
    'legs_deg_in_print': 45.0}


def test_guard_bars_as_sliced():
    report = json.load(open(os.path.join(ROOT, 'tl_v2_report.json'), encoding='utf-8'))
    assert report['board']['guard_bars'] == AS_SLICED
