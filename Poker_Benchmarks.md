# CardLab | Heads-up Hold’em benchmarks

Measured locally on December 20, 2026. The C++ benchmark measures cards dealt to showdown. The Node benchmark plays complete hands with betting, including hands ending in folds. Only the second number describes games played.

## Résumé bullets

- Built a multithreaded C++20 Hold’em simulator using bit masks and deterministic random streams, reaching 43.5 million showdowns/s on eight threads, a 5.18× speedup over one thread.
- Trained a NumPy logistic regression model on 113,668 simulated betting decisions, reducing Brier score by 12.8% versus a constant fold rate across 59,790 decisions from a held-out bot setting.
- Built a browser-based heads-up poker table with Monte Carlo equity estimates and exact river enumeration. Validated 10,000 seven-card scores against an independent Python evaluator and simulated 1 million complete hands in 2.93 seconds in Node.js.

## Native performance

Local Apple ARM64, Darwin 24.6.0, Apple Clang 17.0.0, C++20, O3. Each row uses the median wall time of five repeats of the same 10 million deals after warmup. The benchmark rotates worker order and includes thread startup, nine unique card draws, two hand evaluations and a comparison. It excludes betting, model inference, networking and rendering. Speedup divides single-thread time by parallel time. Efficiency divides speedup by worker count.

| Workers | Seconds | Million showdowns/s | Speedup | Efficiency |
| --- | ---: | ---: | ---: | ---: |
| 1 | 1.1915 | 8.39 | 1.00× | 100% |
| 2 | 0.6074 | 16.46 | 1.96× | 98.1% |
| 4 | 0.3168 | 31.56 | 3.76× | 94.0% |
| 8 | 0.2298 | 43.51 | 5.18× | 64.8% |

Every run produced 4,799,238 first-seat wins, 407,536 ties and 4,793,226 losses. Each of 1,000 blocks uses seed 91827 plus the block index. This keeps the workload identical across worker counts on the tested toolchain. Four threads delivered the best efficiency among configurations above two workers. Eight achieved peak throughput. Raw runs appear in scaling.csv.

## Cost of approximating river equity

Across 10,000 fresh random river states, exact C++ enumeration of all 990 legal opposing pairs took 19.29 µs at the median and 24.54 µs at p95. The opponent range is uniform. The pot contains 90 chips including the bet, calling costs 30, and ties split the pot. A call breaks even at 25% equity. Regret is the average exact payoff lost by picking the wrong action, counting zero for correct choices.

| Samples per state | Mean time | Mean absolute equity error | Call/fold disagreements | Mean regret in chips |
| --- | ---: | ---: | ---: | ---: |
| 64 | 3.02 µs | 3.68 percentage points | 454 | 0.1582 |
| 256 | 12.05 µs | 1.85 percentage points | 235 | 0.0374 |
| 1,024 | 49.12 µs | 0.93 percentage points | 133 | 0.0116 |

Sampling with replacement can revisit a holding. On the river, enumerating the finite range removes sampling error at a practical cost. The MC times include error accounting and are means, while exact times are quantiles. See equity.txt. These native latencies do not describe the browser.

## Full games and verification

Node 26.13.1 ran the browser game logic with two stochastic bots, rotating blinds and fresh 100-chip stacks. Seed 659 generated 1,000,000 hands with 5,311,866 actions, 465,235 showdowns and 534,765 folds. After 20,000 warmup hands, five repeats took 2.84 to 3.38 seconds with a median of 2.927 seconds, or 341,699 hands/s. The timed path excludes UI, equity display and fold forecasts. See hands.json. Repeats are timing measurements on identical deals.

The separate game checks cover legal raises, all-ins, ties, checks, folds and randomized betting. All 10,000 sampled JavaScript seven-card scores matched the Python maximum over 21 five-card subsets. The existing 19 Python tests also passed.

## Opponent model

The model predicts a fold facing a voluntary bet or raise. Inputs include call price relative to pot, street, board pairing and suits, action count and pot size. The bot uses a hand-strength heuristic. Its hidden cards are excluded from the predictor. The browser previews the model for the selected bet size. Equity independently assumes a uniform opponent range, so the displayed call EV ignores betting information and assumes no more wagers.

Each setting used 60,000 independent deals with exploratory bet sizes. Training used style offsets −0.12 and +0.12 with separate seeds 731 and 732. Testing used +0.025 and seed 927. This tests interpolation within one synthetic bot family. Decisions within one hand may be correlated. No human player data or real-world profit claims are involved.

| Predictor | Brier score | Log loss |
| --- | ---: | ---: |
| Training fold rate | 0.21859 | 0.62895 |
| Logistic regression | 0.19068 | 0.55940 |

Brier score is the mean squared difference between the forecast probability and the actual fold indicator. The relative reduction is 12.77%. See fold.txt. The NumPy model uses 12 regularized Newton updates. It does not determine optimal bet sizes.

## Reproduce from the source archive

Open CardLab.html directly and choose Hold’em. For development, use Make, C++20, Node.js and Python with NumPy. Run from the extracted folder. The benchmark commands regenerate the result files.

```sh
make test
node backend/check_poker.cjs
make poker-bench
node backend/sim.cjs > hands.json
node backend/sim.cjs data
python3 backend/fold.py > fold.txt
python3 backend/build_offline.py
```

Use the same Python environment for NumPy and the offline build. On the measured Mac this was /opt/homebrew/bin/python3. Timings vary with hardware and load.

## PyTorch update · December 21, 2026

The current demo uses a PyTorch model for fold forecasts. The original logistic regression remains the comparison. I trained a fully connected network with eight public inputs, hidden layers of 32 and 16 ReLU units, and one output. The sigmoid converts that output to a fold probability. Training used binary cross-entropy with logits, AdamW, 20 epochs and seed 42. The browser runs the exported weights in JavaScript. All 120 reference predictions agreed to within 0.000001 in absolute probability.

The same 113,668 decisions trained both models. On the same 59,790 test cases, the neural network scored 0.190623 Brier and 0.558929 log loss. Logistic regression scored 0.190681 and 0.559403. The difference is small and has no established statistical significance. Both beat the constant baseline of 0.218589 Brier. This comparison reuses the earlier evaluation set.

In the example where the small blind completes and the big blind considers raising to 4, the original predictor estimated 30.7% folds and the neural model estimates 25.5%. The 54.2% equity in that screenshot came from (1,041 wins + 43 split-pot equivalents) / 2,000 deals. Changes to the fold predictor leave that calculation alone.

### Reproduce the neural experiment

Use Python 3.12 with the versions in requirements-poker.txt. Run make test to build the native library before generating the offline page.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-poker.txt
make test
node backend/sim.cjs data
.venv/bin/python backend/train_fold.py
node backend/check_poker.cjs
.venv/bin/python backend/build_offline.py
.venv/bin/python backend/publish_static.py
```

The earlier performance measurements describe the underlying simulators. They exclude neural inference.
