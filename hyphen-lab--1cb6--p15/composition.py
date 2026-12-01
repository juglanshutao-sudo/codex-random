"""Word-level compositor proof. Width and remaining space use monospace columns."""
from hyphen_model import normalized, guess, marked_word
from tex_patterns import PlainPatterns


def proof(model, word, columns, left_min, right_min, engine="agree"):
    if min(columns, left_min, right_min) < 1:
        raise ValueError("栏位与两端最少字母数须为正整数")
    key = normalized(word)
    learned = guess(model, key)
    reference = PlainPatterns().positions(key)
    if key in model["corrections"]:
        cuts, source = learned, "人工勘误"
    else:
        cuts = learned if engine == "model" else learned & reference
        source = "模型" if engine == "model" else "模型与 Plain TeX 一致"
    eligible = sorted(i for i in cuts if i >= left_min and len(word)-i >= right_min)
    if len(word) <= columns:
        line, next_line, state = word, "", "整词可容纳"
    else:
        allowed = [i for i in eligible if i+1 <= columns]
        if allowed:
            at = max(allowed)
            line, next_line, state = word[:at]+"-", word[at:], "按最靠右的可用断点折行"
        else:
            line, next_line, state = "", word, "本行无可用断点，整词移至下一行"
    return {"word": word, "columns": columns, "left_min": left_min, "right_min": right_min,
            "engine": source, "candidate": marked_word(word, learned),
            "plain_tex": marked_word(word, reference), "eligible": eligible,
            "state": state, "line": line, "next_line": next_line}
