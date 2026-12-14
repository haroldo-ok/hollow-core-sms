"""Palettes (SMS colours are 2 bits per channel: rgb(r, g, b) with 0..3).
"""
import os, sys

def rgb(r, g, b): return r | (g << 2) | (b << 4)
# BG palette (shared by every zone)
BG_PAL = [rgb(0,0,0), rgb(3,3,3), rgb(1,1,1), rgb(2,2,2),     # 0 black 1 white 2 dkgray 3 gray
          rgb(1,0,0), rgb(2,1,0), rgb(3,2,1), rgb(0,1,0),     # 4 dkred 5 brown 6 tan 7 dkgreen
          rgb(1,2,0), rgb(0,0,1), rgb(1,1,2), rgb(2,3,3),     # 8 green 9 navy 10 blue 11 cyan
          rgb(1,0,1), rgb(2,1,3), rgb(3,1,0), rgb(3,3,0)]     # 12 purple 13 violet 14 lava 15 yellow
SPR_PAL = [rgb(0,0,0), rgb(3,3,3), rgb(0,1,1), rgb(0,2,2), rgb(1,3,3), rgb(3,3,0),
           rgb(3,0,0), rgb(2,0,0), rgb(2,0,2), rgb(3,1,3), rgb(0,2,0), rgb(2,3,0),
           rgb(3,2,0), rgb(1,1,1), rgb(0,0,0), rgb(2,2,2)]

