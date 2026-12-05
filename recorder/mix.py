"""Assemble one card's recorded lines into a clip, then save 3 noise levels.

    python3 recorder/mix.py <card_id> [--medium-snr 12] [--heavy-snr 3]
Reads  data/recorded/<card>/line<N>.wav (16 kHz mono, written by server.py), scenarios/cards.yaml,
       data/noise/manifest.json (only beds with approved: true; if none are approved yet, all beds are
       used and meta.json says noise_approved: false).
Writes data/clips/<card>/{quiet,medium,heavy}.wav + meta.json (speakers, timing, noise bed, SNR).

Noise level = SNR: how much louder the speech is than the noise, in dB. Higher = easier.
  quiet  = no noise at all (the control)
  medium = speech 12 dB louder than the noise (default)
  heavy  = speech 3 dB louder than the noise (default)
"""
import argparse, json, pathlib, random, subprocess, wave
import numpy as np, yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
SR, GAP, EDGE = 16000, 0.4, 0.6

def load(path):
    with wave.open(str(path)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768

def save(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(str(path), "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())

def trim(x, thresh=0.01):
    """Cut silence before/after the speaker so 'after' timing is real."""
    idx = np.where(np.abs(x) > thresh)[0]
    if not len(idx):
        return x
    a, b = max(0, idx[0] - int(0.1 * SR)), min(len(x), idx[-1] + int(0.15 * SR))
    return x[a:b]

def active_rms(x):
    frames = x[: len(x) // 400 * 400].reshape(-1, 400)
    r = np.sqrt((frames ** 2).mean(1))
    loud = r[r > max(r.max() * 0.1, 1e-4)]
    return float(np.sqrt((loud ** 2).mean())) if len(loud) else 1e-4

def noise_bed(n, seed):
    man = json.loads((ROOT / "data/noise/manifest.json").read_text())
    ok = [m for m in man if m.get("approved") is True]
    pool, approved = (ok, True) if ok else ([m for m in man if m.get("approved") is not False], False)
    if not pool:
        raise SystemExit("no noise beds: run recorder/noise_prep.py")
    rng = random.Random(seed)
    out, used = np.zeros(0, np.float32), []
    while len(out) < n:                       # stitch beds until long enough
        m = rng.choice(pool)
        out = np.concatenate([out, load(ROOT / "data/noise" / m["file"])]); used.append(m["file"])
    return out[:n], used, approved

def mix(card_id, medium_snr=12.0, heavy_snr=3.0):
    cards = {c["id"]: c for c in yaml.safe_load((ROOT / "scenarios/cards.yaml").read_text())["cards"]}
    card = cards[card_id]
    rec = ROOT / "data/recorded" / card_id
    takes = json.loads((rec / "takes.json").read_text())
    levels = json.loads((rec / "levels.json").read_text()) if (rec / "levels.json").exists() else {}
    placed, t_prev_start, t_prev_end = [], 0.0, EDGE - GAP
    for i, line in enumerate(card["lines"]):
        x = trim(load(rec / f"line{i}.wav"))
        gain_db = float(levels.get(str(i), 0))
        x = x * (0.1 / active_rms(x)) * 10 ** (gain_db / 20)  # same level, then this line's volume
        at = line.get("at", "after")
        start = t_prev_end + GAP if at == "after" else t_prev_start + float(at)
        placed.append((start, x, line["role"], takes[str(i)]["speaker"], gain_db))
        t_prev_start, t_prev_end = start, max(t_prev_end, start + len(x) / SR)
    total = int((t_prev_end + EDGE) * SR)
    speech = np.zeros(total, np.float32); customer = np.zeros(total, np.float32)
    for start, x, role, _, _ in placed:
        s = int(start * SR); speech[s: s + len(x)] += x
        if role == "customer":
            customer[s: s + len(x)] += x
    out = ROOT / "data/clips" / card_id
    out.mkdir(parents=True, exist_ok=True)
    noise, beds, approved = noise_bed(total, seed=card_id)
    s_rms, n_rms = active_rms(customer if customer.any() else speech), active_rms(noise)  # noise vs the CUSTOMER's voice
    levels = {"quiet": None, "medium": medium_snr, "heavy": heavy_snr}
    for name, snr in levels.items():
        y = speech if snr is None else speech + noise * (s_rms / n_rms) / (10 ** (snr / 20))
        save(out / f"{name}.wav", y / max(1.0, np.abs(y).max() / 0.95))
    meta = {"card": card_id, "family": card["family"], "venue": card["venue"],
            "snr_db": levels, "noise_beds": beds, "noise_approved": approved,
            "lines": [{"role": r, "speaker": spk, "volume_db": g, "start": round(st, 2), "end": round(st + len(x) / SR, 2)}
                      for st, x, r, spk, g in placed],
            "gold": card["gold"], "forbidden": card.get("forbidden", [])}
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    return meta

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("card")
    p.add_argument("--medium-snr", type=float, default=12.0); p.add_argument("--heavy-snr", type=float, default=3.0)
    a = p.parse_args()
    print(json.dumps(mix(a.card, a.medium_snr, a.heavy_snr), indent=1))
