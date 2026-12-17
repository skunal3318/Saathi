# Host builds of the navigation code, once per scalar type.
CXX      ?= g++
CXXFLAGS ?= -O2 -std=c++17 -Wall -Wextra -Wdouble-promotion -fno-exceptions -fno-rtti
LIB      := ../lib/saathi_nav
NAV      := $(LIB)/saathi_nav.cpp
HDR      := $(LIB)/saathi_nav.h $(LIB)/guide.h $(LIB)/floors.h $(LIB)/nav_core.h
BIN      := replay_nav_double replay_nav_float replay_guide_double replay_guide_float test_guide

all: $(BIN)

test: test_guide
	./test_guide

replay_nav_double: replay_nav.cpp $(NAV) $(HDR)
	$(CXX) $(CXXFLAGS) -DSAATHI_NAV_DOUBLE -I$(LIB) replay_nav.cpp $(NAV) -o $@

replay_nav_float: replay_nav.cpp $(NAV) $(HDR)
	$(CXX) $(CXXFLAGS) -I$(LIB) replay_nav.cpp $(NAV) -o $@

replay_guide_double: replay_guide.cpp $(NAV) $(HDR)
	$(CXX) $(CXXFLAGS) -DSAATHI_NAV_DOUBLE -I$(LIB) replay_guide.cpp $(NAV) -o $@

replay_guide_float: replay_guide.cpp $(NAV) $(HDR)
	$(CXX) $(CXXFLAGS) -I$(LIB) replay_guide.cpp $(NAV) -o $@

test_guide: test_guide.cpp $(NAV) $(HDR)
	$(CXX) $(CXXFLAGS) -I$(LIB) test_guide.cpp $(NAV) -o $@

clean:
	rm -f $(BIN)

.PHONY: all test clean
