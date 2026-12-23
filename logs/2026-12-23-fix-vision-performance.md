# fix/vision-performance

**Agent:** Codex and Claude Opus 5.6
**Status:** in progress

## Goal
Bound recording and video memory use and remove redundant vision work (#118).

## Steps
- 2026-12-23: Reproduced recording backlog, unnecessary annotation and decoded frame retention.
- 2026-12-23: Close Picamera2 on release and startup failure. Skip the RGB888 swap.
- 2026-12-23: Queue live video writes, cap repeats, skip unused overlays and flush CSV rows once per frame.
- In a synthetic 2,000-frame live run, marker size calls fell from 4,000 to 2,000. Only the five debug images were drawn.
- 2026-12-23: Count then stream input, process all shake levels per frame and reuse grids and steady references.

## Verification
- Before and after, benchmark found=57.6% unmatched=4.1%. Moderate shake raw=65.9% tracked=57.2%, tracked error 1.7 px.
- `./scripts/check.sh` passed. A 300-frame 720p mild shake export used 152 MiB peak RSS, down from 913 MiB, with identical MP4 bytes.
- Live recording queues 15 frames and caps repeats at 10. Slow and stuck encoders were simulated.

## Next Steps
- Verify colour order (#58), release and reopen, and recording throughput on the Pi. No hardware tested.
