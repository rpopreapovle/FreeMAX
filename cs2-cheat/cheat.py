"""CS2 external cheat — entry point.

Reads cs2.exe memory from outside the process, so nothing is injected
into the game. Draws an ESP overlay and drives the mouse for the aimbot.

Run as administrator. Windows only.
"""

from __future__ import annotations

import ctypes
import sys
import time

from core import config, esp, memory, offsets
from core.aim import Aimbot
from core.log import log


def main() -> int:
    if sys.platform != "win32":
        log("этот чит только для Windows, дружище")
        return 1

    if not ctypes.windll.shell32.IsUserAnAdmin():
        log("запусти от администратора, иначе память не прочитать")
        return 1

    cfg = config.load("config.json")
    mem = memory.Process("cs2.exe")
    log(f"нашёл процесс: {mem.name} (pid {mem.pid})")

    base = mem.module_base("client.dll")
    if not base:
        log("client.dll не загружен — ты вообще в игре?")
        return 1
    log(f"client.dll @ 0x{base:X}")

    off = offsets.load(base, "offsets.json")
    aim = Aimbot(mem, off, cfg)
    overlay = esp.Overlay(mem, off, cfg)

    log("поехали. F1 ESP, F2 aim, F3 trigger, Insert меню")
    try:
        while True:
            frame = overlay.tick()
            aim.tick(frame)
            time.sleep(1 / cfg.target_fps)
    except KeyboardInterrupt:
        log("выхожу, пока VAC не проснулся")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
