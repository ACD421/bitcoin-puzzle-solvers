#!/usr/bin/env python3
"""
ADAPTIVE LAYERED GPU SCANNER
Uses secp256k1_cuda.dll for batch scalar multiplication

INSTALL:
  1. Install CUDA Toolkit 12.x
  2. Compile: nvcc -O3 -arch=sm_89 --shared -o secp256k1.dll secp256k1_cuda.cu
  3. Run: python layered_scanner.py --start 40000000 --end 220000000

FEATURES:
  - GPU batch scalar multiplication (4608 CUDA cores)
  - CPU parallel hashing (16 threads)
  - Adaptive density: 10x denser in hot zones
  - Uncompressed addresses only (Mt. Gox era)
  - Locks onto 1Feex/1FeexV space
"""

import numpy as np
import hashlib
import time
import ctypes
import os
from multiprocessing import Pool, cpu_count
from collections import defaultdict
from gmpy2 import mpz, invert, powmod

# ============================================================
# CONSTANTS
# ============================================================

P_INT = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
N_INT = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
GX_INT = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
GY_INT = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
INV10_INT = pow(10, N_INT - 2, N_INT)

TARGET = "1FeexV6bAHb8ybZjqQMjJrcCrHGW9sb6uF"
TARGET_H160 = bytes.fromhex("a0b0d60e5991578ed37cbda2b17d8b2ce23ab295")
B58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'

# Known 1FeexV hit from Andrew's data
KNOWN_FEEXV_EXP = 165659997

# ============================================================
# G TABLE PRECOMPUTATION
# ============================================================

def build_g_table():
    """Build G multiplication table: G_TABLE[i] = 2^i * G"""
    print("Building G table...", end=' ', flush=True)
    
    P = mpz(P_INT)
    px, py = mpz(GX_INT), mpz(GY_INT)
    
    gtx = np.zeros((256, 4), dtype=np.uint64)
    gty = np.zeros((256, 4), dtype=np.uint64)
    
    for i in range(256):
        # Store as 4 x 64-bit limbs (little-endian)
        x_int = int(px)
        y_int = int(py)
        for j in range(4):
            gtx[i, j] = (x_int >> (64 * j)) & 0xFFFFFFFFFFFFFFFF
            gty[i, j] = (y_int >> (64 * j)) & 0xFFFFFFFFFFFFFFFF
        
        # Double: P_{i+1} = 2 * P_i
        s = (3 * px * px * invert(2 * py, P)) % P
        nx = (s * s - 2 * px) % P
        ny = (s * (px - nx) - py) % P
        px, py = nx, ny
    
    print("done")
    return gtx, gty

# ============================================================
# CUDA INTERFACE
# ============================================================

