# CardLab

[Play the live demo](https://shishirlohar.com/cardlab/#poker)

Play single-deck blackjack locally, compare the exact solver with a trained neural estimate, play heads-up Hold’em against a bot, or vary a river range. Open CardLab.html directly to play offline. See [poker benchmarks](Poker_Benchmarks.md) for results and reproduction steps. One shared local table, virtual chips only.

## Source layout

- Python and PyTorch train the fold predictor in `backend/train_fold.py`.
- C++20 evaluates hands and benchmarks parallel showdowns in `native/`.
- JavaScript runs the interactive table and uses the exported network weights.
- `CardLab.html` and `site/cardlab/` are generated distributions. Edit the sources in `backend/` and rebuild with the commands in the benchmark report.

## Quick start

From this folder on macOS or Linux with Make, C++20 and Python 3.11 or newer, run these commands.

```sh
make test
make bench
make web
```

Open http://127.0.0.1:8765 and stop with Ctrl+C. For a terminal game use `make play`. The native library builds from source. A Python interpreter with NumPy enables the included neural checkpoint. On the original Mac use `make web PYTHON=/opt/homebrew/bin/python3`. Other systems can install NumPy in a virtual environment. The exact advisor works independently.

## Learn the engine

1. Start in native/cardlab.cpp with Hand and payoff. Trace a soft ace through add and total.
2. Read Solver::actions. A negative peek excludes some hole cards. For rank r with count c, E eligible hidden cards, and n unseen cards, the next draw has probability c times (E minus the eligibility indicator for r) divided by E times (n minus 1). The solver averages before optimizing so the player never gets to see the hidden card. Dealer stands on soft 17. Values are per original chip and exclude splits, insurance and surrender.
3. Follow the worker loop. Each index starts at a fixed counter offset. Worker-local integer sums make results repeatable across thread counts. Simulation compares stand, one hit then mandatory stand, and double. The exact hit value allows further optimal hits. Use app.native.advise only on live Table.view() snapshots.
4. In native/poker.hpp each bit denotes one card. The scorer compares seven cards directly. The Python reference takes the best of 21 subsets. The river calculation assumes a call closes action and no rake. In the web example the weight slider selects a mixture of two exact holdings.
5. Python handles gameplay, feature construction and model training. The ctypes wrapper calls a C ABI. Standard C++ threads avoid a separate OpenMP runtime.

## Experiments

Run `python3 backend/train.py` with NumPy to reproduce the MLP. The included samples.npz contains 10,000 independently seeded shoes, one decision each after zero to four stand-only rounds. The last 2,000 are held out by shoe, though equivalent states can recur. Rebuild labels by moving samples.npz aside. Input includes total, softness, upcard and unseen counts. One 64-unit ReLU layer predicts three action values with Adam and squared error. Regret is the exact best payoff minus the exact payoff of the predicted choice. No whole-game profitability is inferred. See training.txt.

With PyTorch and NumPy installed, `python3 backend/train.py attention` trains the optional two-layer encoder on observed ranks and role tokens, using the same targets and split. This experiment has not been run here. The browser uses only the MLP checkpoint.

See benchmark.txt for local measurements. Each function has one warmup. The fixed river is As Ah on Kc 7d 4h 2s 9c, facing 30 into 90. The benchmark includes Python call overhead and compares different algorithms. The exact hand is Ts 6s against Td after a negative peek. Timings exclude HTTP and rendering. Simulation rates use the median of five batches of five million trials per worker configuration, including worker creation. These are short continuations, not complete games or training steps.

## Remaining work

Add broader state distributions and held-out policy tests, profile SIMD and GPU options, validate attention and self-play, and evaluate opponents from other bot families. The local HTTP prototype has no authentication or per-user isolation. Replace it before deployment. Leave mathematical animations until after both engines, evaluation and deployment.

## Poker neural forecast

Open CardLab.html and choose Hold’em. Expand the two explanations to see how cards and bet sizes feed different estimates. See Poker_Benchmarks.md for the PyTorch comparison and commands. The standalone page embeds the weights. The site/cardlab folder contains the same demo with separate scripts and styles for the portfolio.
