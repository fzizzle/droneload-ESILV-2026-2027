# fix/vision-performance

**Agent:** Codex and Claude Opus 5.6
**Status:** in progress

## Goal
Bound recording and video memory use and remove redundant vision work (#118).

## Steps
- 2026-12-23: Reproduced recording backlog, unnecessary annotation and decoded frame retention.

## Verification
- Before changes, benchmark found=57.6% unmatched=4.1%.

## Next Steps
- Integrate the recording, camera, detection and analysis changes and verify results.
