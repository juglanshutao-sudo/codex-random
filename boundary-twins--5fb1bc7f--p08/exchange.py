"""Find repeatedly counted parts of two-sided heat exchange surfaces."""
from collections import defaultdict
from dataclasses import dataclass
import math

from geometry import Face


@dataclass
class ExchangeFace:
    face: Face
    result: dict
    # For each room, keep only the chosen fragments that passed the surface's
    # own plane/angle/area checks; their union is the room's supported region.
    room_fragments: list

    def footprint(self, frame, overlay):
        outline = overlay.polygon(frame.project(self.face.points))
        for fragments in self.room_fragments:
            room_area = None
            for face in fragments:
                patch = overlay.polygon(frame.project(face.points))
                room_area = overlay.union(room_area, patch)
            outline = overlay.intersect(outline, room_area)
        return outline


def find_reuse(candidates, opts, overlay):
    groups = defaultdict(list)
    for item in candidates:
        groups[tuple(item.result["geometry_rooms"])].append(item)
    pairs = []
    counted = []
    repeated = []
    for room_ids, items in sorted(groups.items()):
        previous = []
        for item in sorted(items, key=lambda elem: elem.result["surface"]):
            with overlay.scope():
                footprint = item.footprint(item.face, overlay)
                overlap_union = None
                for other in previous:
                    if not item.face.coplanar(other.face, opts.plane_m, opts.angle_deg):
                        continue
                    other_footprint = other.footprint(item.face, overlay)
                    clip = overlay.intersect(footprint, other_footprint)
                    area = overlay.area(clip)
                    if area <= opts.area_m2:
                        continue
                    full = all(face.result["area_m2"] - area <= opts.area_m2 for face in (other, item))
                    pair = dict(surfaces=[other.result["surface"], item.result["surface"]],
                                rooms=list(room_ids), kind="full" if full else "partial",
                                repeated_m2=area)
                    pairs.append(pair)
                    for face in (other,item):
                        if "exchange_overlap" not in face.result["flags"]:
                            face.result["flags"].append("exchange_overlap")
                        if face.result["status"] == "matched_interior":
                            face.result["status"] = "reused_exchange"
                    overlap_union = overlay.union(overlap_union, clip)
                gross = item.result["common_m2"]
                reused = min(gross, overlay.area(overlap_union)) if overlap_union is not None else 0
                counted.append(gross)
                repeated.append(reused)
            previous.append(item)
    gross = math.fsum(counted)
    excess = math.fsum(repeated)
    return pairs, dict(verified_surface_count=len(candidates), pair_count=len(pairs),
                       raw_m2=gross, repeated_m2=excess, unique_m2=max(0, gross-excess))
