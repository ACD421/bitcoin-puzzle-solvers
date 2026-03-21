<div align="center">

# Bitcoin Puzzle Solvers

### Challenge Puzzle Analysis

**Pollard Rho | SAT encoding | Kangaroo | Genetic algorithms | Neural approaches**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

</div>

## Overview

Collection of solvers for the [Bitcoin Puzzle Transaction](https://privatekeys.pw/puzzles/bitcoin-puzzle-tx) challenge -- a series of increasingly difficult ECDLP instances on secp256k1 with real BTC rewards.

## Approaches

| Method | Type | Complexity |
|--------|------|-----------|
| **Pollard Rho** | Probabilistic | O(sqrt(n)) |
| **Kangaroo** | Probabilistic (bounded) | O(sqrt(range)) |
| **SAT Encoding** | Deterministic | Exponential (NP) |
| **Genetic Algorithm** | Heuristic | Variable |
| **Neural** | Learned heuristic | Variable |

## Structure

Each solver is self-contained with its own benchmarks and analysis of effectiveness on different puzzle difficulty levels.

## Related

- [secp256k1-geometric-analysis](https://github.com/ACD421/secp256k1-geometric-analysis) -- Curve structure analysis
- [secp256k1-ga-variants](https://github.com/ACD421/secp256k1-ga-variants) -- GA iteration history

## Author

**Andrew C. Dorman** -- [Hollow Point Labs](https://github.com/ACD421)

## License

MIT
