#!/usr/bin/env python3
"""Build the native Beyond v4 authoring save and its single Lua source."""
from pathlib import Path
import hashlib
import json
import math
import random
from paimon_art import paint_paimon

ROOT = Path(__file__).resolve().parents[1]
PLATFORMS = ("KEYBOARD", "TOUCHSCREEN", "CONTROLLER_CONSOLE", "CONTROLLER_MOBILE")
ELEMENTS = {"pyro": ("火", 103009), "cryo": ("冰", 103010), "hydro": ("水", 103013),
            "electro": ("雷", 103008), "anemo": ("风", 103014), "geo": ("岩", 103012),
            "dendro": ("草", 103011)}
PAPER, GOLD, QUIET = "f3eadb", "e2c18d", "a0acbc"
serial = 0


def argb(color):
    return int(("ff" if len(color) == 6 else "") + color, 16)


def node(kind, name, x=0, y=0, width=0, height=0, angle=0, visible=True):
    global serial
    serial += 1
    stretch = kind == "server-container"
    transform = {
        "scale": {"x": 1, "y": 1, "z": 1}, "rotation": {"x": 0, "y": 0, "z": angle},
        "anchorMin": {"x": 0 if stretch else .5, "y": 0 if stretch else .5},
        "anchorMax": {"x": 1 if stretch else .5, "y": 1 if stretch else .5},
        "offset": {"x": x, "y": y}, "size": {"x": width, "y": height}, "pivot": {"x": .5, "y": .5}
    }
    result = {"id": "ev" + str(serial), "guid": 1073750000 + serial, "kind": kind, "name": name,
              "active": True, "visible": visible, "canControllerFocus": False, "syncAllDevices": True,
              "giaRelatedGuids": [], "giaRaw": {"genericField501": 0, "footerField505": 0},
              "transformByPlatform": {p: transform for p in PLATFORMS}, "children": [], "scriptMappingIds": []}
    if kind == "container":
        result.update(isolateNavigation=False, disableKeyEventPassthrough=False,
                      disableCursorEventPassthrough=False, showCursor=True)
    return result


def insert(parent, child):
    # Build from back to front. Beyond displays earlier siblings in front.
    parent["children"].insert(0, child)
    return child


def image(parent, name, x, y, w, h, asset=100001, color="ffffff", angle=0, visible=True):
    item = node("image", name, x, y, w, h, angle, visible)
    item.update(imageSource="StaticReference", imageId=asset, imageColor=argb(color), imageType="Stretch" if asset in (106038, 106051) else "Basic",
                enableMask=False, enableSoftEdge=False, softEdgeMode="Percentage", softEdgeWidthX=8,
                softEdgeWidthY=8, horizontalSoftRange=85, verticalSoftRange=85, enableFill=False,
                fillType="Horizontal", fillHorizontalType="Left", fillVerticalType="Bottom",
                fillRadial90Type="BottomLeft", fillRadialType="Bottom", fillAmount=1, reverseMaskArea=False)
    return insert(parent, item)


def text(parent, name, x, y, w, h, content, size, color=PAPER, visible=True, align="Middle"):
    item = node("textbox", name, x, y, w, h, visible=visible)
    item.update(fontSize=size, adaptiveFontSize=False, minimumFontSize=size, fontColor=argb(color),
                bgColor=0, enableOutline=False, outlineColor=0, horizontalAlignment=align,
                verticalAlignment="Middle", text=content)
    return insert(parent, item)


def cursor(parent, name, x, y, w, h):
    item = node("cursor", name, x, y, w, h)
    item["raycastTarget"] = True
    return insert(parent, item)


def fill_bar(parent, name, x, y, width, height, color):
    bar = image(parent, name, x, y, width, height, color=color)
    bar["enableFill"] = True


def scaled_group(parent, name, x, y, width, height, scale=1):
    group = insert(parent, node("container", name, x, y, width, height))
    for transform in group["transformByPlatform"].values():
        transform["scale"] = {"x": scale, "y": scale, "z": 1}
    return group


