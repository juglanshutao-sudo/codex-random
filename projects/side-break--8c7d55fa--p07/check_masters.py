"""Check durations of two rendered PCM programs against a cassette recording sheet."""
import argparse
import struct
import sys
import wave

from sidebreak import load_album, plan, stamp


def pcm_timing(path):
    with wave.open(path, "rb") as audio:
        rate = audio.getframerate()
        stride = audio.getsampwidth() * audio.getnchannels()
        expected = audio.getnframes()
        if rate < 1 or stride < 1:
            raise ValueError(f"{path} 的采样参数无效")
        byte_count = 0
        # Verify PCM payload as well as the duration advertised by its header.
        chunk = max(1, 1048576 // stride)
        while data := audio.readframes(chunk):
            byte_count += len(data)
        if byte_count != expected * stride:
            raise ValueError(f"{path} 的 PCM 数据长度与文件头不符")
    return expected, rate


def main():
    parser = argparse.ArgumentParser(description="检查两份已渲染 PCM WAV 的长度是否符合录制单和磁带容量。")
    parser.add_argument("album", help="曲单 JSON")
    parser.add_argument("side_a", help="A 面 WAV")
    parser.add_argument("side_b", help="B 面 WAV")
    parser.add_argument("--stock", help="与编排时相同的标称总分钟数，例如 C45")
    parser.add_argument("--tolerance-ms", type=int, default=0, help="允许实际长度偏差的毫秒数，默认 0")
    args = parser.parse_args()
    try:
        if args.tolerance_ms < 0:
            raise ValueError("允许偏差应大于等于零")
        result = plan(load_album(args.album), args.stock)
        if result["status"] != "fits":
            print("曲单无可录方案，先用 sidebreak.py 查看分界。", file=sys.stderr)
            return 1
        clean = True
        for name, path in (("A", args.side_a), ("B", args.side_b)):
            frames, rate = pcm_timing(path)
            side = result["sides"][name]
            # Decisions use exact integral cross-products, even below one millisecond.
            difference = frames * 1000 - side["used_ms"] * rate
            if frames * 1000 > side["capacity_ms"] * rate:
                verdict = "超出面长"
            elif abs(difference) > args.tolerance_ms * rate:
                verdict = "偏差超限"
            else:
                verdict = "通过"
            clean &= verdict == "通过"
            print(f"{name} 面  {verdict}  |  {frames} 帧 / {rate} Hz  |  "
                  f"计划 {stamp(side['used_ms'])}  |  偏差 {difference/rate:+.6f} ms")
        return 0 if clean else 1
    except (ValueError, OSError, wave.Error, EOFError, struct.error, RecursionError) as exc:
        print(f"无法校验：{exc or '文件不完整'}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
