#!/usr/bin/env python3
"""Sweep one fourth-beat CIRCLE press against the game's own score judgement.

The save state is an unmodified first-stage state. Each trial starts from the
same state, presses CIRCLE for two frames and captures frame 100. A change in
the Heat score glyph compared with the no-input baseline is the success test.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parent.parent
EXE = ROOT / "build-release" / "Bust_A_Groove_2_Recompiled"
DISC = ROOT / "Bust A Groove 2 (USA)" / "Bust A Groove 2 (USA).cue"
STATE = ROOT / "saves" / "openbios" / "state_80038270_slot09.pst"


def score_glyph(image):
    pixels = subprocess.check_output([
        "magick", str(image), "-crop", "24x14+93+207", "+repage",
        "-depth", "8", "rgb:-"])
    return hashlib.sha256(pixels).hexdigest()


def run_trial(out, press_frame=None, pulse_frames=2):
    out.mkdir(parents=True, exist_ok=True)
    args = [str(EXE), "--no-launcher", "--renderer", "software", "--game",
            "game.toml", "--disc", str(DISC), "--load-state", str(STATE),
            "--capture-out", str(out), "--capture-size", "320x240",
            "--capture-from", "100", "--capture-to", "100",
            "--capture-every", "1", "--exit-at-frame", "101"]
    if press_frame is not None:
        script = out / "press.input"
        script.write_text(f"{press_frame} CIRCLE\n{press_frame + pulse_frames} NONE\n")
        args += ["--input-script", str(script)]
    env = os.environ.copy()
    env["PSX_INTERNAL_RESOLUTION"] = "1x"
    log = out / "runtime.log"
    with log.open("w") as stream:
        subprocess.run(args, cwd=ROOT, env=env, stdout=stream,
                       stderr=subprocess.STDOUT, check=True)
    image = out / "frame_000100.png"
    if not image.is_file():
        raise RuntimeError(f"missing screenshot: {image}")
    return score_glyph(image)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--first", type=int, default=50)
    parser.add_argument("--last", type=int, default=85)
    parser.add_argument("--pulse-frames", type=int, default=2)
    args = parser.parse_args()
    if args.pulse_frames < 1:
        parser.error("--pulse-frames must be positive")
    if not STATE.is_file():
        raise SystemExit(f"stage state missing: {STATE}")
    out = ROOT / "analysis" / "timing_probe" / f"command_sweep_p{args.pulse_frames}"
    baseline = run_trial(out / "baseline")
    trials = []
    for frame in range(args.first, args.last + 1):
        signature = run_trial(out / f"frame_{frame:03d}", frame, args.pulse_frames)
        trials.append({"press_frame": frame, "score_changed": signature != baseline,
                       "score_glyph_sha256": signature})
        print(f"{frame}: {'SCORE' if signature != baseline else 'MISS'}", flush=True)
    successes = [x["press_frame"] for x in trials if x["score_changed"]]
    result = {"baseline_score_glyph_sha256": baseline, "press_duration_frames": args.pulse_frames,
              "capture_frame": 100, "trials": trials, "successful_press_frames": successes}
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"successful_press_frames": successes,
                      "result": str(out / "result.json")}, indent=2))


if __name__ == "__main__":
    main()
