# Lines of code (signal_iq/, measured)

Counted by `bench.py --sections loc`: physical lines in `.py`, `.ts`, `.tsx`, `.ino` files under `signal_iq/`,
excluding `venv/`, `node_modules/`, `skills/`, `__pycache__/`. "Non-blank" drops empty lines but keeps comments
and docstrings (no comment stripping). `essentials/` and `signal_iq.zip` (older snapshots outside `signal_iq/`) are not counted.

| Package / folder | Language | Files | Lines | Non-blank lines |
|---|---|---:|---:|---:|
| (package root) | Python | 8 | 923 | 770 |
| api | Python | 3 | 687 | 551 |
| controller | Python | 5 | 830 | 698 |
| detection | Python | 4 | 474 | 396 |
| edge | Python | 4 | 514 | 430 |
| firmware/signal_controller | Arduino C++ (.ino) | 1 | 160 | 142 |
| frontend/src | TypeScript | 5 | 126 | 111 |
| frontend/src | TypeScript/TSX | 10 | 783 | 699 |
| outputs | Python | 3 | 180 | 141 |
| rl | Python | 9 | 759 | 628 |
| simulation | Python | 2 | 601 | 511 |
| sumo | Python | 3 | 332 | 283 |
| test_img | Python | 1 | 38 | 32 |
| tests | Python | 6 | 303 | 231 |
| tools | Python | 2 | 73 | 55 |
| utils | Python | 2 | 326 | 283 |

## Totals by language

| Language | Files | Lines | Non-blank lines |
|---|---:|---:|---:|
| Arduino C++ (.ino) | 1 | 160 | 142 |
| Python | 52 | 6040 | 5009 |
| TypeScript | 5 | 126 | 111 |
| TypeScript/TSX | 10 | 783 | 699 |

Python non-blank lines outside `tests/`: 4778; inside `tests/`: 231.
