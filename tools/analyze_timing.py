#!/usr/bin/env python3
"""Summarize deterministic frame-capture timing without third-party modules."""

import argparse
from array import array
import json
import math
from pathlib import Path
import statistics
import subprocess
import wave


def menu_response(images, press_frame):
    paths = sorted(images.glob("frame_*.png"))
    if not paths:
        raise ValueError(f"no PNG frames in {images}")
    raw = subprocess.check_output(
        ["magick", "identify", "-format", "%f %[fx:mean]\\n", *map(str, paths)],
        text=True,
    )
    means = {int(line.split()[0][6:12]): float(line.split()[1])
             for line in raw.splitlines()}
    baseline = statistics.median(means[f] for f in range(press_frame - 5, press_frame)
                                 if f in means)
    first = next((f for f in sorted(means) if f >= press_frame
                  and means[f] < baseline - 0.01), None)
    return {"press_frame": press_frame, "first_visible_change_frame": first,
            "visual_response_frames": None if first is None else first - press_frame,
            "visual_response_ms_at_59_94_hz": None if first is None else
            round((first - press_frame) * 1001 / 60, 2),
            "baseline_mean_brightness": round(baseline, 6),
            "first_change_mean_brightness": None if first is None else round(means[first], 6)}


def wav_metrics(path, from_frame, to_frame):
    with wave.open(str(path), "rb") as wav:
        rate, channels, frames = wav.getframerate(), wav.getnchannels(), wav.getnframes()
        if wav.getsampwidth() != 2 or channels != 2:
            raise ValueError("expected 16-bit stereo PCM")
        samples = array("h")
        samples.frombytes(wav.readframes(frames))
    # 100 ms blocks reveal long dropouts without mistaking a quiet beat for silence.
    block = rate // 10
    rms = []
    for start in range(0, frames, block):
        mono = samples[2 * start:2 * min(start + block, frames):2]
        if mono:
            rms.append(math.sqrt(sum(s * s for s in mono) / len(mono)))
    seconds = frames / rate
    nominal_seconds = (to_frame - from_frame) * 1001 / 60000
    return {"sample_rate_hz": rate, "channels": channels, "sample_frames": frames,
            "seconds": round(seconds, 6), "video_frame_span": to_frame - from_frame,
            "nominal_video_seconds_at_59_94_hz": round(nominal_seconds, 6),
            "endpoint_difference_ms": round((seconds - nominal_seconds) * 1000, 3),
            "rms_min_100ms": round(min(rms), 1),
            "rms_max_100ms": round(max(rms), 1),
            "silent_100ms_blocks_below_100_pcm": sum(v < 100 for v in rms),
            "total_100ms_blocks": len(rms)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--capture-dir", type=Path, default=Path("analysis/timing_probe"))
    args = parser.parse_args()
    base = args.capture_dir
    result = {
        "menu": menu_response(base / "menu_latency", 5450),
        "stage_audio": wav_metrics(base / "music.wav", 7400, 8600),
    }
    out = base / "timing_metrics.json"
    out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
