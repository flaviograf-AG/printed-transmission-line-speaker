"""The picture scripts must show every part the speaker is assembled from (analysis/export_assembly.py, PARTS).

They are Blender scripts, so they are read here, not imported. The ring (2026-12-17) was missing from all of them, and the
README showed the head without it."""
import ast
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def constant(path, name):
    """the literal value (dict keys, or tuple items) assigned to name at the top of a script"""
    tree = ast.parse(open(os.path.join(ROOT, path), encoding='utf-8').read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == name for t in node.targets):
            v = node.value
            if isinstance(v, ast.Dict):
                return {ast.literal_eval(k) for k in v.keys}
            if isinstance(v, ast.BinOp):              # NAME + ('...',)
                return constant(path, v.left.id) | set(ast.literal_eval(v.right))
            return set(ast.literal_eval(v))
    raise AssertionError('%s: no %s' % (path, name))


ASSEMBLED = constant('analysis/export_assembly.py', 'PARTS')


def test_assembled_parts():
    assert ASSEMBLED == {'TL2_Head', 'TL2_Body', 'TL2_RearCap', 'TL2_Guard', 'TL2_Ring'}


@pytest.mark.parametrize('name, expected', [
    ('COL', ASSEMBLED),                              # coloured and shown
    ('LAYOUT', ASSEMBLED),                           # laid out on the bed, as they print
    ('TURN', ASSEMBLED),                             # turned the way each prints
    ('MOVES', ASSEMBLED - {'TL2_Body'}),             # pulled apart in the exploded view
    ('ABOVE_BASE', ASSEMBLED - {'TL2_Body'}),        # hidden to show the base
])
def test_readme_pictures(name, expected):
    assert constant('analysis/render_readme.py', name) == expected


def test_audit_pictures():
    parts = {v for v in constant_values('analysis/audit_tl_v2.py', 'PARTS')}
    assert parts | constant('analysis/audit_tl_v2.py', 'ON_HEAD') | {'TL2_Guard'} == ASSEMBLED


def test_shape_audit_pictures():
    assert constant('analysis/audit_shape.py', 'PICTURE_PARTS') == ASSEMBLED - {'TL2_Guard'}


def constant_values(path, name):
    tree = ast.parse(open(os.path.join(ROOT, path), encoding='utf-8').read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == name for t in node.targets):
            return set(ast.literal_eval(node.value).values())
    raise AssertionError('%s: no %s' % (path, name))


def test_section_outline_cuts_the_ring():
    """the cut through the speaker (padding and placement drawings) shows the ring over the driver's frame; the protector is
    left out: it comes off, and the drawings are about the inside"""
    tree = ast.parse(open(os.path.join(ROOT, 'analysis/section_outline.py'), encoding='utf-8').read())
    loops = [n for n in ast.walk(tree) if isinstance(n, ast.For) and isinstance(n.iter, ast.Tuple)
             and all(isinstance(e, ast.Constant) and str(e.value).startswith('TL2_') for e in n.iter.elts)]
    assert loops, 'no loop over the parts'
    assert {e.value for e in loops[0].iter.elts} == ASSEMBLED - {'TL2_Guard'}


def test_close_up_cuts_through_a_screw():
    """the close-up of the ring on the driver's frame must pass through a screw, or it shows no pocket"""
    def scalar(path, name):
        for node in ast.parse(open(os.path.join(ROOT, path), encoding='utf-8').read()).body:
            if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == name for t in node.targets):
                return ast.literal_eval(node.value)
    assert scalar('analysis/section_outline.py', 'SCREW_AZ') in constant('build_tl_v2.py', 'HOLE_AZ')
