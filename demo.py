from itertools import permutations, product
from math import prod

BIN = (10, 6, 5)
BOXES = [(6, 4, 3)]*2 + [(5, 3, 2)]*4 + [(3, 2, 2)]*5


def placements(box, rotate):
    shapes = sorted(set(permutations(box))) if rotate else [box]
    for z, y, x in product(*(range(n) for n in reversed(BIN))):
        origin = (x, y, z)
        for shape in shapes:
            if all(a+b <= n for a, b, n in zip(origin, shape, BIN)):
                cells = set(product(*(range(a, a+b) for a, b in zip(origin, shape))))
                yield origin, shape, cells


def pack(boxes, rotate):
    used = set()
    plan = []
    for index, box in sorted(enumerate(boxes), key=lambda pair: -prod(pair[1])):
        for origin, shape, cells in placements(box, rotate):
            if used.isdisjoint(cells):
                used.update(cells)
                plan.append((index, origin, shape))
                break
    assert len(used) == sum(prod(shape) for _, _, shape in plan)
    return plan, len(used)/prod(BIN)


if __name__ == "__main__":
    assert not pack([(11, 1, 1)], True)[0]
    for rotate in (False, True):
        plan, fill = pack(BOXES, rotate)
        print(f"Rotation {rotate} | {len(plan)}/{len(BOXES)} cartons | fill {fill:.1%}")
        for index, origin, shape in plan:
            print(f"  Carton {index} at {origin} with dimensions {shape}")
