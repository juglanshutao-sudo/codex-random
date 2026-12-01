"""Emit outward-facing unit quads where foreground meets air."""


def surface_obj(cells):
    vertices, faces = {}, []
    for cell in sorted(cells):
        for axis in range(3):
            for sign in (-1, 1):
                neighbor = list(cell)
                neighbor[axis] += sign
                if tuple(neighbor) in cells:
                    continue
                face = []
                # Cyclic tangents give u × v = positive axis.
                for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    corner = list(cell)
                    corner[axis] += int(sign > 0)
                    corner[(axis + 1) % 3] += u
                    corner[(axis + 2) % 3] += v
                    index = vertices.setdefault(tuple(corner), len(vertices) + 1)
                    face.append(index)
                faces.append(face if sign > 0 else face[::-1])
    lines = ["# Shadow Foundry | right-handed | z up | unit grid", "o ShadowHull"]
    lines.extend(f"v {x} {y} {z}" for x, y, z in vertices)
    lines.extend("f " + " ".join(map(str, face)) for face in faces)
    return "\n".join(lines) + "\n"