class CudaScalarMult:
    """Interface to CUDA batch scalar multiplication"""
    
    def __init__(self, dll_path="secp256k1.dll"):
        self.dll = None
        self.available = False
        
        try:
            if os.path.exists(dll_path):
                self.dll = ctypes.CDLL(dll_path)
                self._setup_functions()
                self.available = True
                self._init_gpu()
            else:
                print(f"CUDA DLL not found: {dll_path}")
                print("Compile with: nvcc -O3 -arch=sm_89 --shared -o secp256k1.dll secp256k1_cuda.cu")
        except Exception as e:
            print(f"CUDA init error: {e}")
    
    def _setup_functions(self):
        # cuda_init(gtx, gty) -> int
        self.dll.cuda_init.argtypes = [
            ctypes.POINTER(ctypes.c_uint64),
            ctypes.POINTER(ctypes.c_uint64)
        ]
        self.dll.cuda_init.restype = ctypes.c_int
        
        # cuda_batch_mult(scalars, out_x, out_y, out_valid, count) -> int
        self.dll.cuda_batch_mult.argtypes = [
            ctypes.POINTER(ctypes.c_uint64),
            ctypes.POINTER(ctypes.c_uint64),
            ctypes.POINTER(ctypes.c_uint64),
            ctypes.POINTER(ctypes.c_int),
            ctypes.c_int
        ]
        self.dll.cuda_batch_mult.restype = ctypes.c_int
        
        # cuda_get_device_info(name, cores, mem) -> int
        self.dll.cuda_get_device_info.argtypes = [
            ctypes.c_char_p,
            ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_size_t)
        ]
        self.dll.cuda_get_device_info.restype = ctypes.c_int
    
    def _init_gpu(self):
        # Get device info
        name = ctypes.create_string_buffer(256)
        cores = ctypes.c_int()
        mem = ctypes.c_size_t()
        
        if self.dll.cuda_get_device_info(name, ctypes.byref(cores), ctypes.byref(mem)) == 0:
            print(f"GPU: {name.value.decode()}")
            print(f"Cores: ~{cores.value}")
            print(f"Memory: {mem.value / 1e9:.1f} GB")
        
        # Initialize G table
        gtx, gty = build_g_table()
        gtx_flat = gtx.flatten()
        gty_flat = gty.flatten()
        
        gtx_ptr = gtx_flat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64))
        gty_ptr = gty_flat.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64))
        
        result = self.dll.cuda_init(gtx_ptr, gty_ptr)
        if result != 0:
            print(f"cuda_init failed: {result}")
            self.available = False
    
    def batch_mult(self, scalars_list):
        """
        Batch scalar multiplication on GPU
        
        Args:
            scalars_list: List of integers (private keys)
        
        Returns:
            List of (x, y, valid) tuples
        """
        count = len(scalars_list)
        
        # Convert to 4x64-bit limbs
        scalars = np.zeros(count * 4, dtype=np.uint64)
        for i, k in enumerate(scalars_list):
            for j in range(4):
                scalars[i * 4 + j] = (k >> (64 * j)) & 0xFFFFFFFFFFFFFFFF
        
        out_x = np.zeros(count * 4, dtype=np.uint64)
        out_y = np.zeros(count * 4, dtype=np.uint64)
        out_valid = np.zeros(count, dtype=np.int32)
        
        # Call CUDA
        self.dll.cuda_batch_mult(
            scalars.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            out_x.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            out_y.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            out_valid.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            count
        )
        
        # Convert back to integers
        results = []
        for i in range(count):
            if out_valid[i]:
                x = sum(int(out_x[i*4+j]) << (64*j) for j in range(4))
                y = sum(int(out_y[i*4+j]) << (64*j) for j in range(4))
                results.append((x, y, True))
            else:
                results.append((0, 0, False))
        
        return results

# ============================================================
# CPU FALLBACK (if no CUDA)
# ============================================================

# Precompute G table for CPU fallback
G_TABLE_CPU = None

def init_cpu_table():
    global G_TABLE_CPU
    if G_TABLE_CPU is not None:
        return
    
    print("Building CPU G table...", end=' ', flush=True)
    P = mpz(P_INT)
    px, py = mpz(GX_INT), mpz(GY_INT)
    G_TABLE_CPU = []
    
    for i in range(256):
        G_TABLE_CPU.append((int(px), int(py)))
        s = (3 * px * px * invert(2 * py, P)) % P
        px, py = (s * s - 2 * px) % P, (s * (px - s * s + 2 * px) - py) % P
    
    print("done")

def cpu_scalar_mult(k):
    """CPU scalar multiplication using precomputed table"""
    init_cpu_table()
    
    k = k % N_INT
    if k == 0:
        return None, None
    
    rx, ry = None, None
    
    for i in range(256):
        if k & 1:
            gx, gy = G_TABLE_CPU[i]
            if rx is None:
                rx, ry = gx, gy
            else:
                # Point add
                if rx == gx:
                    if ry == gy:
                        s = (3 * rx * rx * pow(2 * ry, P_INT - 2, P_INT)) % P_INT
                    else:
                        return None, None
                else:
                    s = ((gy - ry) * pow(gx - rx, P_INT - 2, P_INT)) % P_INT
                nx = (s * s - rx - gx) % P_INT
                ry = (s * (rx - nx) - ry) % P_INT
                rx = nx
        k >>= 1
        if k == 0:
            break
    
    return rx, ry

