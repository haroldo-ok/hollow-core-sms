#!/usr/bin/env python3
"""check_tempo.py psglog [steps-per-note ...] - verify the music never drifts.

Reads an smstest `psglog` (lines: "<frame> <byte hex>") and finds every bass
note (a channel-0 tone latch, bytes 0x80-0x8F). With an interrupt-driven
player they must land exactly N frames apart (8 explore / 6 boss), however
slow the game's own frames were. Exit status 1 if any gap is irregular.
"""
import sys
fn, want = sys.argv[1], [int(a) for a in sys.argv[2:]] or [8]
frames = [int(l.split()[0]) for l in open(fn) if l.strip() and 0x80 <= int(l.split()[1], 16) <= 0x8F]
gaps = [b - a for a, b in zip(frames, frames[1:])]
bad = [g for g in gaps if g not in want]
print(f'{fn}: {len(frames)} bass notes, frames {frames[0]}..{frames[-1]}, gaps {sorted(set(gaps))}'
      f' -> {"EXACT" if not bad else "IRREGULAR"}')
sys.exit(1 if bad else 0)
