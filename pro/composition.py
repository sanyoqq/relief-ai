"""Compare binary silhouettes on the same pixel grid; no image alignment."""
from math import hypot


def compare_masks(original, prepared):
    """Return IoU and centroid distance / image diagonal; empty masks are invalid.

    Inputs are rectangular sequences of rows containing 0/1 or bool.
    """
    def shape(mask):
        if not mask or not mask[0]:
            raise ValueError('Mask grid must be nonempty')
        w = len(mask[0])
        if any(len(row) != w or any(v not in (0, 1) for v in row) for row in mask):
            raise ValueError('Expected rectangular binary mask')
        return len(mask), w
    h, w = shape(original)
    if shape(prepared) != (h, w):
        raise ValueError('Masks must share the same grid')
    a = b = overlap = ax = ay = bx = by = 0
    for y, (r, s) in enumerate(zip(original, prepared)):
        for x, (p, q) in enumerate(zip(r, s)):
            if p:
                a += 1; ax += x; ay += y
            if q:
                b += 1; bx += x; by += y
            overlap += bool(p and q)
    if not a or not b:
        return {'valid': False, 'iou': None if not (a or b) else 0.0,
                'centroid_shift': None, 'reason': 'empty_silhouette'}
    return {'valid': True, 'iou': overlap / (a + b - overlap),
            'centroid_shift': hypot(ax/a-bx/b, ay/a-by/b)/hypot(w,h),
            'reason': None}
