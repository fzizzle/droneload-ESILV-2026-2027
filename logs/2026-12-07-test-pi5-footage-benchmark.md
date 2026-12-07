# test/pi5-footage-benchmark

**Agent:** Claude Code (Claude Opus 5.5)
**Status:** ready for review

## Goal
First Raspberry Pi 5 results for #65 from recorded footage: detection quality, speed and memory. No camera yet.

## Steps
- 2026-12-07: Pi 5 4 GB, Raspberry Pi OS Lite 64-bit (trixie, 2026-12-05), official PSU, `main` at e720dcf, OpenCV 4.10.0 on 4 threads. Lite also needs `apt install libgl1 libglib2.0-0t64`.
- Benchmark `found=57.6% unmatched=4.1%`, the PC baseline exactly; `--track` `found=54.8% unmatched=0.8%`.
- Detection only, mean and p95: 800×600 16.4 and 21.0 ms (61 fps); 720p (resized fdcl-gwu) 21.7 and 26.4 ms (46 fps); 1080p 45.3 and 53.2 ms (22 fps). Full `droneload.vision` on the 1080p video: 821 frames in 44.2 s with start-up (about 19 fps).
- RAM: peak 101 MiB (benchmark) to 212 MiB (1080p pipeline). Free memory never below 3,589 of 4,048 MiB, no swap, no major faults. PSI is off in this kernel. 49–62 °C, never throttled; on PC USB power it read under-voltage (0x50005), so time only on the PSU.

## Verification
- `./scripts/check.sh` passes on the Pi. Timing and memory came from throwaway scripts in the Pi's `/tmp`. Nothing was run on the PC.

## Next Steps
- #65 still needs a live 720p camera with and without `--record`, and current draw with both cameras.
