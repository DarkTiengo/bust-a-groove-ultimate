#!/usr/bin/env python3
"""Measure the live SDL audio buffer during the first Bust A Groove 2 stage.

Requires a locally built PSXRecomp runtime and its TCP debug server. The
frame-targeted menu inputs are only navigation; the actual measurement is made
after turbo is disabled and the audio bridge has settled.
"""

import json
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "psxrecomp" / "tools"))
from debug_client import query  # noqa: E402


def cmd(name, **kwargs):
    result = query("127.0.0.1", 4370, {"cmd": name, **kwargs}, timeout=5)
    if not result.get("ok"):
        raise RuntimeError(f"{name}: {result}")
    return result


def wait_for_frame(target, process, timeout=120):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"runtime exited early: {process.returncode}")
        try:
            frame = cmd("frame")["frame"]
        except OSError:
            time.sleep(0.1)
            continue
        if frame >= target:
            return frame
        time.sleep(0.03)
    raise TimeoutError(f"frame {target} not reached")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--game-config", default="game.toml")
    parser.add_argument("--label", default="baseline")
    parser.add_argument("--state-slot", type=int,
                        help="Load an existing stage save state instead of replaying menus")
    parser.add_argument("--settle-seconds", type=float, default=5,
                        help="Wait after loading a state before sampling the live audio buffer")
    parser.add_argument("--resolution", default="1x",
                        help="PSX internal resolution preset for the live renderer")
    args_cli = parser.parse_args()
    exe = ROOT / "build-release" / "Bust_A_Groove_2_Recompiled"
    disc = ROOT / "Bust A Groove 2 (USA)" / "Bust A Groove 2 (USA).cue"
    game_config = Path(args_cli.game_config)
    if not game_config.is_absolute():
        game_config = ROOT / game_config
    if not exe.is_file() or not disc.is_file():
        raise SystemExit("Build the runtime and provide the local disc first")
    out = ROOT / "analysis" / "timing_probe"
    out.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["PSX_DEBUG_SERVER"] = "1"
    env["PSX_INTERNAL_RESOLUTION"] = args_cli.resolution
    args = [str(exe), "--no-launcher", "--hidden-window", "--renderer", "opengl",
            "--game", str(game_config), "--disc", str(disc)]
    with (out / f"live_runtime_{args_cli.label}.log").open("w") as log:
        process = subprocess.Popen(args, cwd=ROOT, env=env, stdout=log,
                                   stderr=subprocess.STDOUT)
        try:
            wait_for_frame(200, process)
            menu_events = []
            if args_cli.state_slot is not None:
                cmd("savestate", op="load", slot=args_cli.state_slot)
                for _ in range(100):
                    status = cmd("savestate_status")
                    if status.get("last_op") == "load" and status.get("last_slot") == args_cli.state_slot and not status.get("pending"):
                        if not status.get("last_ok"):
                            raise RuntimeError(f"save-state load failed: {status}")
                        break
                    time.sleep(0.1)
                else:
                    raise TimeoutError("save-state load did not complete")
                time.sleep(args_cli.settle_seconds)
            else:
                cmd("turbo", enabled=1)
                for target in (5450, 5750, 6050, 6350):
                    down = wait_for_frame(target, process)
                    cmd("set_input", buttons="0xBFFF")  # CROSS, active-low
                    up = wait_for_frame(down + 8, process)
                    cmd("clear_input")
                    menu_events.append({"target": target, "down": down, "up": up})
                wait_for_frame(7700, process)
                cmd("turbo", enabled=0)
                wait_for_frame(7900, process)
            readings = []
            for _ in range(21):
                frame = cmd("frame")["frame"]
                stats = cmd("audio_stats")
                readings.append({"frame": frame, "t_monotonic": time.monotonic(),
                                 "audio": stats})
                time.sleep(0.5)
            data = {"menu_events": menu_events, "readings": readings}
            result_path = out / f"live_audio_stats_{args_cli.label}.json"
            result_path.write_text(json.dumps(data, indent=2) + "\n")
            first, last = readings[0], readings[-1]
            print(json.dumps({
                "frames": [first["frame"], last["frame"]],
                "buffer_ms_first_last": [round(first["audio"]["out"]["fill_ms"], 1),
                                         round(last["audio"]["out"]["fill_ms"], 1)],
                "target_ms": last["audio"]["out"]["target_ms"],
                "underruns_delta": last["audio"]["out"]["underruns"] - first["audio"]["out"]["underruns"],
                "overflow_delta": last["audio"]["out"]["overflow_drops"] - first["audio"]["out"]["overflow_drops"],
                "host_audio_frames_delta": last["audio"]["taps"][2]["frames"] - first["audio"]["taps"][2]["frames"],
                "output": str(result_path)}, indent=2))
        finally:
            try:
                cmd("quit")
            except (OSError, RuntimeError):
                pass
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait(timeout=5)


if __name__ == "__main__":
    main()
