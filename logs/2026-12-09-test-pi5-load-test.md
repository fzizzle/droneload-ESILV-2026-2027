# test/pi5-load-test

**Agent:** Claude Code (Claude Opus 5.5)
**Status:** ready for review

## Goal
Check that the Pi 5 holds full speed through a 15-minute run of detection, the length of a contest run.

## Steps
- 2026-12-08: Pi 5 4 GB with the official Active Cooler, official PSU, open air at room temperature, `main` at e6889ce. Loop for 900 s: decode `fdcl-gwu/test_video.mp4`, resize to 1280×720, `find_markers` with `DICT_ARUCO_ORIGINAL`; telemetry every 10 s.
- Result: `get_throttled` 0x0 throughout and the ARM clock held at 2,400 MHz. 52.7 °C at the start, levelling at 65–67.5 °C after about 5 minutes; 56.5 °C one minute after.
- 30.7 fps mean (29.5–31.8), flat: 30.6 in the first 3 minutes, 30.8 in the last 3. Detection 21.7 ms per frame, CPU 80% of 4 cores.
- Fan 2,830 rpm at idle, 5,375 rpm mean, 6,685 rpm peak, so never at full speed.

## Verification
- `./scripts/check.sh` passes on the Pi. The loop was a throwaway script in the Pi's `/tmp`, not committed. Nothing was run on the PC.

## Next Steps
- Repeat with both cameras and `--record` once they arrive (#65), and from the LiPo through the drone's regulator (team#47).
- Not tested: enclosure, sun or a hot hall.
