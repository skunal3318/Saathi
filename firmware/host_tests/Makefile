# Laptop tests for the firmware logic that needs no hardware.
#
#   make            alarm, gesture and button logic
#   make screens    draw every OLED screen (needs one `pio run -e wearable`
#                   first, which downloads the Adafruit GFX library)
CXX ?= g++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra
GFX := ../.pio/libdeps/wearable/Adafruit GFX Library/src
OUT ?= screens

test: test_logic
	./test_logic

test_logic: test_logic.cpp ../lib/saathi_logic/src/mandown.h ../lib/saathi_logic/src/inputs.h
	$(CXX) $(CXXFLAGS) -o $@ $<

screens: render_screens
	mkdir -p $(OUT)
	./render_screens $(OUT)

render_screens: render_screens.cpp ../src/screens.h ../lib/saathi_nav/nav_core.h ../lib/saathi_nav/guide.h
	$(CXX) $(CXXFLAGS) -w -DARDUINO=200 -Iarduino_shim -I"$(GFX)" -I../src \
	    -I../lib/saathi_logic/src -I../lib/saathi_nav \
	    render_screens.cpp "$(GFX)/Adafruit_GFX.cpp" ../lib/saathi_nav/saathi_nav.cpp -o $@

clean:
	rm -rf test_logic render_screens screens

.PHONY: test screens clean
