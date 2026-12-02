"""Walk through a saved synthetic exercise and a separate human press-only example."""
from pathlib import Path

import keyhand as kh
from reader import correct, load, vocabulary


def main():
    base = Path(__file__).resolve().parent
    print("KEYHAND READER  /  个人手键练习回放")
    samples = load(base/"examples/train.json")
    words = vocabulary(base/"examples/words.txt")
    model = kh.fit(samples)
    row = next(r for r in load(base/"examples/holdout.json") if r["id"] == "eval-22")
    result = kh.decode(model, row["ms"], words, top=3)
    print(f"\n合成练习 {row['id']}  ·  {len(result['segments'])} 个按下/松开时段  ·  "
          f"{result['compatible_phrases']} 个词典内可行短语")
    for c in result["choices"]:
        print(f"  {c['text']:<10} {c['share']:>8.3%}   log L = {c['log_likelihood']:.3f}")
    print("\n最佳候选的时段归因")
    for s in result["segments"]:
        print(f"  {s['index']:2d}  {s['state']:<4} {s['ms']:>7.2f} ms   {s['class']:<6} z={s['z']:+5.2f}")
    expected = row["text"]
    # Demonstrate one correction in memory after ranking; keep the benchmark corpus untouched.
    revised = kh.fit(correct(samples, row, expected))
    print(f"\n练习标签为 {expected}。确认后重训，校准记录从 {len(samples)} 增至 {len(revised['sources'])} 条。")
    study = load(base/"evidence/human-presses.json")
    print("\n实测按钮记录  ·  上游 CSV 第 81 行")
    sample = study["observed_example"]
    for s in sample["presses"]:
        print(f"  {s['ms']:>8.3f} ms  →  {s['class']}")
    print(f"  上游标签 {sample['label']}，模型首选 {sample['choices'][0]['text']}。仅测得按下时长。")


if __name__ == "__main__":
    main()
