"""Line commands and real POSIX immediate-key terminal frontend."""
import argparse
import os
from pathlib import Path
import select
import shlex
import shutil
import sys

from . import __version__
from .engine import GameError, Session
from . import render
from .storage import StorageError, export, load, read_envelope, save, verify


def default_save(practice=None):
    root = Path(os.environ.get("XDG_DATA_HOME", str(Path.home()/".local"/"share")))
    return root/"shutterwatch"/(f"practice-{practice}-r2.json" if practice is not None else "campaign-r2.json")


def read_key():
    if os.name != "posix" or not sys.stdin.isatty():
        raise GameError("即时键盘需要 POSIX TTY；请使用默认行命令模式。")
    import termios
    import tty
    fd = sys.stdin.fileno()
    previous = termios.tcgetattr(fd)
    try:
        # TCSANOW preserves keys already typed while the previous frame was drawing.
        tty.setraw(fd, when=termios.TCSANOW)
        raw = os.read(fd, 1)
        if raw == b"\x1b" and select.select([fd], [], [], .08)[0]:
            raw += os.read(fd, 2)
        return raw.decode("utf-8", errors="replace")
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, previous)


class App:
    def __init__(self, session, save_path=None, color=False, keys=False, quiet=False):
        self.session, self.save_path = session, save_path
        self.color, self.keys, self.quiet = color, keys, quiet

    def persist(self):
        if self.save_path is not None:
            save(self.session, self.save_path)

    def show(self, clear=False):
        if clear:
            print("\x1b[2J\x1b[H", end="")
        size = shutil.get_terminal_size((80, 40))
        print(render.frame(self.session, width=size.columns, height=size.lines if self.keys else None, color=self.color), flush=True)

    def execute(self, line):
        """Return (keep_running, accepted). Paths preserve case; game tokens normalize."""
        if not line.strip() or line.lstrip().startswith("#"):
            return True, True
        try:
            words = shlex.split(line)
            cmd, args = words[0].lower(), words[1:]
            if cmd in ("quit", "q", "exit") and not args:
                self.persist()
                print("已保存并退出。" if self.save_path is not None else "退出（未启用自动保存）。")
                return False, True
            information = {"help": lambda: render.HELP, "?": lambda: render.HELP,
                "goals": lambda: render.goals(self.session),
                "inventory": lambda: render.inventory(self.session),
                "intel": lambda: render.intel(self.session),
                "campaign": lambda: render.campaign(self.session),
                "brief": lambda: self.session.definition()["brief"]+"\n"+self.session.definition()["hint"],
                "log": lambda: "\n".join(f"t{e['tick']:03d} {e['text']}" for e in (self.session.world or {}).get("log", [])) or "暂无事件。",
                "journal": lambda: "已成功带回：\n"+"\n".join(self.session.campaign["archive"]) if self.session.campaign["archive"] else "尚未带回档案。"}
            if cmd in information and not args:
                print("\n".join(render.wrap(information[cmd](), shutil.get_terminal_size((80, 40)).columns)), flush=True)
                return True, True
            if cmd in ("look", "map") and not args:
                self.show()
                return True, True
            if cmd == "inspect" and len(args) == 2:
                print(render.inspect(self.session, int(args[0]), int(args[1])))
                return True, True
            if cmd == "forecast" and len(args) == 1:
                print(render.forecast(self.session, args[0].lower()))
                return True, True
            if cmd in ("save", "load", "export"):
                if len(args) > 1 or (cmd != "save" and len(args) != 1):
                    raise GameError("save [路径] / load 路径 / export 路径。")
                path = Path(args[0]).expanduser() if args else self.save_path
                if path is None:
                    raise GameError("未启用自动保存；请指定 save 路径。")
                if cmd == "save":
                    save(self.session, path)
                    print(f"已保存：{path}")
                elif cmd == "load":
                    restored = load(path)
                    self.session = restored
                    if self.save_path is not None:
                        self.save_path = path
                    print(f"完整性与逐动作重放通过；已读取：{path}")
                    self.show()
                else:
                    export(self.session, path)
                    print(f"已导出 {len(self.session.history)} 个动作的精确回放：{path}")
                return True, True
            reply = self.session.command(line)
            if not reply.ok:
                print("未执行："+reply.text, file=sys.stderr, flush=True)
                return True, False
            self.persist()
            if not self.quiet and not self.keys:
                print(reply.text)
                self.show()
            return True, True
        except (GameError, StorageError, OSError, ValueError) as error:
            print("未执行："+str(error), file=sys.stderr, flush=True)
            return True, False

    def line_loop(self):
        self.show()
        while True:
            try:
                line = input("闭馆之后> ")
            except EOFError:
                self.persist()
                print("\n输入结束。"+("已保存。" if self.save_path is not None else ""))
                break
            keep, _ = self.execute(line)
            if not keep:
                break

    def key_loop(self):
        bindings = {"w": "n", "a": "w", "s": "s", "d": "e",
                    "\x1b[A": "n", "\x1b[B": "s", "\x1b[C": "e", "\x1b[D": "w",
                    ".": "wait", " ": "wait", "e": "use", "g": "take", "x": "extract",
                    "q": "quit", "\x03": "quit", "n": "n", "h": "w", "j": "s", "k": "n", "l": "e"}
        meta = {"help", "?", "goals", "campaign", "inventory", "inspect", "brief", "log", "intel", "forecast", "journal", "export", "save"}
        while True:
            self.show(clear=True)
            print("WASD/箭头移动 · C步态 · E使用 · G拿取 · X撤离 · :命令 · ?帮助 · Q保存退出", flush=True)
            raw = read_key()
            key_ = raw if raw.startswith("\x1b") else raw.lower()
            if key_ == ":":
                try:
                    line = input("命令> ")
                except EOFError:
                    line = "quit"
            elif key_ == "c":
                if not self.session.active:
                    line = "campaign"
                else:
                    stances = ["creep", "walk", "run"]
                    stance = stances[(stances.index(self.session.world["stance"])+1) % 3]
                    line = "stance "+stance
            elif key_ == "?":
                line = "help"
            elif key_ in bindings:
                line = bindings[key_]
            else:
                continue
            keep, accepted = self.execute(line)
            if not keep:
                return
            if not accepted or (line.split() and line.split()[0].lower() in meta):
                print("按任意键返回。", flush=True)
                read_key()


