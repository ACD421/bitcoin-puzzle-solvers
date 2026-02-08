# Bitcoin Puzzle Solvers

**Author:** Andrew Dorman ([Hollow Point Labs](https://github.com/ACD421))

Various approaches to the Bitcoin challenge puzzles -- a collection of solvers exploring different cryptanalytic strategies against known Bitcoin puzzle addresses.

## Solvers

| File | Puzzle | Approach |
|------|--------|----------|
| `pollard_rho_puzzle160.py` | #160 | Pollard's Rho algorithm on secp256k1. Classic ECDLP collision search. |
| `bitcoin_sat_encoder.py` | General | Full Bitcoin private key to Hash160 SAT encoding. Complete 256-bit ECC + SHA-256 + RIPEMD-160. |
| `puzzle71_exhaustive.py` | #71+ | Group theory multi-target GA. Treats all targets as one group with mathematical centroid, resonance extraction, mixed compressed/uncompressed keys. |
| `puzzle140_solver.py` | #140 | Kangaroo edition: 3 kangaroo algorithms (steady, jumper, ranger) + Pollard Rho + brute force. |
| `puzzle_solver.py` | General | Mathematical Hash160 adaptive GA. Discovers unique mathematical patterns in puzzle target addresses. Adaptive hex learning + mathematical constant relationships. |
| `puzzle135_hybrid_ai.py` | #135 | Ultimate hybrid cryptanalytic AI. Neural network + coincurve, targeting known public key in defined range. |
| `puzzle160_16fold_attack.py` | #160 | Direct secp256k1 implementation with 16-fold partitioned search space. |
| `puzzle160_crt_solver.py` | #160 | CRT (Chinese Remainder Theorem) based solver. Pattern: key = 2^159 + offset where offset satisfies remainder conditions. |
| `puzzle160_signature_search.py` | #160 | Signature-based search targeting known public key x-coordinate on secp256k1. |

## Dependencies

```bash
pip install gmpy2 coincurve tqdm
# For AI solver:
pip install tensorflow numpy
```

## License

MIT License. See [LICENSE](LICENSE) for details.
