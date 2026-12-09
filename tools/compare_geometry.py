#!/usr/bin/env python3
"""Capture a repeatable stage scene with PGXP vertex correction on or off."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "psxrecomp" / "tools"))
from debug_client import query  # noqa: E402


def cmd(name, **fields):
    reply = query("127.0.0.1", 4370, {"cmd": name, **fields}, timeout=8)
    if not reply.get("ok"):
        raise RuntimeError(f"{name}: {reply}")
    return reply


def wait_until(predicate, process, timeout=30):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if process.poll() is not None:
            raise RuntimeError(f"Runtime exited: {process.returncode}")
        try:
            if predicate():
                return
        except OSError:
            pass
        time.sleep(0.1)
    raise TimeoutError("Runtime did not reach the requested point")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--geom", type=int, choices=(0, 1), required=True)
    parser.add_argument("--slot", type=int, default=10)
    args = parser.parse_args()
    out = ROOT / "analysis" / "geometry_probe"
    out.mkdir(parents=True, exist_ok=True)
    label = "on" if args.geom else "off"
    env = os.environ.copy()
    env["PSX_DEBUG_SERVER"] = "1"
    env["PSX_INTERNAL_RESOLUTION"] = "4x"
    env["PSX_GEOMETRY_CORRECTION"] = str(args.geom)
    env["PSX_PERSPECTIVE_TEXTURING"] = "1"
    exe = ROOT / "build-release" / "Bust_A_Groove_2_Recompiled"
    disc = ROOT / "Bust A Groove 2 (USA)" / "Bust A Groove 2 (USA).cue"
    launch = [str(exe), "--no-launcher", "--hidden-window", "--renderer", "opengl",
              "--game", str(ROOT / "game.toml"), "--disc", str(disc)]
    with (out / f"runtime_{label}.log").open("w") as log:
        process = subprocess.Popen(launch, cwd=ROOT, env=env, stdout=log,
                                   stderr=subprocess.STDOUT)
        try:
            wait_until(lambda: cmd("frame")["frame"] >= 200, process, timeout=45)
            cmd("savestate", op="load", slot=args.slot)
            wait_until(lambda: (s := cmd("savestate_status"))["last_op"] == "load"
                       and s["last_slot"] == args.slot and not s["pending"], process)
            status = cmd("savestate_status")
            if not status["last_ok"]:
                cmd("turbo", enabled=1)
                for target in (4700, 5000, 5300, 5600):
                    wait_until(lambda: cmd("frame")["frame"] >= target, process, timeout=120)
                    frame = cmd("frame")["frame"]
                    cmd("set_input", buttons="0xBFFF")
                    wait_until(lambda: cmd("frame")["frame"] >= frame + 8, process)
                    cmd("clear_input")
                wait_until(lambda: cmd("frame")["frame"] >= 7150, process, timeout=120)
                cmd("turbo", enabled=0)
                cmd("savestate", op="save", slot=args.slot)
                wait_until(lambda: (s := cmd("savestate_status"))["last_op"] == "save"
                           and s["last_slot"] == args.slot and not s["pending"], process)
            time.sleep(2)
            first = cmd("geom_correction")
            frame = cmd("frame")["frame"]
            wait_until(lambda: cmd("frame")["frame"] >= frame + 180, process)
            second = cmd("geom_correction")
            image = out / f"stage_{label}.png"
            cmd("screenshot_hires", path=str(image))
            wait_until(image.exists, process)
            result = {"mode": label, "frame": cmd("frame")["frame"],
                      "first": first, "second": second, "image": str(image)}
            (out / f"geometry_{label}.json").write_text(json.dumps(result, indent=2))
            print(json.dumps(result, indent=2))
        finally:
            try:
                cmd("quit")
            except (OSError, RuntimeError):
                process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    main()
