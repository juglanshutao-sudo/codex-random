"""Original fictional case material. Owners and items use zero-based indices."""


def give(i, p, condition=None):
    return {"op": ["give", i, p], **({"if": list(condition)} if condition else {})}


def swap(i, j, condition=None):
    return {"op": ["swap", i, j], **({"if": list(condition)} if condition else {})}


def clue(name, medium, question, cost, *query):
    return dict(name=name, medium=medium, question=question, cost=cost, query=list(query))


CASES = [
    {
        "id": "watch", "no": "01", "year": "1932", "place": "南浦 · 枕潮钟铺",
        "title": "停在九点十七分", "object": "银壳怀表", "level": "入门", "budget": 2,
        "intro": "钟匠去世后，徒弟从停摆的怀表里取出两张底稿。铜钥曾在谁手里，决定了最后入柜的是哪一份。",
        "issue": "两轮补遗共留下四种可能。查出每轮采用的底稿，并登记三件遗物的最终持有人。",
        "people": ["沈黎", "许岚", "周翎"], "roles": ["修表师", "管账人", "送件员"],
        "items": ["银壳怀表", "柜门铜钥", "校时簿"], "initial": [0, 1, 2],
        "rounds": [[swap(0, 1), give(0, 1)], [give(1, 2), swap(1, 2)]],
        "truth": "BA",
        "clues": [
            clue("铜钥暂存签", "纸签", "第一轮结束时，标签上登记的铜钥持有人是谁？", 1, 0, "after", 1),
            clue("听写蜡筒", "蜡筒", "第二轮宣读的是单件赠予，还是双件互换？", 1, 1, "op"),
            clue("怀表包布", "织物", "第一轮结束时，怀表包布上绣的是谁的姓名？", 1, 0, "after", 0),
            clue("簿册封条", "封条", "第二轮校时簿有没有换过持有人？", 1, 1, "changed", 2),
        ],
        "afterword": "管账人把怀表放回绒布匣。送件员登记了铜钥和校时簿，钟铺的门终于有机会再次打开。"
    },
    {
        "id": "tide", "no": "02", "year": "1948", "place": "北岬 · 白塔信号站",
        "title": "雾线以北", "object": "黄铜罗盘", "level": "进阶", "budget": 3,
        "intro": "末班渡船离港后，守塔人留下三件航具。潮表在中途的归属，将决定那条写着「若」字的补遗是否生效。",
        "issue": "三轮补遗共有八种历史。失效的条款也属于实际采用的底稿，必须写进案卷。",
        "people": ["路瑛", "梁海", "阿荻"], "roles": ["守塔人", "引水员", "测绘员"],
        "items": ["黄铜罗盘", "潮汐刻表", "信号镜片"], "initial": [0, 1, 2],
        "rounds": [[swap(0, 1), give(0, 1)], [give(2, 0, (1, 0)), swap(2, 0)], [swap(1, 2), give(1, 2)]],
        "truth": "BAA",
        "clues": [
            clue("潮箱点收单", "清单", "第二轮结束后，阿荻名下共有几件遗物？", 1, 1, "count", 2),
            clue("雾号交接章", "钤印", "第一轮结束后，潮汐刻表盖了谁的章？", 1, 0, "after", 1),
            clue("末班签注", "边注", "第三轮结束后，潮汐刻表登记在谁的名下？", 1, 2, "after", 1),
            clue("镜套交班簿", "簿册", "第三轮结束后，是谁收起信号镜片？", 1, 2, "after", 2),
            clue("塔顶过手签", "纸签", "第二轮信号镜片是否转移过？", 1, 1, "changed", 2),
            clue("码头清点单", "清单", "第三轮结束时，阿荻名下共有几件遗物？", 1, 2, "count", 2),
        ],
        "afterword": "引水员带走罗盘与镜片。测绘员留下刻表，把那次没有执行的交接也写进白塔最后的值夜簿。"
    },
    {
        "id": "seed", "no": "03", "year": "1961", "place": "西山 · 雨庭苗圃",
        "title": "雨庭的休眠种", "object": "野豌豆种荚", "level": "疑难", "budget": 4,
        "intro": "雨季封圃前，三位园丁都签了最后的园艺清单。一道有条件的交换令，让一封盖好章的种袋可能原封未动。",
        "issue": "三轮、八种历史。调回玻璃底片需要两枚印章，最后一轮的「持有人未变」可能有两种原因。",
        "people": ["白榆", "林苓", "唐满"], "roles": ["育种员", "守圃人", "采集员"],
        "items": ["野豌豆种荚", "暖房钥匙", "采种地图"], "initial": [2, 0, 1],
        "rounds": [[give(0, 0), swap(0, 1)], [swap(1, 2), give(2, 2)], [swap(0, 2, (1, 1)), give(0, 1, (2, 2))]],
        "truth": "ABA",
        "clues": [
            clue("磨砂玻璃底片", "底片", "第一轮结束时，暖房钥匙拍在谁的手中？", 2, 0, "after", 1),
            clue("种荚封套", "封套", "第三轮结束时，种荚的封套由谁认领？", 1, 2, "after", 0),
            clue("地图衬纸", "纸带", "第三轮结束时，采种地图在谁手里？", 1, 2, "after", 2),
            clue("地图墨迹", "拓片", "第二轮结束后，采种地图登记在谁名下？", 1, 1, "after", 2),
            clue("封圃存根", "存根", "第三轮的条件是否满足、条款是否已执行？", 1, 2, "active"),
            clue("黄铜碰痕", "拓片", "第二轮暖房钥匙有没有换过持有人？", 1, 1, "changed", 1),
        ],
        "afterword": "育种员把种荚与钥匙一同收好，采集员接过地图。守圃人将落空的互换照实记在最后一页。"
    },
]


# Published identifiers remain bound to the same rules and manuscript across saves.
RULESET = "nanpu-1"
VOLUMES = {
    "watch": {"W17": "BA", "W28": "AA", "W34": "BB", "W49": "AB"},
    "tide": {"T41": "BAA", "T58": "BBA", "T63": "AAB", "T29": "BBB",
             "T75": "ABB", "T82": "ABA", "T94": "BAB", "T36": "AAA"},
    "seed": {"S19": "ABA", "S27": "BAA", "S38": "AAA", "S45": "BBB",
             "S54": "AAB", "S62": "BAB", "S78": "ABB", "S83": "BBA"},
}


def epilogue(case, verdict):
    if verdict["correctRoute"] == case["truth"]:
        return case["afterword"]
    scene = {
        "watch": "钟铺在傍晚重新点起了灯。", "tide": "雾散以后，白塔终于收齐三张回执。",
        "seed": "雨季过后，园丁从柜中找到了这份点收记录。"
    }[case["id"]]
    entries = [f"{name}收下" + "与".join(case["items"][i] for i, holder in enumerate(verdict["correctOwners"]) if holder == p)
               for p, name in enumerate(case["people"]) if p in verdict["correctOwners"]]
    return scene + "，".join(entries) + "。"


def public_case(c):
    data = {k: v for k, v in c.items() if k not in ("truth", "afterword", "clues")}
    data["clues"] = [{k: v for k, v in clue.items() if k != "query"} for clue in c["clues"]]
    data["volumes"] = list(VOLUMES[c["id"]])
    data["ruleset"] = RULESET
    return data