def replay_main(argv):
    parser = argparse.ArgumentParser(prog="python3 -m shutterwatch replay", description="逐动作重执行，并核验状态与可见地图。")
    parser.add_argument("file", type=Path)
    parser.add_argument("--frame", type=int)
    parser.add_argument("--watch", action="store_true")
    parser.add_argument("--plain", action="store_true")
    args = parser.parse_args(argv)
    try:
        envelope = read_envelope(args.file)
        rules = envelope.get("rules")
        replay_session, replay_render, replay_verify = Session, render, verify
        if rules == 1:
            from .legacy_v1.engine import Session as replay_session
            from .legacy_v1 import render as replay_render
            from .legacy_v1.storage import verify as replay_verify
        session, frames = replay_verify(args.file, collect_frames=args.frame is not None or args.watch)
        print(f"VERIFIED rules={rules} actions={len(session.history)} digest={session.digest()} seed={session.config['seed']}")
        if args.frame is not None:
            if not 0 <= args.frame < len(frames):
                raise GameError(f"frame 须为 0–{len(frames)-1}；0 是尚未出发的状态。")
            shown = replay_session(**session.config)
            shown.restore(frames[args.frame])
            print(replay_render.frame(shown, color=not args.plain and sys.stdout.isatty()))
        if args.watch:
            index = args.frame or 0
            shown = replay_session(**session.config)
            while True:
                shown.restore(frames[index])
                print("\x1b[2J\x1b[H", end="")
                print(replay_render.frame(shown, color=not args.plain))
                print(f"回放 {index}/{len(frames)-1} · ←/B 前一动作 · →/空格 后一动作 · Q退出", flush=True)
                raw = read_key()
                key_ = raw if raw.startswith("\x1b") else raw.lower()
                if key_ in ("q", "\x03"):
                    break
                if key_ in ("\x1b[D", "b", "h"):
                    index = max(0, index-1)
                if key_ in ("\x1b[C", " ", "l", "\r", "\n"):
                    index = min(len(frames)-1, index+1)
        return 0
    except (StorageError, GameError, OSError, ValueError) as error:
        print("回放失败："+str(error), file=sys.stderr)
        return 2


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "replay":
        return replay_main(argv[1:])
    parser = argparse.ArgumentParser(description="闭馆之后 / Shutterwatch · 原创终端潜行战役")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--new", action="store_true", help="从新战役开始（指定保存路径会覆盖它，旧文件为 .bak）")
    parser.add_argument("--seed", type=int, help="初始巡逻相位，默认 13")
    parser.add_argument("--practice", type=int, choices=range(8), help="独立练习档，启动指定任务")
    parser.add_argument("--hub", action="store_true", help="新档先停在任务间")
    parser.add_argument("--save", type=Path, help="自动保存路径")
    parser.add_argument("--no-save", action="store_true", help="不读写自动存档；显式 save/load 仍可用")
    parser.add_argument("--keys", action="store_true", help="POSIX 即时键盘；默认行命令")
    parser.add_argument("--plain", action="store_true", help="禁用颜色（键盘模式仍使用清屏控制序列）")
    parser.add_argument("--script", type=Path, help="执行行命令文件；错误即停止")
    parser.add_argument("--quiet", action="store_true", help="脚本模式只画最后一帧")
    parser.add_argument("--export", type=Path, help="结束后导出精确回放")
    parser.add_argument("--expect", choices=("active", "won", "captured", "failed", "retreated", "campaign"))
    args = parser.parse_args(argv)
    app = None
    try:
        if args.keys and (os.name != "posix" or not sys.stdin.isatty()):
            raise GameError("--keys 需要 POSIX TTY；请去掉此参数使用行命令。")
        path = (args.save or default_save(args.practice)).expanduser()
        if path.exists() and not args.new and not args.no_save:
            if args.seed is not None or args.hub:
                raise GameError("已有存档将被续读；修改 seed 或从 hub 开始请同时使用 --new。")
            session = load(path)
        else:
            session = Session(13 if args.seed is None else args.seed, args.practice)
            if not args.hub:
                reply = session.command(f"start {args.practice if args.practice is not None else 0}")
                if not reply.ok:
                    raise GameError(reply.text)
        app = App(session, save_path=None if args.no_save else path,
                  color=not args.plain and sys.stdout.isatty(), keys=args.keys, quiet=args.quiet)
        app.persist()
        if args.script:
            for line_number, line in enumerate(args.script.read_text(encoding="utf-8").splitlines(), 1):
                keep, accepted = app.execute(line)
                if not accepted:
                    print(f"脚本停在 {args.script}:{line_number}。", file=sys.stderr)
                    return 2
                if not keep:
                    break
            app.show()
        elif args.keys:
            app.key_loop()
        else:
            app.line_loop()
        if args.export:
            export(app.session, args.export)
        if args.expect:
            actual = app.session.world["status"] if app.session.world else "hub"
            matched = app.session.campaign["finished"] if args.expect == "campaign" else actual == args.expect
            if not matched:
                print(f"预期 {args.expect}，实际 {actual}。", file=sys.stderr)
                return 3
        return 0
    except (StorageError, GameError, OSError, ValueError) as error:
        print("无法启动："+str(error), file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        if app is not None:
            app.persist()
            print("\n已中断。"+("进度已保存。" if app.save_path is not None else ""))
        else:
            print("\n已中断，尚未建立游戏会话。")
        return 130
