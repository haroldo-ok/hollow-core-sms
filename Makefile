# Hollow Core - build with `make`, test with `make test`.
DEVKIT  ?= $(HOME)/.devkitsms
PROG    := hollowcore
CC      := sdcc
CFLAGS  := -mz80 -I$(DEVKIT)/include --peep-file $(DEVKIT)/include/peep-rules.txt -Isrc --max-allocs-per-node 5000
LDFLAGS := -mz80 --no-std-crt0 --data-loc 0xC000 -Wl-b_BANK2=0x28000 -Wl-b_BANK3=0x38000 \
           -Wl-b_BANK4=0x48000 -Wl-b_BANK5=0x58000

# engine modules (fixed ROM) + generated tables; bank files are linked last
ENGINE  := main world player weapons enemies render screens sound
OBJS    := $(addsuffix .rel,$(ENGINE)) fixed.rel content.rel
BANKS   := 2 3 4 5
BANKOBJ := $(foreach b,$(BANKS),bank$(b).rel)
GEN     := src/gen.h src/fixed.c $(foreach b,$(BANKS),src/bank$(b).c)
HEADERS := src/game.h src/config.h src/gen.h src/content.h

all: $(PROG).sms

# tools/gen.py regenerates every file in src/ that says "generated" at the top
GENERATED := $(GEN) src/content.h src/content.c
$(GENERATED) &: $(wildcard tools/*.py)
	python3 tools/gen.py

%.rel: src/%.c $(HEADERS)
	$(CC) $(CFLAGS) -c $< -o $@
bank%.rel: src/bank%.c src/gen.h
	$(CC) -mz80 --constseg BANK$* -Isrc -c $< -o $@

.PHONY: $(PROG).ihx
$(PROG).ihx: $(OBJS) $(BANKOBJ)
	$(CC) -o $@ $(LDFLAGS) $(DEVKIT)/lib/crt0_sms.rel $(OBJS) $(DEVKIT)/lib/SMSlib.lib $(BANKOBJ)

$(PROG).sms: $(PROG).ihx
	ihx2sms $< $@

# quick art iteration: regenerate without the ~60 s world check
fast:
	python3 tools/gen.py --fast
	$(MAKE)

preview:
	python3 tools/gen.py --fast --preview
	@echo "wrote /tmp/world_upper.png and /tmp/world_lower.png"

test: $(PROG).sms
	python3 tests/make_playtest.py
	python3 tests/make_scroll_tour.py
	@mkdir -p shots
	smstest $(PROG).sms tests/playtest.txt
	rm -f /tmp/sc_*.bin
	smstest $(PROG).sms tests/scroll_tour.txt > /dev/null
	python3 tools/check_scroll.py /tmp/sc_0.bin $(PROG).noi /tmp/sc_*.bin
	smstest $(PROG).sms tests/music_tempo.txt > /dev/null
	python3 tools/check_tempo.py /tmp/psg.log 8
	python3 tools/check_tempo.py /tmp/psg_boss.log 6

clean:
	rm -f *.rel *.ihx *.sym *.lst *.map *.noi *.lk *.asm *.rst $(PROG).sms
.PHONY: all clean fast preview test
