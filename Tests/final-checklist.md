# Final execution checklist

Baseline: `3e-event-matrix(9).moz` (see manifest for SHA-256).

## Regression (647 tests)

- [x] Pilot 1
- [x] Pilot 2
- [x] Pilot 3
- [x] Pilot 4
- [x] Pilot 5
- [x] Pilot 6
- [x] Pilot 7
- [x] Pilot 8
- [x] Pilot 9
- [x] Pilot 10
- [x] Pilot 11
- [x] Pilot 12
- [x] Pilot 13
- [x] Pilot 14
- [x] Pilot 15
- [x] Pilot 16
- [x] Pilot 17
- [x] Pilot 18
- [x] Pilot 19
- [x] Pilot 20
- [x] Pilot 21
- [x] Pilot 22
- [x] Pilot 23
- [x] Pilot 24
- [x] Pilot 25
- [x] Pilot 26
- [x] Pilot 27
- [x] Pilot 28
- [x] Pilot 29
- [x] Pilot 30
- [x] Pilot 31
- [x] Pilot 32
- [x] Pilot 33
- [x] Pilot 34

## Mutations (expected failure)

- [x] swap-pop: FAIL 17
- [x] capture: FAIL 23
- [x] mapped-release: FAIL 32
- [x] filter-only-block: FAIL 615
- [x] filter-extra-thru: FAIL 620
- [x] pb-round: FAIL 46
- [x] range-lo: FAIL 73
- [x] range-hi: FAIL 76
- [x] range-minus: FAIL 79
- [x] thru-once: FAIL 154
- [x] last-slot: FAIL 158
- [x] global-filter: FAIL 159
- [x] zero-filter: FAIL 151

## External MIDI

- [x] All six scenarios, 50 steps (user-reported before final packaging).
- [x] Confirm deployed production code matches final baseline; rerun external tests if changed.

## Release

- [x] Record final results and baseline commit.
- [ ] Commit test source and report; tag release.
