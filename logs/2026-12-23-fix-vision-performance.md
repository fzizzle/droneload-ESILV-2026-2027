# fix/vision-performance

**Agent:** Codex and Claude Opus 5.6
**Status:** in progress

## Goal
Bound recording and video memory use and remove redundant vision work (#118).

## Steps
- 2026-12-23: Reproduced recording backlog, unnecessary annotation and decoded frame retention.
- 2026-12-23: Close Picamera2 on release and startup failure. Skip the RGB888 swap.

## Verification
- Before changes, benchmark found=57.6% unmatched=4.1%. Moderate shake raw=65.9% tracked=57.2%, tracked error 1.7 px.

## Next Steps
- Integrate the recording, camera, detection and analysis changes and verify results.
