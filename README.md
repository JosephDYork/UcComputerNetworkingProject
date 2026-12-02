# UcComputerNetworkingProject
## Packet checksum simulator

Builds random packets (a 10-byte header + a payload + a checksum)
1. Sends them through a noisy channel that corrupts them
2. Counts how many corrupted packets each checksum fails to catch. 
3. Covers the Internet Checksum, Fletcher-16, Adler-32 and CRC-32.

### For running the figures

1. uv run packetsim --figures results -n 20000   # regenerate the data
2. uv run --group plots python make_figures.py   # draw figures/fig1-fig5

### Options
| Option | Meaning |
|---|---|
| `-n`, `--packets` | packets per run (random samples for `--collisions`) |
| `-s`, `--payload-size` | payload size(s) in bytes, comma separated |
| `-b`, `--ber` | probability that each bit flips |
| `--burst L` | one burst of L bits per packet: first and last bits flipped, bits in between random |
| `--swap N` | swap N random pairs of 16-bit-aligned words per packet |
| `--byte-swap N` | swap N random pairs of single bytes at any position (unaligned) |
| `--sweep-burst [MIN-MAX]` | run every burst length in the range |
| `--collisions` | count packets that share a checksum value and report effective bits |
| `--timing` | time each checksum and report ns/byte and MB/s (best of 3 runs) |
| `--figures DIR` | write `detection.csv`, `by_size.csv`, `by_burst.csv`, `timing.csv` and `timing_by_size.csv` into DIR |
| `-c`, `--checksum` | `internet`, `fletcher16`, `adler32` or `crc32`; repeatable |
| `--seed` | random seed, so runs are repeatable |
| `--csv PATH` | also write the results to a CSV file |
