"""Independent audit of serialized positions, with no solver imports.

Recomputes lengths and angles from positions and contacts from source intervals.
It never trusts the solver's angles, locked flags, targets or residual claims.
Continuity is an authored-score check, not a guarantee for discontinuous input.
"""
from __future__ import annotations
import math
from .score import interpolate, active_contacts


def audit(score,frames,*,step_limit=.18,contact_tolerance=2e-4):
    largest_length=largest_angle=largest_contact=largest_report=largest_step=0.0
    largest_target=largest_anchor=0.0
    max_root_correction=0.0
    worst_step=None
    unresolved=0; total=0; structure=[]
    previous=None
    if not frames:
        structure.append("No exported frames")
    for index,frame in enumerate(frames):
        try:
            if set(frame["chains"])!=set(score["rig"]["chains"]):
                raise ValueError("chain set differs from source recipe")
            if not math.isfinite(frame["time"]) or not 0<=frame["time"]<=score["duration"]:
                raise ValueError("time outside score")
            if previous and frame["time"]<=previous["time"]:
                raise ValueError("non-increasing time")
            for name,c in frame["chains"].items():
                if len(c["points"])!=len(score["rig"]["chains"][name]["lengths"])+1:
                    raise ValueError(f"{name}: wrong number of joints")
                if any(len(p)!=2 or any(not math.isfinite(v) for v in p) for p in c["points"]):
                    raise ValueError(f"{name}: non-finite / invalid coordinates")
            locks=active_contacts(score,frame["time"])
            for name,c in frame["chains"].items():
                rig=score["rig"]["chains"][name]
                points=c["points"]
                prev_angle=frame["rotation"]
                for j,(a,b) in enumerate(zip(points,points[1:])):
                    largest_length=max(largest_length,abs(math.dist(a,b)-rig["lengths"][j]))
                    absolute=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
                    relative=absolute-prev_angle
                    lo,hi=rig["limits"][j]
                    equivalents=[relative+360*k for k in range(-4,5)]
                    outside=min(max(lo-v,0,v-hi) for v in equivalents)
                    largest_angle=max(largest_angle,outside)
                    prev_angle=absolute
                authored=interpolate(score["tracks"]["targets"][name],frame["time"])
                target=locks[name]["point"] if name in locks else authored
                largest_target=max(largest_target,math.dist(c["target"],target),math.dist(c["authored_target"],authored))
                if bool(c["locked"]) != (name in locks):
                    structure.append(f"frame {index} {name}: locked flag disagrees with source interval")
                measured=math.dist(points[-1],target)
                largest_report=max(largest_report,abs(measured-c["residual"]),abs(math.dist(points[-1],authored)-c["authored_residual"]))
                if name in locks: largest_contact=max(largest_contact,measured)
                if measured>2e-4: unresolved+=1
                total+=1
                a=math.radians(frame["rotation"]);x,y=rig["anchor"]
                expected_anchor=[frame["root"][0]+math.cos(a)*x-math.sin(a)*y,frame["root"][1]+math.sin(a)*x+math.cos(a)*y]
                largest_anchor=max(largest_anchor,math.dist(points[0],expected_anchor))
                if previous:
                    for joint,(a,b) in enumerate(zip(previous["chains"][name]["points"],points)):
                        step=math.dist(a,b)
                        if step>largest_step:
                            largest_step=step
                            worst_step={"time":frame["time"],"chain":name,"joint":joint}
            root_requested=interpolate(score["tracks"]["root"],frame["time"])
            largest_target=max(largest_target,math.dist(root_requested,frame["root_requested"]))
            max_root_correction=max(max_root_correction,math.dist(frame["root"],root_requested))
            previous=frame
        except (KeyError,TypeError,ValueError,IndexError) as e:
            structure.append(f"frame {index}: {e}")
            break
    checks={"complete_pose_structure":not structure,"fixed_bone_lengths":largest_length<=1e-8,
            "joint_angle_limits":largest_angle<=1e-6,"rig_attachment":largest_anchor<=1e-8,
            "source_targets_consistent":largest_target<=1e-9,"honest_residuals":largest_report<=1e-9,
            "contact_lock":largest_contact<=contact_tolerance,"frame_continuity":largest_step<=step_limit}
    return {"frame_count":len(frames),"chain_samples":total,"checks":checks,"passed":all(checks.values()),
        "max_bone_length_error":largest_length,"max_angle_violation_degrees":largest_angle,
        "max_anchor_error":largest_anchor,"max_source_target_error":largest_target,
        "max_contact_error":largest_contact,"max_residual_report_error":largest_report,
        "max_joint_step":largest_step,"step_threshold":step_limit,"worst_joint_step":worst_step,
        "max_root_correction":max_root_correction,"unresolved_chain_samples":unresolved,"structure_errors":structure,
        "interpretation":"Checks apply to these sampled poses only. Unresolved targets are reported, not hidden. Contact-first and authored continuity are evaluated separately from bone rigidity."}