def star_path(parent, name, points, color):
    for i, (x, y) in enumerate(points):
        image(parent, f"{name}Star{i}", x, y, 6 if i % 2 else 10, 10 if i % 2 else 15,
              100004, color)
        if i:
            px, py = points[i-1]
            dx, dy = x-px, y-py
            image(parent, f"{name}Line{i}", (x+px)/2, (y+py)/2, math.hypot(dx, dy), 1,
                  color=color, angle=math.degrees(math.atan2(dy, dx)))


def make_sky(parent):
    # Separate the playable airspace from the horizon scenery. Keep silhouettes
    # low and soft enough to preserve the contrast of enemies and reaction text.
    image(parent, "Field", 0, 0, 650, 610, color="231b354a")
    image(parent, "NightSky", 0, -5, 646, 600, 106057, "38325869")
    rng = random.Random(412)
    for i in range(47):
        x, y = rng.randrange(-305, 306), rng.randrange(-245, 292)
        w = rng.choice((2, 2, 3, 4))
        image(parent, f"SkyStar{i}", x, y, w, w*1.25, 100004, "5caec1c6")
    star_path(parent, "WesternChart", [(-271, 88), (-226, 141), (-207, 122), (-174, 170)], "669fa89c")
    star_path(parent, "EasternChart", [(195, 215), (233, 185), (255, 212), (294, 232)], "597a979e")
    # The broken colonnade and its hanging stones are drawn entirely from
    # native shapes so the horizon travels with the playable GIL.
    def ruin(tag, x, y, depth):
        def part(name, dx, dy, w, h, asset, color, angle=0):
            image(parent, tag+name, x+dx*depth, y+dy*depth, w*depth, h*depth,
                  asset, color, angle)
        stone, edge, shade = "46617b86", "5d7b959a", "53506676"
        part("Island", 0, -3, 85, 22, 100003, stone, 180)
        part("Drop", -22, -13, 21, 34, 100003, shade, 174)
        part("Glint", -13, -32, 6, 10, 100004, edge)
        part("Base", 2, 9, 60, 4, 100001, edge)
        part("Step", 0, 12, 49, 3, 100001, stone)
        for i, (dx, height) in enumerate(((-20,32),(-4,48),(13,48),(25,20))):
            part(f"Column{i}", dx, 13+height/2, 4.5, height, 100001, stone)
            part(f"Foot{i}", dx, 15, 8, 3, 100001, edge)
            part(f"Capital{i}", dx, 13+height, 8, 3, 100001, edge)
        part("Lintel", 4.5, 64, 26, 3, 100001, edge)
        part("ArchL", 0, 59, 12, 2.5, 100001, edge, 38)
        part("ArchR", 9, 59, 12, 2.5, 100001, edge, -38)
    ruin("WesternRuin", -234, -84, .93)
    ruin("EasternRuin", 258, -54, .62)
    for x in (-325, 325):
        image(parent, f"Side{x}", x, 0, 1.5, 607, color="607c9296")
    for y in (-305, 305):
        image(parent, f"Edge{y}", 0, y, 650, 1.5, color="60899892")
        for x in (-307, 307):
            image(parent, f"Cap{x}_{y}", x, y, 34, 3, color="c8bba47e")
            image(parent, f"Pin{x}_{y}", x*325/307, y, 5, 8, 100004, GOLD)


