#!/usr/bin/env python3
"""Mede ao vivo, numa música inteira, o ritmo dos quadros e a relação áudio/jogo.

Abre o jogo pelo jogar.sh (mesmas opções de quem joga), navega até a primeira
fase, e amostra o servidor de depuração até o fim da música:
  - intervalo entre quadros liberados pelo pacer e entre trocas de imagem
    (anel "latency"; o frame_wall_ring é carimbado antes do pacer e só mostra
    a alternância de carga do jogo, que desenha a cada dois vblanks);
  - vblanks físicos do monitor (DRM), para ver quantos cada imagem ocupa;
  - amostras do SPU por quadro do jogo (deriva música x lógica);
  - fila de áudio, correção de taxa, underruns e descartes;
  - estado da trava de vblank.
A música toca durante a medição. Não silencie o jogo no mixer: o PipeWire
guarda o mudo por aplicativo. Não rode com outra instância do jogo aberta.
"""
import argparse, array, fcntl, glob, json, os, statistics as st, struct, subprocess, sys
import threading, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "psxrecomp" / "tools"))
from debug_client import query  # noqa: E402

STATE_ADDR, STAGE_STATE = "0x8005E7B4", 0x0F
GUEST_MS = 1000 * 566122 / 33868800   # vblank NTSC do PS1, 59,826 Hz


def cmd(name, **kw):
    r = query("127.0.0.1", 4370, {"cmd": name, **kw}, timeout=15)
    if not r.get("ok"):
        raise RuntimeError(f"{name}: {r}")
    return r


def state():
    r = cmd("read_ram", addr=STATE_ADDR, len=4)
    return int.from_bytes(bytes.fromhex(r["hex"].replace(" ", "")), "little")


class Vblanks(threading.Thread):
    """Carimbos dos vblanks do monitor aceso (DRM_IOCTL_WAIT_VBLANK relativo 0)."""
    def __init__(self):
        super().__init__(daemon=True)
        self.ts, self.on = [], True

    def run(self):
        fds = []
        for c in sorted(glob.glob("/dev/dri/card*")):
            for pipe in range(4):
                fds.append((os.open(c, os.O_RDWR), pipe))
        def last(fd, pipe):
            b = array.array("B", struct.pack("IIQQ", 1 | ((pipe << 1) & 0x3E), 0, 0, 0))
            try:
                fcntl.ioctl(fd, 0xC018643A, b, True)
            except OSError:
                return None
            _, _, sec, us = struct.unpack("IIqq", b.tobytes())
            return sec * 1000000 + us if sec else None
        a = [last(*f) for f in fds]; time.sleep(.2)
        alive = [f for f, x in zip(fds, a) if x and last(*f) != x]
        while self.on and alive:
            x = last(*alive[0])
            if x and (not self.ts or x != self.ts[-1]):
                self.ts.append(x)
            time.sleep(0.001)