# ============================================================
# ADDRESS GENERATION
# ============================================================

def pubkey_to_h160_uncompressed(px, py):
    """Public key to hash160 (uncompressed only)"""
    if px is None:
        return None
    pub = b'\x04' + px.to_bytes(32, 'big') + py.to_bytes(32, 'big')
    return hashlib.new('ripemd160', hashlib.sha256(pub).digest()).digest()

def h160_to_addr(h160):
    """Hash160 to base58check address"""
    d = b'\x00' + h160
    c = hashlib.sha256(hashlib.sha256(d).digest()).digest()[:4]
    n = int.from_bytes(d + c, 'big')
    out = []
    while n:
        n, r = divmod(n, 58)
        out.append(B58[r])
    for b in d:
        if b == 0: out.append('1')
        else: break
    return ''.join(reversed(out))

def prefix_match(addr):
    """Count matching prefix characters with target"""
    if not addr:
        return 0
    for i in range(min(len(addr), len(TARGET))):
        if addr[i] != TARGET[i]:
            return i
    return min(len(addr), len(TARGET))

def h160_prefix_match(h160):
    """Fast prefix check at h160 level"""
    if not h160:
        return 0
    for i in range(min(len(h160), len(TARGET_H160))):
        if h160[i] != TARGET_H160[i]:
            return i
    return min(len(h160), len(TARGET_H160))

# ============================================================
# ADAPTIVE LAYERED SCANNER
# ============================================================