def build():
    server = node("server-container", "ElementFlightUI")
    root = insert(server, node("container", "GameRoot", width=1600, height=900))
    root["scriptMappingIds"] = [1073760001]
    deck = scaled_group(root, "FlightDeck", 0, 0, 1600, 900)
    # Import keeps the canvas children, so the device layout belongs on the
    # first exported child, not the authoring canvas that wraps it.
    deck["syncAllDevices"] = False
    for platform in ("TOUCHSCREEN", "CONTROLLER_MOBILE"):
        deck["transformByPlatform"][platform] = dict(deck["transformByPlatform"][platform],
                                                      scale={"x": .8, "y": .8, "z": 1})
    image(deck, "Background", 0, 0, 2800, 1800, color="101e2e")
    image(deck, "Horizon", -390, -65, 1300, 1000, 106057, "652b4854")
    image(deck, "EasternHaze", 572, 85, 560, 870, 106057, "3d30495b")
    rng = random.Random(245)
    for i in range(36):
        x, y = rng.randrange(-790, 791), rng.randrange(-420, 421)
        size = rng.choice((2, 2, 3))
        image(deck, f"DistantStar{i}", x, y, size, size, 100004, "56a5b4ba")

    # A continuous horizon carries across the flight boundary and under the HUD.
    # The inner field is only a translucent wash over this same night sky.
    for layer, peaks, color in (
        ("Distant", [(-903,340,163),(-700,294,220),(-545,244,153),(-357,296,144),
                     (-176,244,91),(32,307,106),(242,285,148),(435,248,183),
                     (582,294,137),(773,338,184),(935,250,117)], "3a607d88"),
        ("Near", [(-944,330,96),(-746,262,138),(-593,226,107),(-421,268,84),
                  (-284,217,57),(-132,231,47),(47,277,53),(230,247,82),
                  (398,277,107),(582,218,84),(718,255,119),(888,325,101)], "b3162939"),
    ):
        for i, (x, width, height) in enumerate(peaks):
            image(deck, f"{layer}Peak{i}", x, -356+height/2, width, height,
                  100003, color)
    image(deck, "ValleyFloor", 0, -601, 2300, 490, color="172a39")
    star_path(deck, "OuterWest", [(-752,309),(-721,326),(-684,295),(-623,314)], "526a8591")
    star_path(deck, "OuterEast", [(424,293),(463,317),(489,305),(552,329)], "457b939f")

    field_x, field_y, scale = -137, 0, 1.16
    arena = scaled_group(deck, "Arena", field_x, field_y, 650, 610, scale)
    # Widen only the horizontal projection. Actors and text counter-scale below,
    # while hit positions, circular ranges and flight paths share one projection.
    projection = 1.22
    for transform in arena["transformByPlatform"].values():
        transform["scale"] = {"x": scale*projection, "y": scale, "z": 1}
    make_sky(arena)
    sky_nodes = {item["id"] for item in arena["children"]}

    def hidden(name, w, h, asset, color="ffffff"):
        return image(arena, name, 0, 0, w, h, asset, color, visible=False)

    # Impact graphics sit below the live actors and their gauges. An Overload
    # burst still has its own lifetime after its target disappears.
    for i in range(1, 25):
        hidden(f"Effect{i}", 25, 25, 106030)
        hidden(f"EffectMark{i}", 25, 25, 103009)
        hidden(f"ImpactStar{i}", 48, 48, 100004)
        spike = hidden(f"ImpactCross{i}", 48, 48, 100004)
        for transform in spike["transformByPlatform"].values():
            transform["rotation"] = {"x": 0, "y": 0, "z": 45}
    for i in range(1, 13):
        hidden(f"Frozen{i}", 64, 64, 106030, "c3a9edf4")
        hidden(f"IceEdge{i}", 16, 16, 103010, "d1c7f8ff")
        hidden(f"Enemy{i}", 52, 52, 102034)
        hidden(f"EnemyTrack{i}", 53, 4, 100001, "435064")
        bar = hidden(f"EnemyHP{i}", 53, 4, 100001, "e3a58b")
        bar["enableFill"] = True
        hidden(f"Aura{i}", 21, 21, 103009)
    for i in range(1, 33):
        hidden(f"Bullet{i}", 12, 24, 100004)
    for i in range(1, 6):
        hidden(f"Core{i}", 27, 27, 103011)
    for i in range(1, 9):
        hidden(f"Shard{i}", 19, 29, 100004)
    image(arena, "PlayerGlow", 0, -235, 73, 73, 106056, "7756c4c8")
    paint_paimon(scaled_group(arena, "Player", 0, -235, 76, 84), image, "Pilot_", .38)
    image(arena, "Flame", 0, -281, 20, 20, 103009)
    hidden("ShieldRing", 80, 80, 106030)
    for i in range(1, 25):
        for prefix, size in (("Damage", 28), ("Melt", 25)):
            label = text(arena, f"{prefix}{i}", 0, 0, 184, 88, "", size, visible=False)
            label.update(enableOutline=True, outlineColor=argb("a01a2333"))
    for item in arena["children"]:
        if item["id"] in sky_nodes or (item["name"].startswith("Effect") and not item["name"].startswith("EffectMark")):
            continue
        for transform in item["transformByPlatform"].values():
            transform["scale"] = {"x": 1/projection, "y": 1, "z": 1}

    image(deck, "TrialMark", -735, 392, 29, 38, 100004, GOLD)
    text(deck, "Title", -514, 395, 365, 55, "派蒙的星海巡航", 33, align="Left")
    image(deck, "TitleRule", -290, 393, 102, 1, color="69899999")
    text(deck, "StageTitle", -157, 394, 145, 49, "星海拦截", 23, GOLD, align="Left")

    image(deck, "QuestMark", -741, 218, 10, 14, 100004, GOLD)
    text(deck, "GoalTitle", -642, 218, 168, 42, "挑战目标", 22, GOLD, align="Left")
    text(deck, "QuestVerb", -654, 165, 174, 42, "击败敌人", 25, align="Left")
    text(deck, "Hud", -650, 115, 182, 60, "00 / 12", 37, align="Left")
    image(deck, "GoalTrack", -679, 70, 120, 3, color="435462")
    fill_bar(deck, "GoalFill", -679, 70, 120, 3, GOLD)

    for name, x, icon in (("Restart", 646, 100126), ("Pause", 720, 100002)):
        image(deck, name+"Ring", x, 387, 50, 50, 106030, "c1b6b198")
        if name == "Pause":
            image(deck, "PauseBarL", x-5, 387, 5, 18, color=PAPER)
            image(deck, "PauseBarR", x+5, 387, 5, 18, color=PAPER)
        else:
            image(deck, name+"Glyph", x, 387, 27, 27, icon, PAPER)
        cursor(deck, name+"Button", x, 387, 65, 66)
    text(deck, "RestartKey", 646, 344, 85, 31, "重试 3", 17, QUIET)
    text(deck, "PauseKey", 720, 344, 85, 31, "暂停 2", 17, QUIET)

    loadout = scaled_group(deck, "Loadout", 35, 0, 1600, 900)
    loadout["syncAllDevices"] = False
    for platform in ("TOUCHSCREEN","CONTROLLER_MOBILE"):
        loadout["transformByPlatform"][platform] = dict(loadout["transformByPlatform"][platform],
                                                        offset={"x": 30, "y": -129})
    image(loadout, "ElementRing", 354, 215, 72, 72, 106030, "ae998d75")
    image(loadout, "ElementIcon", 354, 215, 50, 50, 103009)
    text(loadout, "ElementCaption", 518, 239, 220, 36, "当前元素", 19, QUIET, align="Left")
    text(loadout, "Element", 535, 202, 253, 55, "火元素弹", 32, align="Left")
    image(loadout, "ElementRule", 505, 151, 375, 1, color="7688969a")
    for i, (key, (label, asset)) in enumerate(ELEMENTS.items()):
        x = 355 + i * 88 if i < 4 else 399 + (i-4) * 88
        y = 89 if i < 4 else -10
        prefix = "Element_" + key
        image(loadout, prefix+"TouchWell", x, y, 66, 66, 100002, "68293d4d", visible=False)
        image(loadout, prefix+"TouchEdge", x, y, 65, 65, 106030, "5fa8bdc3", visible=False)
        image(loadout, prefix+"Selected", x, y, 66, 66, 106030, GOLD, visible=(i == 0))
        image(loadout, prefix+"Icon", x, y, 48, 48, asset)
        text(loadout, prefix+"Label", x, y-42, 62, 47, label, 21)
        cursor(loadout, prefix+"Button", x, y-15, 82, 94)
    text(loadout, "SkillHint", 505, -107, 385, 38, "1  切换元素", 19, QUIET)
    text(loadout, "TouchHint", 612, 173, 177, 40, "点按切换元素", 19, "c3d0d5", visible=False)
    text(loadout, "ReactionHint", 505, -205, 400, 93, "", 22, GOLD)

    touch = scaled_group(deck, "MovePad", -690, -263, 220, 210)
    image(touch, "PadTrack", 0, 0, 129, 129, 106030, "407f9caa")
    for name, x, y, symbol in (("Left", -60,0,100104), ("Right",60,0,100103),
                               ("Up",0,58,100112), ("Down",0,-58,100111)):
        image(touch, name+"Disk", x, y, 58, 58, 100002, "de243746")
        image(touch, name+"Ring", x, y, 57, 57, 106030, "88aaabab")
        image(touch, name+"Arrow", x, y, 26, 26, symbol, PAPER)
        cursor(touch, name+"Button", x, y, 64, 64)
    image(deck, "FireRing", 639, -265, 96, 96, 106030, GOLD)
    image(deck, "FireGlyph", 639, -265, 52, 52, 102029, PAPER)
    text(deck, "FireHint", 639, -340, 210, 45, "按住射击", 21)
    cursor(deck, "FireButton", 639, -265, 102, 102)
    text(deck, "MoveHint", -650, -267, 215, 86, "W A S D\n移动", 22, QUIET)
    image(deck, "HealthTrack", field_x, -389, 353, 10, color="384953")
    fill_bar(deck, "HealthFill", field_x, -389, 353, 10, "9bd75a")
    text(deck, "LevelLabel", field_x-238, -387, 108, 41, "Lv. 90", 21, GOLD)
    text(deck, "HealthText", field_x, -416, 340, 41, "3000 / 3000", 23)
    text(deck, "ShieldText", field_x+258, -387, 153, 59, "", 18, GOLD)

    briefing = scaled_group(deck, "Briefing", field_x, field_y, 754, 706)
    image(briefing, "Veil", 0, 0, 748*projection, 698, color="9a172b3f")
    image(briefing, "Compass", 0, 105, 197, 197, 106030, "719f9d87")
    for x in (-102, 102):
        image(briefing, f"CompassPoint{x}", x, 105, 9, 15, 100004, GOLD)
    paint_paimon(scaled_group(briefing, "PaimonPortrait", 0, 105, 185, 190), image, "Portrait_", .88)
    text(briefing, "Overlay", 0, -34, 575, 88, "星海拦截", 41)
    text(briefing, "OverlayHint", 0, -92, 560, 54, "拦截来敌，保护派蒙", 24, "c5d2d9")
    image(briefing, "StartDisk", 0, -174, 245, 54, 100001, "ede1c9")
    image(briefing, "ButtonDiamondL", -122, -174, 28, 38, 100004, "ede1c9")
    image(briefing, "ButtonDiamondR", 122, -174, 28, 38, 100004, "ede1c9")
    text(briefing, "StartLabel", 0, -174, 235, 49, "开始挑战", 24, "253241")
    cursor(briefing, "StartButton", 0, -174, 266, 65)
    text(deck, "StateLabel", 0, 0, 20, 20, "", 16, visible=False)
    return server, root