def pct(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(len(v) * p))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", default="atual")
    ap.add_argument("--offset", type=int, default=0,
                    help="desloca os comandos do menu; muda o adversário/palco (13 = Comet)")
    ap.add_argument("--seconds", type=float, default=110, help="duração medida na fase")
    ap.add_argument("--memcard-dir", required=True, help="pasta temporária de cartões")
    ap.add_argument("--exe", help="executável alternativo, dentro de build-release")
    ap.add_argument("opcoes", nargs="*", default=[], help="opções do jogar.sh, depois de --")
    a = ap.parse_args()
    if subprocess.run(["pgrep", "-x", "Bust_A_Groove_2"], capture_output=True).returncode == 0:
        raise SystemExit("O jogo já está aberto.")
    out = ROOT / "analysis" / "timing_probe"
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PSX_DEBUG_SERVER="1")
    launcher = (ROOT / "jogar.sh").read_text().replace(
        'ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"', f'ROOT="{ROOT}"')
    launcher = launcher.rstrip() + f' --memcard-dir "{a.memcard_dir}"\n'
    if a.exe:
        launcher = launcher.replace("Bust_A_Groove_2_Recompiled", a.exe)
    with (out / f"rhythm_{a.label}.log").open("w") as log:
        p = subprocess.Popen(["bash", "-c", launcher, "jogar.sh", *a.opcoes],
                             cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(300):
                if p.poll() is not None:
                    raise RuntimeError(f"o jogo saiu: {p.returncode}")
                try:
                    cmd("frame"); break
                except OSError:
                    time.sleep(0.1)
            cmd("input_route_clear")
            prev = 0
            first = 4700 + a.offset
            for t in (4700, 5000, 5300, 5600):
                t += a.offset
                if t > first:
                    cmd("input_route_append", frames=t - prev, buttons=0xFFFF)
                cmd("input_route_append", frames=8, buttons=0xBFFF)
                prev = t + 8
            cmd("input_route_start", at_frame=first)
            cmd("turbo", enabled=1)
            while cmd("frame")["frame"] < 5700 + a.offset:
                time.sleep(0.05)
            cmd("turbo", enabled=0)
            t_end = time.monotonic() + 200
            while not (cmd("frame")["frame"] > 5650 + a.offset and state() == STAGE_STATE):
                if time.monotonic() > t_end:
                    raise TimeoutError("a fase não abriu")
                time.sleep(0.2)
            time.sleep(12)                      # carga e "ready"
            frames, aud, locks, lat = {}, [], [], []
            vb = Vblanks(); vb.start()
            t0 = time.monotonic()
            nextwall = t0
            while time.monotonic() - t0 < a.seconds and state() == STAGE_STATE:
                s = cmd("audio_stats")
                f = cmd("frame")["frame"]
                aud.append(dict(t=time.monotonic() - t0, frame=f, spu=s["taps"][0]["frames"],
                                cd=s["taps"][1]["frames"], host=s["taps"][2]["frames"], **s["out"]))
                lat.append(cmd("latency", window=120, raw=1, count=100))
                if time.monotonic() >= nextwall:
                    locks.append(cmd("vblank_lock")); nextwall += 5
                time.sleep(0.25)
            vb.on = False
            try:
                cmd("present_shot", path=str(out / f"rhythm_{a.label}.png")); time.sleep(1)
            except (RuntimeError, OSError) as e:
                print("sem captura:", e)
        finally:
            try:
                cmd("quit")
            except (OSError, RuntimeError):
                pass
            try:
                p.wait(timeout=15)
            except subprocess.TimeoutExpired:
                p.terminate(); p.wait(timeout=10)
    # Cada resposta do anel conta o tempo a partir do seu primeiro quadro;
    # os quadros repetidos entre respostas alinham tudo num relógio só.
    for r in lat:
        rows = [x for x in r["frames"][:-2] if x["paced"] > 0]
        common = [x for x in rows if x["f"] in frames]
        shift = frames[common[-1]["f"]][0] - common[-1]["paced"] if common else 0.0
        for x in rows:
            sw = x["swap_begin"] + shift if x["swap_begin"] > 0 else None
            frames.setdefault(x["f"], (x["paced"] + shift, sw))
    seq = sorted(frames.items())
    paced = [(q[1][0] - p_[1][0]) / 1000 for p_, q in zip(seq, seq[1:]) if q[0] == p_[0] + 1]
    swaps = [v[1] for _, v in seq if v[1]]
    swap = [(y - x) / 1000 for x, y in zip(swaps, swaps[1:])]
    vbl = [(y - x) / 1000 for x, y in zip(vb.ts, vb.ts[1:])]

    def dist(v):
        return {"n": len(v), "media": round(st.mean(v), 3), "desvio": round(st.pstdev(v), 3),
                "p1": round(pct(v, .01), 2), "p50": round(pct(v, .5), 2),
                "p99": round(pct(v, .99), 2), "max": round(max(v), 2)} if len(v) > 1 else None
    fills = [x["fill_ms"] for x in aud]
    A, B = aud[0], aud[-1]
    res = {
        "rotulo": a.label, "segundos": round(B["t"], 1),
        "vblank_do_jogo_ms": dist(paced), "ideal_ms": round(GUEST_MS, 3),
        "vblanks_fora_de_1ms": sum(abs(d - GUEST_MS) > 1 for d in paced),
        "vblanks_fora_de_4ms": sum(abs(d - GUEST_MS) > 4 for d in paced),
        "troca_de_imagem_ms": dist(swap), "vblank_do_monitor_ms": dist(vbl),
        "amostras_spu_por_vblank": round((B["spu"] - A["spu"]) / (B["frame"] - A["frame"]), 3),
        "esperado": round(44.1 * GUEST_MS, 3),
        "fila_audio_ms": {"min": min(fills), "mediana": st.median(fills), "max": max(fills)},
        "correcao_pct": [round(100 * min(x["correction"] for x in aud), 3),
                         round(100 * st.mean(x["correction"] for x in aud), 3),
                         round(100 * max(x["correction"] for x in aud), 3)],
        "underruns": B["underruns"] - A["underruns"],
        "descartes": B["overflow_drops"] - A["overflow_drops"],
        "trava_vblank": {k: locks[-1][k] for k in ("engaged", "period_ms", "last_phase_err_us", "nudges")},
    }
    (out / f"rhythm_{a.label}.json").write_text(json.dumps(
        dict(resumo=res, quadros=seq, audio=aud, travas=locks, vblanks=vb.ts)))
    print(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
