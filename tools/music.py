"""Music: note names -> PSG periods. Each track is a bass line (one note per
two steps) and a lead line (one note per step, "-" = rest); 64 steps loop.
"""

# ===================================================================== music
NOTE = {'C':0,'C#':1,'D':2,'D#':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'A':9,'A#':10,'B':11}
def period(n):
    if n == '-': return 0
    name, o = n[:-1], int(n[-1])
    f = 440 * 2 ** ((12 * (o + 1) + NOTE[name] - 69) / 12)
    return min(1023, round(3579545 / (32 * f)))
def track(bass, lead):
    b = bass.split(); l = lead.split()
    assert len(b) * 2 == len(l), (len(b), len(l))
    return [period(n) for n in b for _ in (0, 1)], [period(n) for n in l]
EXPLORE = track(
    'A2 A2 E3 A2 C3 A2 G2 A2 F2 F2 C3 F2 A2 F2 E2 F2 D2 D2 A2 D2 F2 D2 C3 D2 E2 E2 B2 E2 G#2 E2 B2 E2',
    'A4 - C5 - E5 - D5 - C5 - B4 - A4 - - - F4 - A4 - C5 - B4 - A4 - G4 - F4 - - - '
    'D4 - F4 - A4 - G4 - F4 - E4 - D4 - - - E4 - G#4 - B4 - D5 - C5 - B4 - G#4 - - -')
BOSS = track(
    'E2 E3 E2 E3 E2 E3 G2 A2 E2 E3 E2 E3 E2 E3 D3 C3 C2 C3 C2 C3 D2 D3 D2 D3 E2 E3 E2 E3 B2 B2 D#3 D#3',
    'E5 - E5 D5 E5 - G5 - E5 - B4 - E5 - D5 C5 E5 - E5 D5 E5 - A5 - G5 - F#5 - E5 - D#5 - '
    'C5 - C5 B4 C5 - E5 - D5 - D5 C5 D5 - F#5 - E5 - E5 D#5 E5 - G5 - F#5 - - - D#5 - - -')