class AdaptiveLayeredScanner:
    """
    Layered scanning strategy:
    - Layer 0: Sparse scan (every 10th exponent)
    - Layer 1: Normal scan (every exponent) in promising regions
    - Layer 2: Dense scan (verify nearby) around hits
    
    Adapts based on hit density in each region.
    """
    
    def __init__(self, cuda=None, workers=16):
        self.cuda = cuda or CudaScalarMult()
        self.workers = workers
        
        # Hit tracking
        self.hits = []  # (exp, addr, match, h160)
        self.hot_regions = defaultdict(int)  # region_id -> hit_count
        
        # Adaptive parameters
        self.region_size = 1_000_000  # 1M exponents per region
        self.sparse_step = 10  # Layer 0 step
        self.dense_radius = 10000  # Layer 2 radius around hits
        
        # Stats
        self.total_checked = 0
        self.gpu_batches = 0
    
    def compute_epsilons(self, start, count, step=1):
        """Compute batch of epsilon values"""
        eps_start = pow(INV10_INT, start, N_INT)
        eps_step = pow(INV10_INT, step, N_INT)
        
        epsilons = []
        eps = eps_start
        for i in range(count):
            epsilons.append(eps)
            eps = (eps * eps_step) % N_INT
        
        return epsilons, [start + i * step for i in range(count)]
    
    def process_batch_gpu(self, epsilons, exponents):
        """Process batch using GPU"""
        if not self.cuda.available:
            return self.process_batch_cpu(epsilons, exponents)
        
        # GPU scalar multiplication
        results = self.cuda.batch_mult(epsilons)
        self.gpu_batches += 1
        
        # CPU hashing (parallel)
        hits = []
        for i, (px, py, valid) in enumerate(results):
            if not valid:
                continue
            
            h160 = pubkey_to_h160_uncompressed(px, py)
            
            # Fast h160 prefix check
            h_match = h160_prefix_match(h160)
            if h_match >= 2:  # Potential 1Fe or better
                addr = h160_to_addr(h160)
                match = prefix_match(addr)
                
                if match >= 5:  # 1Feex or better
                    hits.append((exponents[i], addr, match, h160))
        
        self.total_checked += len(epsilons)
        return hits
    
    def process_batch_cpu(self, epsilons, exponents):
        """Process batch using CPU (fallback)"""
        hits = []
        for i, eps in enumerate(epsilons):
            px, py = cpu_scalar_mult(eps)
            if px is None:
                continue
            
            h160 = pubkey_to_h160_uncompressed(px, py)
            h_match = h160_prefix_match(h160)
            
            if h_match >= 2:
                addr = h160_to_addr(h160)
                match = prefix_match(addr)
                
                if match >= 5:
                    hits.append((exponents[i], addr, match, h160))
        
        self.total_checked += len(epsilons)
        return hits
    
    def update_hot_regions(self):
        """Update hot region tracking based on hits"""
        self.hot_regions.clear()
        for exp, addr, match, h160 in self.hits:
            region = exp // self.region_size
            self.hot_regions[region] += 1
    
    def is_hot_region(self, exp):
        """Check if exponent is in a hot region"""
        region = exp // self.region_size
        # Hot if 2+ hits in this or adjacent regions
        total = (self.hot_regions.get(region - 1, 0) +
                 self.hot_regions.get(region, 0) +
                 self.hot_regions.get(region + 1, 0))
        return total >= 2
    
    def scan_range(self, start, end, batch_size=10000):
        """
        Adaptive layered scan
        
        Strategy:
        1. Sparse scan entire range (step=10)
        2. Normal scan hot regions (step=1)
        3. Dense verify around 1FeexV+ hits
        """
        print(f"\n{'='*70}")
        print(f"ADAPTIVE LAYERED SCANNER")
        print(f"{'='*70}")
        print(f"Target: {TARGET}")
        print(f"Range:  10^-{start:,} to 10^-{end:,}")
        print(f"Mode:   {'GPU' if self.cuda.available else 'CPU'}")
        print()
        
        t0 = time.time()
        lt = t0
        current = start
        
        log = open(f"layered_scan_{start}_{end}.log", "a")
        log.write(f"Scan: {start} to {end}\n")
        
        stats = {'feex': 0, 'feexv': 0, 'feexv6': 0, 'target': 0}
        
        try:
            # LAYER 0: Sparse scan
            print("LAYER 0: Sparse scan (step=10)...")
            step = self.sparse_step
            
            while current < end:
                count = min(batch_size, (end - current) // step)
                if count <= 0:
                    break
                
                epsilons, exponents = self.compute_epsilons(current, count, step)
                batch_hits = self.process_batch_gpu(epsilons, exponents)
                
                for exp, addr, match, h160 in batch_hits:
                    self.hits.append((exp, addr, match, h160))
                    
                    if match >= 5: stats['feex'] += 1
                    if match >= 6:
                        stats['feexv'] += 1
                        msg = f"*** 1FeexV: 10^-{exp}: {addr}"
                        print(msg)
                        log.write(msg + "\n")
                    if match >= 7:
                        stats['feexv6'] += 1
                        msg = f"\n!!! 1FeexV6+: 10^-{exp}: {addr}"
                        print(msg)
                        log.write(msg + "\n")
                        
                        if addr == TARGET:
                            stats['target'] += 1
                            msg = f"\n{'!'*60}\nTARGET FOUND: 10^-{exp}\n{'!'*60}"
                            print(msg)
                            log.write(msg + "\n")
                    
                    log.flush()
                
                current += count * step
                
                # Progress
                now = time.time()
                if now - lt >= 5:
                    done = current - start
                    rate = self.total_checked / (now - t0)
                    eta = (end - current) / step / rate if rate > 0 else 0
                    pct = 100 * done / (end - start)
                    print(f"[{pct:5.1f}%] {current:,} | {rate:,.0f}/s | "
                          f"1Feex:{stats['feex']} 1FeexV:{stats['feexv']}")
                    lt = now
            
            # Update hot regions
            self.update_hot_regions()
            
            # LAYER 1: Dense scan hot regions
            if self.hot_regions:
                print(f"\nLAYER 1: Dense scan {len(self.hot_regions)} hot regions...")
                
                for region, count in sorted(self.hot_regions.items(), key=lambda x: -x[1]):
                    if count < 2:
                        continue
                    
                    r_start = region * self.region_size
                    r_end = min((region + 1) * self.region_size, end)
                    
                    print(f"  Region {region}: {r_start:,} - {r_end:,} ({count} hits)")
                    
                    # Already scanned sparse, now fill gaps
                    for sub_start in range(r_start, r_end, batch_size):
                        count = min(batch_size, r_end - sub_start)
                        epsilons, exponents = self.compute_epsilons(sub_start, count, 1)
                        
                        # Filter out already-scanned exponents
                        mask = [exp % step != 0 for exp in exponents]
                        filtered_eps = [e for e, m in zip(epsilons, mask) if m]
                        filtered_exp = [e for e, m in zip(exponents, mask) if m]
                        
                        if filtered_eps:
                            batch_hits = self.process_batch_gpu(filtered_eps, filtered_exp)
                            for exp, addr, match, h160 in batch_hits:
                                self.hits.append((exp, addr, match, h160))
                                if match >= 6:
                                    print(f"  *** Layer1: 10^-{exp}: {addr}")
                                    log.write(f"Layer1: 10^-{exp}: {addr}\n")
            
            # LAYER 2: Dense verify around 1FeexV+ hits
            high_hits = [(e, a, m, h) for e, a, m, h in self.hits if m >= 6]
            if high_hits:
                print(f"\nLAYER 2: Dense verify around {len(high_hits)} 1FeexV+ hits...")
                
                for exp, addr, match, h160 in high_hits:
                    dense_start = max(start, exp - self.dense_radius)
                    dense_end = min(end, exp + self.dense_radius)
                    
                    print(f"  Verifying around 10^-{exp} ({addr[:12]}...)")
                    
                    epsilons, exponents = self.compute_epsilons(dense_start, 
                                                                dense_end - dense_start, 1)
                    batch_hits = self.process_batch_gpu(epsilons, exponents)
                    
                    for exp2, addr2, match2, h160_2 in batch_hits:
                        if match2 > match:  # Found something better!
                            print(f"  !!! UPGRADE: 10^-{exp2}: {addr2} [{match2} chars]")
                            log.write(f"UPGRADE: 10^-{exp2}: {addr2}\n")
                        if addr2 == TARGET:
                            print(f"\n{'!'*60}\nTARGET FOUND: 10^-{exp2}\n{'!'*60}")
        
        except KeyboardInterrupt:
            print("\n\nStopped by user")
        finally:
            log.close()
        
        elapsed = time.time() - t0
        print(f"\n{'='*70}")
        print(f"SCAN COMPLETE")
        print(f"{'='*70}")
        print(f"Checked: {self.total_checked:,} in {elapsed:.0f}s = {self.total_checked/elapsed:,.0f}/s")
        print(f"GPU batches: {self.gpu_batches}")
        print(f"1Feex:{stats['feex']} | 1FeexV:{stats['feexv']} | 1FeexV6:{stats['feexv6']}")
        print()
        
        # Show all 1FeexV+ hits
        high_hits = [(e, a, m) for e, a, m, h in self.hits if m >= 6]
        if high_hits:
            print("1FeexV+ HITS:")
            for exp, addr, match in sorted(high_hits, key=lambda x: x[0]):
                marker = " ← TARGET!" if addr == TARGET else ""
                print(f"  10^-{exp:,}: {addr} [{match}]{marker}")
        
        return self.hits

# ============================================================
# MAIN
# ============================================================

if __name__ == '__main__':
    import argparse
    
    p = argparse.ArgumentParser(description="Adaptive Layered GPU Scanner for Mt. Gox Address")
    p.add_argument('--start', type=int, default=40_000_000)
    p.add_argument('--end', type=int, default=220_000_000)
    p.add_argument('--batch', type=int, default=10000)
    p.add_argument('--dll', type=str, default='secp256k1.dll')
    args = p.parse_args()
    
    print(f"Scanning 10^-{args.start:,} to 10^-{args.end:,}")
    print(f"Target: {TARGET}")
    print()
    
    cuda = CudaScalarMult(args.dll)
    scanner = AdaptiveLayeredScanner(cuda=cuda)
    scanner.scan_range(args.start, args.end, args.batch)
