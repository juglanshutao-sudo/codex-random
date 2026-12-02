"""Deterministic score evaluation and export-independent pose records."""
from __future__ import annotations
import math
import numpy as np
from .score import validate, interpolate, active_contacts, ScoreError
from .ik import rotate, forward, solve_chain, reconcile_contacts, CONTACT_TOLERANCE, TOLERANCE


def evaluate(score, time, previous=None):
    chains = score["rig"]["chains"]
    requested_root = np.asarray(interpolate(score["tracks"]["root"], time))
    rotation_deg = interpolate(score["tracks"]["rotation"], time)
    rotation = math.radians(rotation_deg)
    locks = active_contacts(score,time)
    old = {name: np.radians(c["angles"]) for name,c in previous["chains"].items()} if previous else {}
    policy = score.get("contact_priority", "pins-first")
    if policy == "pins-first":
        root, locked_angles, contact_report = reconcile_contacts(requested_root,rotation,chains,locks,old)
    else:
        root, locked_angles = requested_root, {}
        contact_report = {"status":"root_priority" if locks else "free", "root_correction":0.0, "max_residual":0.0}
    result = {"time":float(time), "root_requested":requested_root.tolist(), "root":root.tolist(),
              "rotation":float(rotation_deg), "contact_priority":policy, "contact":contact_report, "chains":{}}
    pin_errors = []
    for name,c in chains.items():
        authored = np.asarray(interpolate(score["tracks"]["targets"][name],time))
        target = np.array(locks[name]["point"]) if name in locks else authored
        origin = root + rotate(c["anchor"],rotation)
        if name in locked_angles:
            q = locked_angles[name]
            points = forward(origin,c["lengths"],q,rotation)
            residual = float(np.linalg.norm(points[-1]-target))
            total = float(sum(c["lengths"]))
            minimum = max(0,2*max(c["lengths"])-total)
            distance = float(np.linalg.norm(target-origin))
            status = "reached" if residual <= TOLERANCE else "constrained_or_unresolved"
            if residual > TOLERANCE and not minimum-TOLERANCE <= distance <= total+TOLERANCE:
                status = "outside_length_reach"
            solved = {"angles":q,"points":points,"residual":residual,"status":status,"iterations":0,
                      "distance":distance,"length_reach":[minimum,total]}
        else:
            solved = solve_chain(origin,target,c,rotation,old.get(name))
        residual = solved["residual"]
        if name in locks:
            pin_errors.append(residual)
        result["chains"][name] = {
            "points":solved["points"].tolist(), "angles":np.degrees(solved["angles"]).tolist(),
            "authored_target":authored.tolist(), "target":target.tolist(),
            "residual":residual, "authored_residual":float(np.linalg.norm(solved["points"][-1]-authored)),
            "status":solved["status"], "locked":name in locks, "iterations":solved["iterations"],
            "distance":solved["distance"], "length_reach":solved["length_reach"]}
    if pin_errors:
        contact_report["max_residual"] = max(pin_errors)
        if max(pin_errors) > CONTACT_TOLERANCE:
            contact_report["status"] = "contact_conflict" if policy == "pins-first" else "pin_slip_root_priority"
    return result


def sample(score, start=0.0, end=None, fps=None):
    validate(score)
    end = float(score["duration"] if end is None else end)
    fps = int(score["fps"] if fps is None else fps)
    if not math.isfinite(start) or not math.isfinite(end) or not 0 <= start < end <= score["duration"]:
        raise ScoreError("range: require 0 <= start < end <= score duration")
    if not 1 <= fps <= 120:
        raise ScoreError("fps: require 1–120")
    first = int(math.ceil(start*fps-1e-10))
    stop = int(math.ceil(end*fps-1e-10))
    if stop <= first:
        raise ScoreError("range contains no frame at the selected frame rate")
    frames, previous = [], None
    # Warm-start from score zero, including prefix frames omitted by range exports.
    for index in range(stop):
        pose = evaluate(score,index/fps,previous)
        pose["frame"] = index
        if index >= first:
            frames.append(pose)
        previous = pose
    return frames
