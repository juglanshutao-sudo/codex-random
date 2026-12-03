"""Synthetic dropped-onset / tone-loss probe. Pinyin transcribed by the author."""
from itertools import combinations
sets = {
 "early": {"门牌":"men pai","门铃":"men ling","电铃":"dian ling","东门":"dong men","西门":"xi men","晚安":"wan an"},
 "revised": {"搪瓷碗":"tang ci wan","桃核":"tao he","扳手":"ban shou","煤渣":"mei zha","长竹竿":"chang zhu gan","热豆浆":"re dou jiang","橡皮":"xiang pi","礼拜天":"li bai tian","蒲扇":"pu shan","铁皮蛙":"tie pi wa","绿邮筒":"lv you tong","灯芯":"deng xin","铜扣":"tong kou","纸鸢":"zhi yuan","山楂":"shan zha","渡船":"du chuan","旧围巾":"jiu wei jin","葵花籽":"kui hua zi"}
}
sets["first_revision"] = sets.pop("revised")
sets["revised"] = dict(sets["first_revision"])
del sets["revised"]["山楂"]
sets["revised"]["风筝"] = "feng zheng"
for version, cues in sets.items():
    collisions = [(a,b) for a,b in combinations(cues,2) if cues[a].split()[-1] == cues[b].split()[-1]]
    print(version, "cues", len(cues), "pairs", len(list(combinations(cues,2))), "shared final syllables", collisions)
assert any(a.split()[-1]==b.split()[-1] for a,b in combinations(sets["early"].values(),2))
assert len({v.split()[-1] for v in sets["revised"].values()}) == len(sets["revised"])
