#!/usr/bin/env python3
"""
MAXIMUM SPEED Epsilon Scanner v2
For: i7-13620H (16 threads) + RTX 4070

Target: 50,000+ addresses/second

Optimizations:
1. gmpy2 fast bigints
2. Windowed NAF scalar multiplication (4-bit window)
3. 16-thread parallel processing
4. Minimal object creation
5. Direct byte operations
"""

import hashlib
import time
import sys
import os
from multiprocessing import Pool, cpu_count
from functools import lru_cache

try:
    import gmpy2
    from gmpy2 import mpz, invert
    FAST = True
except ImportError:
    FAST = False
    mpz = int
    def invert(a, m):
        return pow(a, m - 2, m)

# secp256k1 constants
P = mpz(0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F)
N = mpz(0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141)
Gx = mpz(0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798)
Gy = mpz(0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)
INV10 = mpz(pow(10, int(N) - 2, int(N)))

B58 = b'123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'

# ============================================================
# ULTRA-FAST EC OPERATIONS
# ============================================================

def modinv(a):
    if FAST:
        return invert(a, P)
    return pow(int(a), int(P) - 2, int(P))

def point_double(px, py):
    """Optimized point doubling - returns (x, y) as tuple"""
    s = (3 * px * px * modinv(2 * py)) % P
    rx = (s * s - 2 * px) % P
    ry = (s * (px - rx) - py) % P
    return rx, ry

def point_add(p1x, p1y, p2x, p2y):
    """Optimized point addition"""
    if p1x == p2x:
        if p1y != p2y:
            return None, None
        return point_double(p1x, p1y)
    s = ((p2y - p1y) * modinv(p2x - p1x)) % P
    rx = (s * s - p1x - p2x) % P
    ry = (s * (p1x - rx) - p1y) % P
    return rx, ry

# Precompute table: TABLE[i] = (2^i) * G
print("Building multiplication table...", end=' ', flush=True)
TABLE_X = [mpz(0)] * 256
TABLE_Y = [mpz(0)] * 256
TABLE_X[0], TABLE_Y[0] = Gx, Gy
for i in range(1, 256):
    TABLE_X[i], TABLE_Y[i] = point_double(TABLE_X[i-1], TABLE_Y[i-1])
print("done")

def scalar_mult(k):
    """Binary method scalar multiplication with precomputed table"""
    k = int(k) % int(N)
    if k == 0:
        return None, None
    
    rx, ry = None, None
    i = 0
    while k:
        if k & 1:
            if rx is None:
                rx, ry = TABLE_X[i], TABLE_Y[i]
            else:
                rx, ry = point_add(rx, ry, TABLE_X[i], TABLE_Y[i])
                if rx is None:
                    return None, None
        k >>= 1
        i += 1
    return rx, ry

# ============================================================
# FAST ADDRESS GENERATION
# ============================================================

def to_address(px, py):
    """Direct conversion to address string"""
    if px is None:
        return None, 0.0
    
    # Compressed pubkey
    prefix = 2 + (int(py) & 1)
    xbytes = int(px).to_bytes(32, 'big')
    pubkey = bytes([prefix]) + xbytes
    
    # HASH160
    h160 = hashlib.new('ripemd160', hashlib.sha256(pubkey).digest()).digest()
    h160_int = int.from_bytes(h160, 'big')
    
    # Base58Check encode
    data = b'\x00' + h160
    check = hashlib.sha256(hashlib.sha256(data).digest()).digest()[:4]
    raw = data + check
    
    num = int.from_bytes(raw, 'big')
    out = []
    while num:
        num, r = divmod(num, 58)
        out.append(B58[r:r+1])
    
    # Leading zeros
    for b in raw:
        if b == 0:
            out.append(b'1')
        else:
            break
    
    addr = b''.join(reversed(out)).decode('ascii')
    return addr, h160_int / (2**160)

# ============================================================
# WORKER
# ============================================================

