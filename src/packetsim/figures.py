import csv
import random
from pathlib import Path

from .channel import NoisyChannel
from .checksums import CHECKSUMS
from .packet import HEADER
from .simulator import simulate
from .sweep import burst_sweep, collision_test
from .timing import measure_throughput

DISPLAY_NAMES = {
    "internet": "Internet checksum",
    "fletcher16": "Fletcher-16",
    "adler32": "Adler-32",
    "crc32": "CRC-32",
}

PACKET_SIZES = [64, 128, 256, 512, 1024, 1500]
BURST_LENGTHS = range(1, 65)

ERROR_TYPES = {
    ("Random bit flips", "BER 1e-2"): dict(bit_error_rate=1e-2),
    ("Byte swaps", "aligned 16-bit word swap"): dict(word_swaps=1),
    ("Byte swaps", "unaligned byte swap"): dict(byte_swaps=1),
}


def detection(packets: int, payload_size: int, seed: int) -> list[dict]:
    rows = []
    for (error_type, variant), settings in ERROR_TYPES.items():
        for key, c in CHECKSUMS.items():
            r = simulate(c, NoisyChannel(**settings, rng=random.Random(seed)), packets, payload_size, seed)
            rows.append(dict(method=DISPLAY_NAMES[key], error_type=error_type, variant=variant,
                             trials=r.corrupted, undetected=r.undetected))
    return rows


def by_burst(packets: int, payload_size: int, seed: int) -> list[dict]:
    rows = burst_sweep(CHECKSUMS.values(), BURST_LENGTHS, [payload_size], packets, seed)
    return [dict(method=DISPLAY_NAMES[r.result.checksum], burst_bits=r.burst_length,
                 trials=r.result.corrupted, undetected=r.result.undetected) for r in rows]


def by_size(samples: int, seed: int) -> list[dict]:
    rows = []
    for size in PACKET_SIZES:
        for key, c in CHECKSUMS.items():
            r = collision_test(c, size - HEADER.size, samples, seed)
            rows.append(dict(method=DISPLAY_NAMES[key], packet_bytes=size, trials=r.pairs, undetected=r.collisions))
    return rows


def timing(packets: int, payload_size: int, seed: int) -> list[dict]:
    rows = []
    for key, c in CHECKSUMS.items():
        t = measure_throughput(c, payload_size, packets, seed=seed)
        rows.append(dict(method=DISPLAY_NAMES[key], packet_bytes=payload_size + HEADER.size,
                         mb_per_s=round(t.mb_per_s, 3), ns_per_byte=round(t.ns_per_byte, 2)))
    return rows


def timing_by_size(packets: int, seed: int) -> list[dict]:
    rows = []
    for size in PACKET_SIZES:
        for key, c in CHECKSUMS.items():
            t = measure_throughput(c, size - HEADER.size, packets, seed=seed)
            rows.append(dict(method=DISPLAY_NAMES[key], packet_bytes=size,
                             mb_per_s=round(t.mb_per_s, 3), ns_per_byte=round(t.ns_per_byte, 2)))
    return rows


def write_csv(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def generate_all(outdir: str, packets: int = 10_000, payload_size: int = 64, seed: int = 0,
                 collision_samples: int = 200_000, timing_packets: int = 2_000) -> list[Path]:
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)

    def step(name, rows):
        write_csv(out / name, rows)
        print(f"wrote {out / name}", flush=True)
        return out / name

    print("running burst sweep (1-64 bits) ...", flush=True)
    bursts = by_burst(packets, payload_size, seed)
    paths = [step("by_burst.csv", bursts)]

    print("running error-type tests ...", flush=True)
    det = detection(packets, payload_size, seed)
    for method in DISPLAY_NAMES.values():  # pool the whole burst sweep into one row per method
        mine = [r for r in bursts if r["method"] == method]
        det.append(dict(method=method, error_type="Burst errors", variant="bursts of 1-64 bits (pooled)",
                        trials=sum(r["trials"] for r in mine), undetected=sum(r["undetected"] for r in mine)))
    paths.append(step("detection.csv", det))

    print(f"running collision test ({collision_samples} packets per size, takes a few minutes) ...", flush=True)
    paths.append(step("by_size.csv", by_size(collision_samples, seed)))

    print("timing checksums ...", flush=True)
    paths.append(step("timing.csv", timing(timing_packets, payload_size, seed)))
    print("timing checksums by packet size ...", flush=True)
    paths.append(step("timing_by_size.csv", timing_by_size(timing_packets, seed)))

    return paths