def project_asset(root, kind, name):
    return {"version": 1, "layoutSchemaVersion": 2, "meta": {"name": name, "assetType": kind+"-control-template",
            "sourceFormat": "authoring", "sourceFile": ""}, "canvasId": "pc-16-9", "selectedId": root["id"], "root": root}


def main():
    server, root = build()
    empty = node("server-container", "ClientTemplates")
    source = "\n\n".join((ROOT/"src"/f).read_text(encoding="utf-8").rstrip() for f in
                         ("combat.lua", "game-core.lua", "client-ui.lua")) + "\n"
    save = {"format":"qxqy-simulator-save", "version":4, "meta":{"name":"派蒙的星海巡航 · 七元素"},
            "activeAssetType":"server-control-template", "serverLogic":{"version":1,"rules":[]},
            "controlGuidChanges":[], "scriptSync":None, "assets":{
                "server":project_asset(server, "server", "ElementFlightUI"),
                "client":project_asset(empty, "client", "ClientTemplates"), "scripts":[{
                    "id":"ev-main-script", "guid":1073760001, "path":"element-flight.lua", "source":source,
                    "controlId":root["id"], "controlAsset":"server"}]}}
    for path in ("assets", "exports"):
        (ROOT/path).mkdir(exist_ok=True)
    (ROOT/"exports/element-flight.lua").write_text(source,encoding="utf-8", newline="\n")
    (ROOT/"assets/project.save.json").write_text(json.dumps(save,ensure_ascii=False,indent=1)+"\n",encoding="utf-8", newline="\n")
    print("Wrote native save with",serial,"nodes. Lua SHA256",hashlib.sha256(source.encode()).hexdigest())


if __name__ == "__main__":
    main()