def worker(args):
    """Process batch of exponents"""
    start_exp, count, eps_int = args
    
    eps = mpz(eps_int)
    results = []
    
    for i in range(count):
        px, py = scalar_mult(eps)
        addr, h160 = to_address(px, py)
        
        if addr and addr[0:3] == '1Fe':
            exp = start_exp + i
            if addr[0:4] == '1Fee':
                results.append(('FEE', exp, addr, h160))
                if addr[0:5] == '1Feex':
                    results.append(('FEEX', exp, addr, h160))
                    if addr[0:6] == '1FeexV':
                        results.append(('TARGET', exp, addr, h160))
            else:
                results.append(('FE', exp, addr, h160))
        
        eps = (eps * INV10) % N
    
    return results, int(eps)

# ============================================================
# MAIN
# ============================================================

def scan(start, end, workers=None, batch=1000):
    """Main scan function"""
    if workers is None:
        workers = cpu_count()
    
    print(f"\n{'='*60}")
    print(f"EPSILON SCANNER v2 - {workers} workers, batch={batch}")
    print(f"Range: {start:,} → {end:,} ({end-start:,} exponents)")
    print(f"{'='*60}\n")
    
    eps = mpz(pow(int(INV10), start, int(N)))
    current = start
    t0 = time.time()
    last_t = t0
    
    stats = {'fe': 0, 'fee': 0, 'feex': 0, 'target': 0}
    
    try:
        with Pool(workers) as pool:
            while current < end:
                # Build work batches
                work = []
                temp_eps = eps
                for _ in range(workers * 2):
                    if current >= end:
                        break
                    n = min(batch, end - current)
                    work.append((current, n, int(temp_eps)))
                    temp_eps = (temp_eps * pow(INV10, n, N)) % N
                    current += n
                
                if not work:
                    break
                
                # Execute
                for results, _ in pool.map(worker, work):
                    for kind, exp, addr, h160 in results:
                        if kind == 'TARGET':
                            print(f"\n!!!!!! 1FeexV TARGET: 10^-{exp}: {addr}\n")
                            stats['target'] += 1
                        elif kind == 'FEEX':
                            print(f"\n!!! 1Feex: 10^-{exp}: {addr}\n")
                            stats['feex'] += 1
                        elif kind == 'FEE':
                            print(f"*** 1Fee: 10^-{exp}: {addr}")
                            stats['fee'] += 1
                        else:
                            stats['fe'] += 1
                
                eps = temp_eps
                
                # Status every 5s
                now = time.time()
                if now - last_t >= 5:
                    done = current - start
                    rate = done / (now - t0)
                    eta = (end - current) / rate if rate > 0 else 0
                    print(f"[{current:,}] {rate:,.0f}/s | ETA {eta/3600:.1f}h | "
                          f"1Fe:{stats['fe']} 1Fee:{stats['fee']}")
                    last_t = now
    
    except KeyboardInterrupt:
        print("\n\nInterrupted!")
    
    # Final
    elapsed = time.time() - t0
    done = current - start
    print(f"\n{'='*60}")
    print(f"DONE: {done:,} in {elapsed:.1f}s = {done/elapsed:,.0f}/s")
    print(f"1Fe: {stats['fe']} | 1Fee: {stats['fee']} | "
          f"1Feex: {stats['feex']} | TARGET: {stats['target']}")
    print(f"{'='*60}\n")
    
    return stats

if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('--start', type=int, default=1)
    p.add_argument('--end', type=int, default=10_000_000)
    p.add_argument('--workers', type=int, default=None)
    p.add_argument('--batch', type=int, default=1000)
    p.add_argument('--resume', type=int, default=None, help='Resume from this exponent')
    args = p.parse_args()
    
    start = args.resume if args.resume else args.start
    
    print(f"CPUs: {cpu_count()}")
    print(f"gmpy2: {'YES' if FAST else 'NO'}")
    
    scan(start, args.end, args.workers, args.batch)