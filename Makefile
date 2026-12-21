CXXFLAGS = -std=c++20 -O3 -Wall -Wextra -pthread -fPIC
PYTHON ?= python3

backend/app/libcardlab.so: native/cardlab.cpp native/poker.hpp
	$(CXX) $(CXXFLAGS) -shared $< -o $@

test: backend/app/libcardlab.so
	cd backend && $(PYTHON) -m unittest discover -s tests

bench: backend/app/libcardlab.so
	$(PYTHON) backend/benchmark.py

play: backend/app/libcardlab.so
	$(PYTHON) backend/demo.py

web: backend/app/libcardlab.so
	$(PYTHON) backend/web.py

poker-bench:
	$(CXX) $(CXXFLAGS) native/poker_bench.cpp -o /tmp/cardlab-poker-bench
	/tmp/cardlab-poker-bench > scaling.csv 2> equity.txt
