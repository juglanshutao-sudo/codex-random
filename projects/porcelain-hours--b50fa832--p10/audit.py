"""Measure actual 24-bit masters, compare editions, and check recorded playback."""
import argparse
import hashlib
import json
from pathlib import Path
import wave
import numpy as np
from porcelain import true_peak
from score import SECTIONS, compose


def db(value):
    return round(float(20*np.log10(max(value, 1e-12))), 3)


def audit(path, seed):
    with wave.open(str(path)) as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (2,3,48000)
        n = wav.getnframes()
        raw = wav.readframes(n)
    # Sign-extend little-endian packed 24-bit values.
    b = np.frombuffer(raw, dtype='u1').reshape(-1,3).astype(np.int32)
    values = (b[:,0] | b[:,1]<<8 | b[:,2]<<16)
    values = ((values ^ 0x800000) - 0x800000).reshape(-1,2)
    active = np.flatnonzero(np.any(values != 0, axis=1))
    del b
    data = values.astype(np.float32)/(2**23)
    rms = np.sqrt(np.mean(data.reshape(-1,48000,2)**2, axis=(1,2)))
    score = compose(seed)
    sections = []
    for start, end, name in SECTIONS:
        part = [e for e in score if start <= e.sec < end]
        sections.append({"section": name, "strikes": len(part),
                         "seats": sorted({e.bowl for e in part}),
                         "rms_dbfs": db(np.sqrt(np.mean(rms[start:end]**2)))})
    result = {"seed":seed, "frames":n, "pcm_sha256":hashlib.sha256(raw).hexdigest(),
              "true_peak_dbtp_4x":db(true_peak(data)), "sections":sections,
              "leading_zero_frames":int(active[0]), "trailing_zero_frames":int(n-1-active[-1]),
              "last_second_rms_dbfs":db(rms[-1]), "left_right_correlation":
              round(float(np.corrcoef(data[::10].T)[0,1]), 5)}
    assert result["true_peak_dbtp_4x"] <= -1
    assert result["trailing_zero_frames"] >= 2400
    assert sections[1]["strikes"]/96 > 2*sections[0]["strikes"]/72
    assert sections[1]["rms_dbfs"] > max(sections[0]["rms_dbfs"], sections[2]["rms_dbfs"])
    return result, rms


def inspect(folder):
    results = []
    envs = []
    for name, seed in (("edition",811), ("811-repeat",811), ("73",73), ("2601",2601)):
        row, env = audit(folder/(name+".wav"), seed)
        results.append(row)
        envs.append(env)
    assert results[0]["pcm_sha256"] == results[1]["pcm_sha256"]
    assert len({r["pcm_sha256"] for r in results}) == 3
    section_diffs = {str(results[k]["seed"]):round(float(np.mean(np.abs(
        20*np.log10(envs[0][120:165]/envs[k][120:165])))),4) for k in (2,3)}
    assert min(section_diffs.values()) > .1
    decoded = (folder/"decoded.pcm").read_bytes()
    captured = (folder/"played.pcm").read_bytes()
    # Align with the same two-channel strike transient, then compare every byte.
    begin = 48000*4
    pos = captured.find(decoded[begin:begin+16384])
    assert pos >= begin
    lead = pos-begin
    assert captured[lead:lead+len(decoded)] == decoded
    assert not any(captured[:lead]) and not any(captured[lead+len(decoded):])
    assert len(decoded) == 48000 * 244 * 4
    print(json.dumps({"masters":results,"mean_absolute_1s_envelope_difference_db_120_165":
        section_diffs, "playback":{"verified_stereo_frames":len(decoded)//4,
        "pcm16_sha256":hashlib.sha256(decoded).hexdigest(),
        "leading_buffer_frames":lead//4, "trailing_buffer_frames":
        (len(captured)-len(decoded)-lead)//4}},indent=2))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    inspect(parser.parse_args().folder)
