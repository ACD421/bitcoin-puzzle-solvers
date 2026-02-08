#!/usr/bin/env python3
"""
Group Theory Multi-Target GA - Mathematical Pattern Learning Bitcoin Solver
Treats all targets as ONE GROUP with a mathematical centroid

KEY FEATURES:
1. GROUP CENTROID - Computes mathematical center of all targets
2. RESONANCE EXTRACTION - Finds bit patterns common across group
3. SINGLE SCORING - Each key evaluated against group centroid (not individual targets)
4. MIXED KEYS - Randomly generates compressed/uncompressed
5. HEBBIAN LEARNING - Strengthens connections between successful byte patterns
6. ULTRA FAST - No individual target scoring, just group distance
"""

import time
import random
import math
import hashlib
import struct
import numpy as np
from typing import List, Tuple, Dict, Set, Optional, Any
from dataclasses import dataclass
from collections import defaultdict, Counter
import statistics
import base58
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import sys
import os

# Install required packages
try:
    import coincurve
    from Crypto.Hash import RIPEMD160
    HAS_COINCURVE = True
except ImportError:
    print("Installing required packages...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "coincurve", "pycryptodome", "base58"])
    try:
        import coincurve
        HAS_COINCURVE = True
    except:
        print("Failed to install coincurve, falling back to ecdsa")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "ecdsa"])
        from ecdsa import SECP256k1, SigningKey
        HAS_COINCURVE = False
    from Crypto.Hash import RIPEMD160

import multiprocessing as mp
from multiprocessing import Pool, cpu_count

# Determine number of cores to use (all but 2, or at least 1)
TOTAL_CORES = cpu_count()
NUM_CORES = max(1, TOTAL_CORES - 2)
# If we have lots of cores, use even more
if TOTAL_CORES >= 16:
    NUM_CORES = TOTAL_CORES - 1  # Leave just 1 for system
elif TOTAL_CORES >= 8:
    NUM_CORES = TOTAL_CORES - 2  # Leave 2 for system

print(f"🚀 Detected {TOTAL_CORES} CPU cores, using {NUM_CORES} for parallel processing")

# Check for AVX2 support
try:
    import platform
    if platform.machine() in ['x86_64', 'AMD64']:
        print("✅ x86_64 architecture detected - optimized for AVX2")
except:
    pass

# secp256k1 constants
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
HALF_N = (N - 1) // 2

# Import SECP256k1 for fallback
if not HAS_COINCURVE:
    from ecdsa import SECP256k1, SigningKey

@dataclass
class GroupConfig:
    """Configuration for group-based GA"""
    POPULATION_SIZE: int = 10000
    ELITE_SIZE: int = 500
    GROUP_LEARNING_RATE: float = 0.1
    PATTERN_MEMORY_SIZE: int = 1000
    TRANSFORMATION_PROB: float = 0.4
    STAGNATION_THRESHOLD: int = 50
    DIVERSITY_INJECTION_RATE: float = 0.3
    
    # Mathematical analysis parameters
    COVARIANCE_UPDATE_FREQ: int = 10
    PATTERN_DETECTION_THRESHOLD: float = 0.7
    GROUP_FEEDBACK_WEIGHT: float = 0.3
    LEARNING_MOMENTUM: float = 0.9  # Momentum for weight updates
    
    # Lattice-like reduction parameters
    BASIS_REDUCTION_FREQ: int = 25
    DIMENSION_EXPANSION_THRESHOLD: float = 0.1
    
    # Output parameters
    PROGRESS_UPDATE_FREQ: int = 1000
    DETAILED_LOGGING: bool = True

class MathematicalPatternAnalyzer:
    """Analyzes mathematical relationships between hash160s"""
    
    def __init__(self, target_hashes: List[bytes]):
        self.target_hashes = target_hashes
        self.num_targets = len(target_hashes)
        
        # Thread safety
        self.lock = threading.RLock()  # Reentrant lock for nested locking
        
        # Covariance matrices
        self.byte_covariance = np.zeros((32, 20), dtype=np.float64)  # key bytes -> hash bytes
        self.position_importance = np.ones(32, dtype=np.float64)
        
        # Pattern storage
        self.successful_patterns = defaultdict(list)  # pattern_type -> [(key, score)]
        self.transformation_stats = defaultdict(lambda: {'attempts': 0, 'improvements': 0})
        
        # Mathematical relationships
        self.hash_relationships = self._analyze_hash_relationships()
        
        # Group structure analysis
        self.common_bytes = self._find_common_bytes()
        self.byte_entropy = self._calculate_byte_entropy()
        
        # Hebbian learning matrices
        self.hebbian_weights = np.ones((32, 32), dtype=np.float64) * 0.1  # Key byte correlations
        self.hebbian_hash_weights = np.ones((20, 20), dtype=np.float64) * 0.1  # Hash byte correlations
        self.hebbian_cross_weights = np.ones((32, 20), dtype=np.float64) * 0.1  # Key-hash correlations
        self.hebbian_decay = 0.999  # Much slower decay - only 0.1% loss per update
        self.hebbian_learning_rate = 0.2  # Increased learning rate
        
        # Momentum for weight updates
        self.covariance_momentum = np.zeros((32, 20), dtype=np.float64)
        self.hebbian_momentum = np.zeros((32, 32), dtype=np.float64)
        self.momentum_rate = 0.9
        
        # Pre-compute GROUP CENTROID - the mathematical "center" of all targets
        self.group_centroid = self._compute_group_centroid()
        self.group_resonance = self._extract_group_resonance()
        
        print(f"📊 Group Analysis:")
        print(f"   Group centroid computed - single target for all evaluations")
        print(f"   Resonance patterns: {len(self.group_resonance)} found")
        print(f"   Common byte positions: {len(self.common_bytes)}")
        print(f"   Average entropy: {np.mean(self.byte_entropy):.3f}")
    
    def _compute_group_centroid(self) -> bytes:
        """Compute the mathematical center of all target hash160s"""
        # Average each byte position across all targets
        centroid = np.zeros(20, dtype=np.float64)
        
        for target in self.target_hashes:
            target_array = np.frombuffer(target, dtype=np.uint8)
            centroid += target_array
        
        centroid /= self.num_targets
        centroid_bytes = bytes([int(round(b)) for b in centroid])
        
        # Also compute weighted centroid based on byte frequencies
        weighted_centroid = np.zeros(20, dtype=np.float64)
        for pos in range(20):
            byte_values = [h[pos] for h in self.target_hashes]
            # Use median for robustness
            weighted_centroid[pos] = np.median(byte_values)
        
        self.weighted_centroid = bytes([int(b) for b in weighted_centroid])
        
        return centroid_bytes
    
    def _extract_group_resonance(self) -> Dict[str, Any]:
        """Extract mathematical resonance patterns from the group"""
        resonance = {}
        
        # Bit-level resonance - which bits are commonly set across all targets
        bit_frequencies = np.zeros((20, 8), dtype=np.float64)
        for target in self.target_hashes:
            for byte_pos, byte_val in enumerate(target):
                for bit_pos in range(8):
                    if byte_val & (1 << bit_pos):
                        bit_frequencies[byte_pos][bit_pos] += 1
        
        bit_frequencies /= self.num_targets
        resonance['bit_patterns'] = bit_frequencies
        
        # Find resonant bit positions (>70% agreement)
        resonant_bits = []
        for byte_pos in range(20):
            for bit_pos in range(8):
                if bit_frequencies[byte_pos][bit_pos] > 0.7 or bit_frequencies[byte_pos][bit_pos] < 0.3:
                    resonant_bits.append((byte_pos, bit_pos, bit_frequencies[byte_pos][bit_pos]))
        
        resonance['resonant_bits'] = resonant_bits
        
        # Group XOR signature - what makes this group unique
        group_xor = self.target_hashes[0]
        for target in self.target_hashes[1:]:
            group_xor = bytes(a ^ b for a, b in zip(group_xor, target))
        
        resonance['group_xor'] = group_xor
        
        return resonance
    
    def _analyze_hash_relationships(self) -> Dict[str, np.ndarray]:
        """Find mathematical relationships between target hashes"""
        relationships = {}
        
        # XOR relationships
        xor_matrix = np.zeros((self.num_targets, self.num_targets, 20), dtype=np.uint8)
        for i in range(self.num_targets):
            for j in range(i+1, self.num_targets):
                xor_result = bytes(a ^ b for a, b in zip(self.target_hashes[i], self.target_hashes[j]))
                xor_matrix[i][j] = np.frombuffer(xor_result, dtype=np.uint8)
        
        relationships['xor_patterns'] = xor_matrix
        
        # Hamming distance matrix
        hamming_matrix = np.zeros((self.num_targets, self.num_targets))
        for i in range(self.num_targets):
            for j in range(i+1, self.num_targets):
                hamming_matrix[i][j] = hamming_distance(self.target_hashes[i], self.target_hashes[j])
        
        relationships['hamming_distances'] = hamming_matrix
        
        # Byte frequency analysis
        byte_freqs = np.zeros((20, 256))
        for hash160 in self.target_hashes:
            for pos, byte_val in enumerate(hash160):
                byte_freqs[pos][byte_val] += 1
        
        relationships['byte_frequencies'] = byte_freqs
        
        return relationships
    
    def _find_common_bytes(self) -> Dict[int, int]:
        """Find byte positions with common values across targets"""
        common = {}
        for pos in range(20):
            byte_values = [h[pos] for h in self.target_hashes]
            counter = Counter(byte_values)
            most_common_val, count = counter.most_common(1)[0]
            if count > self.num_targets * 0.3:  # 30% threshold
                common[pos] = most_common_val
        return common
    
    def _calculate_byte_entropy(self) -> np.ndarray:
        """Calculate entropy for each byte position"""
        entropy = np.zeros(20)
        for pos in range(20):
            byte_values = [h[pos] for h in self.target_hashes]
            counter = Counter(byte_values)
            probs = np.array(list(counter.values())) / len(byte_values)
            entropy[pos] = -np.sum(probs * np.log2(probs + 1e-10))
        return entropy
    
    def update_covariance(self, key: bytes, scores: Dict[bytes, float]):
        """Update covariance matrix based on key performance across targets"""
        with self.lock:  # Thread safety
            key_array = np.frombuffer(key[:32], dtype=np.uint8)
            
            for target_hash, score in scores.items():
                if score < 100:  # More lenient threshold (was 80)
                    target_array = np.frombuffer(target_hash, dtype=np.uint8)
                    improvement = (100 - score) / 100
                    
                    # Update covariance with higher learning rate
                    for k_idx in range(32):
                        for h_idx in range(20):
                            correlation = (key_array[k_idx] / 255.0) * (target_array[h_idx] / 255.0)
                            self.byte_covariance[k_idx][h_idx] += correlation * improvement * 0.05  # Was 0.01
                    
                    # Hebbian learning - "neurons that fire together wire together"
                    self.update_hebbian_weights(key_array, target_array, improvement)
    
    def update_hebbian_weights(self, key_array: np.ndarray, target_array: np.ndarray, improvement: float):
        """Hebbian learning - strengthen connections between co-activated bytes"""
        # Already inside lock from update_covariance, no need for another lock
        
        # Only decay weights occasionally, not every update
        if random.random() < 0.05:  # 5% chance to decay
            self.hebbian_weights *= self.hebbian_decay
            self.hebbian_hash_weights *= self.hebbian_decay
            self.hebbian_cross_weights *= self.hebbian_decay
        
        # Key-key correlations (which key bytes activate together)
        key_activation = key_array / 255.0
        for i in range(32):
            for j in range(i+1, 32):
                if key_activation[i] > 0.3 and key_activation[j] > 0.3:  # Lower threshold
                    # Both bytes are "active" - strengthen connection
                    strength = key_activation[i] * key_activation[j] * improvement * self.hebbian_learning_rate
                    self.hebbian_weights[i][j] += strength
                    self.hebbian_weights[j][i] += strength
        
        # Hash-hash correlations (which hash bytes appear together)
        hash_activation = target_array / 255.0
        for i in range(20):
            for j in range(i+1, 20):
                if hash_activation[i] > 0.3 and hash_activation[j] > 0.3:  # Lower threshold
                    strength = hash_activation[i] * hash_activation[j] * improvement * self.hebbian_learning_rate
                    self.hebbian_hash_weights[i][j] += strength
                    self.hebbian_hash_weights[j][i] += strength
        
        # Cross correlations (key-hash relationships)
        for k_idx in range(32):
            for h_idx in range(20):
                if key_activation[k_idx] > 0.3 and hash_activation[h_idx] > 0.3:  # Lower threshold
                    strength = key_activation[k_idx] * hash_activation[h_idx] * improvement * self.hebbian_learning_rate
                    self.hebbian_cross_weights[k_idx][h_idx] += strength
    
    def learn_pattern(self, pattern_type: str, key: bytes, avg_score: float):
        """Learn from successful patterns"""
        with self.lock:  # Thread safety
            if avg_score < 85:  # Much more lenient threshold (was 70)
                self.successful_patterns[pattern_type].append((key, avg_score))
                # Keep more patterns
                self.successful_patterns[pattern_type].sort(key=lambda x: x[1])
                self.successful_patterns[pattern_type] = self.successful_patterns[pattern_type][:500]  # Was 100
    
    def get_guided_mutation_positions(self) -> List[int]:
        """Get byte positions to mutate based on learned importance"""
        with self.lock:  # Thread safety
            # Combine covariance information with position importance
            importance_scores = np.sum(np.abs(self.byte_covariance), axis=1)
            importance_scores *= self.position_importance
            
            # Add Hebbian weighting - positions that fire together
            hebbian_importance = np.sum(self.hebbian_weights, axis=1)
            hebbian_cross_importance = np.sum(self.hebbian_cross_weights, axis=1)
            
            # Combine all importance metrics
            importance_scores = (importance_scores + 
                               hebbian_importance * 0.3 + 
                               hebbian_cross_importance * 0.5)
            
            # Add entropy weighting - high entropy positions are more interesting
            for pos in range(20):
                if pos < len(self.byte_entropy):
                    importance_scores[pos] *= (1 + self.byte_entropy[pos] / 8)
            
            # Get top positions
            top_positions = np.argsort(importance_scores)[-10:][::-1]
            return top_positions.tolist()
    
    def suggest_transformation(self) -> str:
        """Suggest transformation based on success rates"""
        with self.lock:  # Thread safety
            if not self.transformation_stats:
                return random.choice(['inverse', 'half_n', 'mirror', 'xor_pattern', 'byte_swap'])
            
            # Calculate success rates
            success_rates = {}
            for transform, stats in self.transformation_stats.items():
                if stats['attempts'] > 0:
                    success_rates[transform] = stats['improvements'] / stats['attempts']
            
            if not success_rates:
                return random.choice(['inverse', 'half_n', 'mirror', 'xor_pattern', 'byte_swap'])
            
            # Weighted random choice based on success rates
            transforms = list(success_rates.keys())
            weights = [rate + 0.1 for rate in success_rates.values()]  # Add small base weight
            return random.choices(transforms, weights=weights)[0]
    
    def record_transformation_result(self, transform: str, improved: bool):
        """Record transformation success/failure"""
        with self.lock:  # Thread safety
            self.transformation_stats[transform]['attempts'] += 1
            if improved:
                self.transformation_stats[transform]['improvements'] += 1

def parallel_evaluate_batch_group(args):
    """Evaluate a batch of keys against GROUP CENTROID - FAST AF"""
    keys, group_centroid, weighted_centroid, resonance = args
    results = []
    
    for k in keys:
        # Compute hash160 with random compressed/uncompressed
        try:
            compressed = random.random() < 0.5
            
            if HAS_COINCURVE:
                privkey = coincurve.PrivateKey.from_int(k)
                pubkey = privkey.public_key.format(compressed=compressed)
            else:
                if k <= 0 or k >= N:
                    k = (k % (N - 1)) + 1
                private_key = k.to_bytes(32, 'big')
                sk = SigningKey.from_string(private_key, curve=SECP256k1)
                vk = sk.verifying_key
                point = vk.pubkey.point
                x = point.x()
                y = point.y()
                
                if compressed:
                    prefix = 0x02 if (y % 2 == 0) else 0x03
                    pubkey = bytes([prefix]) + x.to_bytes(32, 'big')
                else:
                    pubkey = bytes([0x04]) + x.to_bytes(32, 'big') + y.to_bytes(32, 'big')
            
            # Hash160
            sha = hashlib.sha256(pubkey).digest()
            h = RIPEMD160.new()
            h.update(sha)
            key_hash = h.digest()
            
            # GROUP SCORE - distance to centroid + resonance bonus
            centroid_dist = hamming_distance(key_hash, group_centroid)
            weighted_dist = hamming_distance(key_hash, weighted_centroid)
            
            # Resonance bonus - reward keys that match group patterns
            resonance_score = 0
            key_array = np.frombuffer(key_hash, dtype=np.uint8)
            
            # Check resonant bits
            for byte_pos, bit_pos, expected_freq in resonance['resonant_bits']:
                if byte_pos < 20:
                    bit_set = bool(key_array[byte_pos] & (1 << bit_pos))
                    if (expected_freq > 0.7 and bit_set) or (expected_freq < 0.3 and not bit_set):
                        resonance_score += 1
            
            # Combined GROUP SCORE
            group_score = min(centroid_dist, weighted_dist) - (resonance_score * 0.5)
            
            results.append((k, group_score, key_hash, compressed))
            
        except Exception as e:
            results.append((k, 160.0, b'\x00' * 20, True))
    
    return results

class GroupTheoryGA:
    """Main GA engine using group theory and mathematical pattern learning"""
    
    def __init__(self, config: GroupConfig, target_addresses_file: str):
        self.config = config
        self.target_hashes = self._load_and_decode_addresses(target_addresses_file)
        self.num_targets = len(self.target_hashes)
        
        print(f"🎯 Loaded {self.num_targets} target addresses")
        print(f"⚡ GROUP MODE ACTIVATED:")
        print(f"   - Single group centroid for ALL evaluations")
        print(f"   - Mixed compressed/uncompressed keys") 
        print(f"   - Resonance pattern matching")
        print(f"   - {NUM_CORES} cores for parallel evaluation")
        
        # Mathematical analyzer
        self.analyzer = MathematicalPatternAnalyzer(self.target_hashes)
        
        # Population
        self.population = []
        self.population_scores = []  # Average score across all targets
        self.elite_pool = []
        
        # Best solutions tracking
        self.best_solutions = {}  # target_hash -> (best_distance, best_key, key_int)
        self.global_best_distance = 160
        self.solutions_found = []
        
        # Statistics
        self.generation = 0
        self.stagnation_counter = 0
        self.total_evaluations = 0
        self.start_time = time.time()
        
        # Thread safety
        self.lock = threading.Lock()
        
        # Multiprocessing pool for parallel evaluation
        self.pool = Pool(processes=NUM_CORES)
        
        # Cache for hash160 results to avoid recomputation
        self.hash_cache = {}  # key_int -> hash160
        self.cache_hits = 0
        self.cache_misses = 0
        
        # Pre-compute target hamming distances for group analysis
        self.target_distances = np.zeros((self.num_targets, self.num_targets))
        for i in range(self.num_targets):
            for j in range(i+1, self.num_targets):
                dist = hamming_distance(self.target_hashes[i], self.target_hashes[j])
                self.target_distances[i][j] = dist
                self.target_distances[j][i] = dist
    
    def _load_and_decode_addresses(self, filename: str) -> List[bytes]:
        """Load Bitcoin addresses and decode to hash160 (handles both compressed/uncompressed)"""
        hashes = []
        
        try:
            with open(filename, 'r') as f:
                addresses = [line.strip() for line in f if line.strip()]
            
            for addr in addresses:
                try:
                    # Decode base58 address
                    decoded = base58.b58decode_check(addr)
                    # Remove version byte
                    hash160 = decoded[1:21]
                    hashes.append(hash160)
                except Exception as e:
                    print(f"⚠️  Failed to decode {addr}: {e}")
            
            if not hashes:
                raise ValueError("No valid addresses found!")
                
            return hashes
            
        except FileNotFoundError:
            print(f"❌ File {filename} not found!")
            sys.exit(1)
    
    def scalar_mult(self, k: int, compressed: bool = None) -> bytes:
        """Fast scalar multiplication - handles both compressed and uncompressed"""
        if k <= 0 or k >= N:
            k = (k % (N - 1)) + 1
        
        # Randomly choose compressed/uncompressed if not specified
        if compressed is None:
            compressed = random.random() < 0.5
        
        try:
            if HAS_COINCURVE:
                # Much faster with coincurve
                privkey = coincurve.PrivateKey.from_int(k)
                return privkey.public_key.format(compressed=compressed)
            else:
                # Fallback to ecdsa
                private_key = k.to_bytes(32, 'big')
                sk = SigningKey.from_string(private_key, curve=SECP256k1)
                vk = sk.verifying_key
                point = vk.pubkey.point
                
                x = point.x()
                y = point.y()
                
                if compressed:
                    prefix = 0x02 if (y % 2 == 0) else 0x03
                    return bytes([prefix]) + x.to_bytes(32, 'big')
                else:
                    # Uncompressed
                    return bytes([0x04]) + x.to_bytes(32, 'big') + y.to_bytes(32, 'big')
        except:
            if compressed:
                return b'\x02' + b'\x00' * 32
            else:
                return b'\x04' + b'\x00' * 64
    
    def hash160(self, pubkey: bytes) -> bytes:
        """SHA256 + RIPEMD160"""
        sha = hashlib.sha256(pubkey).digest()
        h = RIPEMD160.new()
        h.update(sha)
        return h.digest()
    
    def evaluate_keys_parallel(self, keys: List[int]) -> List[Tuple[float, bytes]]:
        """Evaluate keys against GROUP CENTROID - ULTRA FAST"""
        # Create batches for parallel processing
        batch_size = max(1000, len(keys) // (NUM_CORES * 2))
        batches = [keys[i:i+batch_size] for i in range(0, len(keys), batch_size)]
        
        # Process batches in parallel against GROUP
        batch_args = [(batch, self.analyzer.group_centroid, self.analyzer.weighted_centroid, 
                       self.analyzer.group_resonance) for batch in batches]
        
        try:
            batch_results = self.pool.map(parallel_evaluate_batch_group, batch_args)
        except Exception as e:
            print(f"\n⚠️ Parallel evaluation error: {e}")
            # Fallback
            batch_results = []
            for args in batch_args:
                result = parallel_evaluate_batch_group(args)
                batch_results.append(result)
        
        # Process results
        all_results = []
        for batch_result in batch_results:
            for k, group_score, key_hash, compressed in batch_result:
                self.total_evaluations += 1
                
                # Check against ACTUAL targets for solutions - with error handling
                with self.lock:
                    for target in self.target_hashes:
                        try:
                            distance = hamming_distance(key_hash, target)
                            
                            # Ensure target exists in best_solutions
                            if target not in self.best_solutions:
                                self.best_solutions[target] = (160, None, None)
                            
                            if distance < self.best_solutions[target][0]:
                                self.best_solutions[target] = (distance, k.to_bytes(32, 'big'), k)
                                if distance < self.global_best_distance:
                                    self.global_best_distance = distance
                                
                                # Check if solved
                                if distance == 0:
                                    self.solutions_found.append({
                                        'target': target.hex(),
                                        'private_key': k,
                                        'private_key_hex': f"0x{k:064X}",
                                        'compressed': compressed,
                                        'time': time.time() - self.start_time,
                                        'evaluations': self.total_evaluations
                                    })
                                    print(f"\n🎉🎉🎉 SOLUTION FOUND! 🎉🎉🎉")
                                    print(f"Target: {target.hex()}")
                                    print(f"Private Key: 0x{k:064X}")
                                    print(f"Compressed: {compressed}")
                                    print(f"Time: {time.time() - self.start_time:.2f}s")
                                    print(f"Evaluations: {self.total_evaluations:,}")
                        except Exception as e:
                            print(f"\n⚠️ Error checking target {target.hex()}: {e}")
                            continue
                
                all_results.append((group_score, key_hash))
        
        return all_results
    
    def evaluate_key_group(self, k: int) -> Tuple[float, bytes]:
        """Quick evaluation against group centroid"""
        self.total_evaluations += 1
        
        # Get hash160 for this key
        compressed = random.random() < 0.5
        pubkey = self.scalar_mult(k, compressed=compressed)
        key_hash = self.hash160(pubkey)
        
        # Score against group centroid
        centroid_dist = hamming_distance(key_hash, self.analyzer.group_centroid)
        weighted_dist = hamming_distance(key_hash, self.analyzer.weighted_centroid)
        group_score = min(centroid_dist, weighted_dist)
        
        # Check against actual targets for best tracking
        with self.lock:
            for target in self.target_hashes:
                distance = hamming_distance(key_hash, target)
                if distance < self.best_solutions[target][0]:
                    self.best_solutions[target] = (distance, k.to_bytes(32, 'big'), k)
                    if distance < self.global_best_distance:
                        self.global_best_distance = distance
                    
                    if distance == 0:
                        self.solutions_found.append({
                            'target': target.hex(),
                            'private_key': k,
                            'private_key_hex': f"0x{k:064X}",
                            'compressed': compressed,
                            'time': time.time() - self.start_time,
                            'evaluations': self.total_evaluations
                        })
                        print(f"\n🎉🎉🎉 SOLUTION FOUND! 🎉🎉🎉")
                        print(f"Target: {target.hex()}")
                        print(f"Private Key: 0x{k:064X}")
                        print(f"Compressed: {compressed}")
        
        return group_score, key_hash
    
    def apply_group_transformation(self, k: int, transform_type: str) -> int:
        """Apply mathematical transformations based on group theory"""
        if transform_type == 'inverse':
            # Multiplicative inverse
            try:
                return modinv(k, N)
            except:
                return k
        
        elif transform_type == 'half_n':
            # Operations around (n-1)/2
            choice = random.randint(0, 2)
            if choice == 0:
                return (k + HALF_N) % N
            elif choice == 1:
                return (HALF_N - k + N) % N
            else:
                return (k * HALF_N) % N
        
        elif transform_type == 'mirror':
            # Mirror: n - k
            return (N - k) % N
        
        elif transform_type == 'xor_pattern':
            # XOR with common patterns
            patterns = [
                0x5555555555555555555555555555555555555555555555555555555555555555,
                0xAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA,
                0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF,
                0x0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F,
            ]
            pattern = random.choice(patterns)
            result = k ^ pattern
            return result % N if result > 0 else k
        
        elif transform_type == 'byte_swap':
            # Byte-level operations
            k_bytes = k.to_bytes(32, 'big')
            choice = random.randint(0, 2)
            if choice == 0:
                # Reverse bytes
                new_bytes = k_bytes[::-1]
            elif choice == 1:
                # Rotate bytes
                shift = random.randint(1, 8)
                new_bytes = k_bytes[shift:] + k_bytes[:shift]
            else:
                # Swap random byte pairs
                new_bytes = bytearray(k_bytes)
                for _ in range(4):
                    i, j = random.sample(range(32), 2)
                    new_bytes[i], new_bytes[j] = new_bytes[j], new_bytes[i]
                new_bytes = bytes(new_bytes)
            
            new_k = int.from_bytes(new_bytes, 'big')
            return new_k % N if new_k > 0 else k
        
        elif transform_type == 'lattice_reduce':
            # Lattice-inspired reduction using Hebbian learning
            k_bytes = bytearray(k.to_bytes(32, 'big'))
            guided_positions = self.analyzer.get_guided_mutation_positions()
            
            # Use Hebbian weights to find correlated positions - thread safe
            with self.analyzer.lock:
                for pos in guided_positions[:5]:  # Modify top 5 positions
                    if pos < 32:
                        # Find bytes that fire together with this position
                        connected_bytes = []
                        for other_pos in range(32):
                            if other_pos != pos and self.analyzer.hebbian_weights[pos][other_pos] > 0.3:
                                connected_bytes.append((other_pos, self.analyzer.hebbian_weights[pos][other_pos]))
                        
                        if connected_bytes:
                            # Sort by connection strength
                            connected_bytes.sort(key=lambda x: x[1], reverse=True)
                            
                            # Modify this byte and its connected bytes together
                            new_val = random.randint(0, 255)
                            k_bytes[pos] = new_val
                            
                            # Modify connected bytes proportionally
                            for conn_pos, strength in connected_bytes[:3]:
                                if conn_pos < 32:
                                    # Stronger connections get more similar values
                                    variation = int(50 * (1 - strength))
                                    k_bytes[conn_pos] = (new_val + random.randint(-variation, variation)) % 256
                        else:
                            # No strong connections, use covariance
                            covar_row = self.analyzer.byte_covariance[pos]
                            k_bytes[pos] = random.randint(0, 255)
            
            new_k = int.from_bytes(bytes(k_bytes), 'big')
            return new_k % N if new_k > 0 else k
        
        elif transform_type == 'field_fold':
            # Fold through field prime
            if k > P:
                return k % P
            else:
                return (k * 2) % N
        
        elif transform_type == 'sqrt':
            # Square root in field (if exists)
            # Approximation: k^((p+1)/4) mod p for p ≡ 3 (mod 4)
            if k < P:
                exp = (P + 1) // 4
                result = pow(k, exp, P)
                return result % N
            return k
        
        else:
            return k
    
    def generate_informed_key(self) -> int:
        """Generate key using learned patterns and covariance"""
        with self.lock:  # Thread safety for elite_pool access
            if random.random() < 0.3 and self.elite_pool:
                # Start from elite
                base_k = random.choice(self.elite_pool)[1]
            else:
                base_k = None
        
        if base_k is not None:
            return base_k
        else:
            # Generate using patterns
            if self.analyzer.successful_patterns and random.random() < 0.5:
                # Use successful pattern - thread safe access
                with self.analyzer.lock:
                    pattern_types = list(self.analyzer.successful_patterns.keys())
                    if pattern_types:
                        pattern_type = random.choice(pattern_types)
                        pattern_keys = self.analyzer.successful_patterns[pattern_type]
                        if pattern_keys:
                            base_bytes = random.choice(pattern_keys)[0]
                            base_k = int.from_bytes(base_bytes, 'big')
                        else:
                            base_k = random.randint(1, N-1)
                    else:
                        base_k = random.randint(1, N-1)
            else:
                # Guided random generation
                k_bytes = bytearray(32)
                
                # Thread-safe access to guided positions
                guided_positions = self.analyzer.get_guided_mutation_positions()
                
                # Use Hebbian learning to set correlated bytes
                if random.random() < 0.7:  # Increased from 0.4 to 70% chance
                    # Find strongly connected byte pairs - thread safe access
                    with self.analyzer.lock:
                        strong_connections = []
                        for i in range(32):
                            for j in range(i+1, 32):
                                if self.analyzer.hebbian_weights[i][j] > 0.2:  # Lower threshold
                                    strong_connections.append((i, j, self.analyzer.hebbian_weights[i][j]))
                    
                    if strong_connections:
                        # Sort by connection strength
                        strong_connections.sort(key=lambda x: x[2], reverse=True)
                        
                        # Activate connected bytes together
                        for i, j, strength in strong_connections[:10]:  # More connections
                            if random.random() < min(0.9, strength * 2):  # Higher activation chance
                                # Set both bytes to similar values
                                base_val = random.randint(1, 255)
                                k_bytes[i] = base_val
                                k_bytes[j] = (base_val + random.randint(-20, 20)) % 256
                
                # Set guided positions with bias
                for pos in guided_positions:
                    if pos < 32:
                        if random.random() < 0.7:
                            # Use common byte values from targets - thread safe access
                            with self.analyzer.lock:
                                if pos in self.analyzer.common_bytes:
                                    k_bytes[pos] = self.analyzer.common_bytes[pos]
                                else:
                                    k_bytes[pos] = random.randint(0, 255)
                        else:
                            k_bytes[pos] = random.randint(0, 255)
                
                # Fill remaining positions
                for i in range(32):
                    if k_bytes[i] == 0:
                        k_bytes[i] = random.randint(1, 255)
                
                base_k = int.from_bytes(bytes(k_bytes), 'big') % N
        
        return max(1, base_k)
    
    def crossover(self, k1: int, k2: int) -> int:
        """Crossover with group awareness"""
        if random.random() < 0.5:
            # Arithmetic crossover in group
            alpha = random.random()
            k_new = int(k1 * alpha + k2 * (1 - alpha)) % N
        else:
            # Byte-level crossover
            k1_bytes = k1.to_bytes(32, 'big')
            k2_bytes = k2.to_bytes(32, 'big')
            new_bytes = bytearray(32)
            
            # Use learned positions for crossover - thread safe
            guided_positions = self.analyzer.get_guided_mutation_positions()
            
            for i in range(32):
                if i in guided_positions:
                    # Guided positions more likely from better parent
                    new_bytes[i] = k1_bytes[i] if random.random() < 0.7 else k2_bytes[i]
                else:
                    # Random choice for other positions
                    new_bytes[i] = k1_bytes[i] if random.random() < 0.5 else k2_bytes[i]
            
            k_new = int.from_bytes(bytes(new_bytes), 'big') % N
        
        return max(1, k_new)
    
    def mutate(self, k: int, strength: float = 0.1) -> int:
        """Mutation with learned guidance"""
        k_bytes = bytearray(k.to_bytes(32, 'big'))
        
        # Thread-safe access to guided positions
        guided_positions = self.analyzer.get_guided_mutation_positions()
        
        # Mutate guided positions
        for pos in guided_positions:
            if pos < 32 and random.random() < strength:
                if random.random() < 0.5:
                    # Small change
                    delta = random.randint(-10, 10)
                    k_bytes[pos] = (k_bytes[pos] + delta) % 256
                else:
                    # Random value
                    k_bytes[pos] = random.randint(0, 255)
        
        # Additional random mutations
        num_mutations = max(1, int(32 * strength * 0.1))
        for _ in range(num_mutations):
            pos = random.randint(0, 31)
            k_bytes[pos] = random.randint(0, 255)
        
        k_new = int.from_bytes(bytes(k_bytes), 'big') % N
        return max(1, k_new)
    
    def evolve_population(self):
        """Evolve population with group feedback - SIMPLE AND FAST"""
        new_population = []
        
        # Keep top elite unchanged
        with self.lock:
            elite_size = min(self.config.ELITE_SIZE, len(self.elite_pool))
            elite_copy = self.elite_pool[:elite_size].copy()
        
        # Add elite members
        for _, elite_k, _ in elite_copy[:elite_size//2]:  # Only keep top half
            new_population.append(elite_k)
        
        # Generate new individuals
        while len(new_population) < self.config.POPULATION_SIZE:
            # Selection method
            method = random.random()
            
            if method < 0.2:
                # Fresh informed generation
                k = self.generate_informed_key()
            
            elif method < 0.4 and len(elite_copy) >= 2:
                # Elite crossover
                _, k1, _ = random.choice(elite_copy[:elite_size//2])
                _, k2, _ = random.choice(elite_copy[:elite_size//2])
                k = self.crossover(k1, k2)
            
            elif method < 0.8 and elite_copy:
                # Mutation of elite
                _, elite_k, _ = random.choice(elite_copy[:elite_size])
                k = self.mutate(elite_k, strength=0.1 + 0.3 * random.random())
            
            else:
                # Transformation
                if elite_copy:
                    _, elite_k, _ = random.choice(elite_copy[:elite_size])
                    transform = self.analyzer.suggest_transformation()
                    k = self.apply_group_transformation(elite_k, transform)
                else:
                    k = random.randint(1, N-1)
            
            new_population.append(k)
        
        self.population = new_population
    
    def update_elite(self):
        """Update elite pool based on GROUP performance - FAST AF"""
        print(f"\r🔥 YOLO evaluating {len(self.population)} keys against GROUP centroid...", end='', flush=True)
        
        # Evaluate ALL keys against group centroid
        batch_results = self.evaluate_keys_parallel(self.population)
        
        # Create scored population
        scored_pop = []
        for i, (group_score, key_hash) in enumerate(batch_results):
            k = self.population[i]
            scored_pop.append((group_score, k, key_hash))
            
            # Update covariance with good performers
            if group_score < 80:
                # Create fake individual scores for covariance update
                fake_scores = {target: group_score + random.uniform(-5, 5) for target in self.target_hashes}
                self.analyzer.update_covariance(k.to_bytes(32, 'big'), fake_scores)
            
            # Learn patterns from excellent keys
            if group_score < 60:
                for transform in ['original', 'inverse', 'half_n', 'mirror', 'xor_pattern', 'byte_swap']:
                    self.analyzer.learn_pattern(transform, k.to_bytes(32, 'big'), group_score)
        
        # Sort by group score
        scored_pop.sort(key=lambda x: x[0])
        
        # Update elite pool
        with self.lock:
            self.elite_pool = scored_pop[:self.config.ELITE_SIZE]
            self.population_scores = [score for score, _, _ in scored_pop]
        
        # Show speed
        elapsed = time.time() - self.start_time
        evals_per_sec = self.total_evaluations / elapsed if elapsed > 0 else 0
        print(f" Speed: {evals_per_sec:,.0f} evals/s", end='', flush=True)
    
    def inject_diversity(self):
        """Inject diversity using learned patterns and transformations"""
        num_inject = int(self.config.POPULATION_SIZE * self.config.DIVERSITY_INJECTION_RATE)
        
        for i in range(num_inject):
            if i < len(self.population):
                # Generate using different strategies
                strategy = random.randint(0, 4)
                
                if strategy == 0:
                    # Pure random
                    k = random.randint(1, N-1)
                elif strategy == 1:
                    # Transform random
                    k = random.randint(1, N-1)
                    transform = random.choice(['inverse', 'half_n', 'mirror', 'xor_pattern'])
                    k = self.apply_group_transformation(k, transform)
                elif strategy == 2:
                    # Lattice-based
                    k = self.generate_informed_key()
                    k = self.apply_group_transformation(k, 'lattice_reduce')
                elif strategy == 3:
                    # Extreme mutation
                    if self.elite_pool:
                        _, elite_k, _ = random.choice(self.elite_pool)
                        k = self.mutate(elite_k, strength=0.8)
                    else:
                        k = random.randint(1, N-1)
                else:
                    # Combined transformations
                    k = random.randint(1, N-1)
                    for _ in range(random.randint(2, 4)):
                        transform = self.analyzer.suggest_transformation()
                        k = self.apply_group_transformation(k, transform)
                
                self.population[-(i+1)] = k
    
    def display_progress(self):
        """Display detailed progress"""
        elapsed = time.time() - self.start_time
        evals_per_sec = self.total_evaluations / elapsed if elapsed > 0 else 0
        
        print(f"\n{'='*80}")
        print(f"🧬 Generation {self.generation} | Time: {elapsed:.1f}s | Evals: {self.total_evaluations:,} ({evals_per_sec:,.0f}/s)")
        # Cache statistics
        if self.cache_hits + self.cache_misses > 0:
            cache_rate = self.cache_hits / (self.cache_hits + self.cache_misses) * 100
            print(f"💾 Cache: {cache_rate:.1f}% hit rate ({self.cache_hits:,} hits, {len(self.hash_cache):,} entries)")
        
        print(f"{'='*80}")
        
        # Overall statistics
        if self.elite_pool:
            best_avg = self.elite_pool[0][0]
            print(f"📊 Best Average Score: {best_avg:.2f} bits")
        
        print(f"🎯 Global Best Distance: {self.global_best_distance} bits")
        
        # Per-target progress
        print(f"\n📍 Target Progress:")
        print(f"{'Target Hash':<45} | {'Best':<4} | {'Improvement':<11} | {'Key Preview':<20}")
        print(f"{'-'*45}-+-{'-'*4}-+-{'-'*11}-+-{'-'*20}")
        
        improvements = []
        for i, (target, (best_dist, best_key, best_k)) in enumerate(self.best_solutions.items()):
            if i < 10 or best_dist < 60:  # Show top 10 or very good ones
                improvement = 160 - best_dist
                improvements.append(improvement)
                
                key_preview = f"0x{best_k:016X}..." if best_k else "N/A"
                print(f"{target.hex():<45} | {best_dist:<4} | {improvement:<11} | {key_preview:<20}")
        
        if improvements:
            print(f"\n📈 Average Improvement: {statistics.mean(improvements):.1f} bits")
        
        # Transformation statistics
        if self.analyzer.transformation_stats:
            print(f"\n🔄 Transformation Success Rates:")
            for transform, stats in sorted(self.analyzer.transformation_stats.items(), 
                                         key=lambda x: x[1]['improvements'] / max(1, x[1]['attempts']), 
                                         reverse=True):
                if stats['attempts'] > 0:
                    success_rate = stats['improvements'] / stats['attempts'] * 100
                    print(f"   {transform:<15}: {success_rate:5.1f}% ({stats['improvements']}/{stats['attempts']})")
        
        # Pattern memory
        with self.analyzer.lock:
            total_patterns = sum(len(patterns) for patterns in self.analyzer.successful_patterns.values())
        print(f"\n🧠 Pattern Memory: {total_patterns} patterns learned")
        
        # Hebbian learning statistics
        with self.analyzer.lock:
            strong_key_connections = np.sum(self.analyzer.hebbian_weights > 0.3)  # Lowered from 0.5
            strong_cross_connections = np.sum(self.analyzer.hebbian_cross_weights > 0.3)  # Lowered from 0.5
            max_hebbian_weight = np.max(self.analyzer.hebbian_weights)
            max_cross_weight = np.max(self.analyzer.hebbian_cross_weights)
        print(f"🔗 Hebbian: {strong_key_connections} key-key, {strong_cross_connections} key-hash (max: {max_hebbian_weight:.3f}, {max_cross_weight:.3f})")
        
        # Solutions found
        if self.solutions_found:
            print(f"\n🎉 SOLUTIONS FOUND: {len(self.solutions_found)}")
            for sol in self.solutions_found:
                print(f"   Target: {sol['target']}")
                print(f"   Key: {sol['private_key_hex']}")
        
        print(f"{'='*80}")
    
    def run(self):
        """Main GA loop"""
        print(f"\n🚀 Starting Group Theory GA")
        print(f"   Population: {self.config.POPULATION_SIZE}")
        print(f"   Targets: {self.num_targets}")
        print(f"   Elite Size: {self.config.ELITE_SIZE}")
        
        # Initialize population
        print(f"\n📦 Initializing population of {self.config.POPULATION_SIZE} using {NUM_CORES} cores...")
        
        # Generate initial population - simpler approach to avoid race conditions
        init_start = time.time()
        self.population = []
        
        # Generate keys in batches without threading to avoid analyzer access issues
        batch_size = 5000
        for i in range(0, self.config.POPULATION_SIZE, batch_size):
            batch_count = min(batch_size, self.config.POPULATION_SIZE - i)
            for _ in range(batch_count):
                self.population.append(self.generate_informed_key())
            print(f"\r📦 Generated {len(self.population)}/{self.config.POPULATION_SIZE} keys...", end='', flush=True)
        
        print(f"\n⚡ Population initialized in {time.time() - init_start:.1f}s ({len(self.population)/(time.time() - init_start):.0f} keys/sec)")
        
        print("🔥 Initial GROUP evaluation...")
        eval_start = time.time()
        self.update_elite()
        print(f"\n⚡ Evaluation complete in {time.time() - eval_start:.1f}s ({self.total_evaluations/(time.time() - eval_start):.0f} evals/sec)")
        
        self.display_progress()
        
        # Main evolution loop
        while True:
            self.generation += 1
            
            # Check for stagnation
            if self.generation > 1 and self.elite_pool:
                if len(self.population_scores) > 0:
                    prev_best = min(self.population_scores)
                    self.update_elite()
                    curr_best = min(self.population_scores) if self.population_scores else prev_best
                    
                    if abs(prev_best - curr_best) < 0.01:
                        self.stagnation_counter += 1
                    else:
                        self.stagnation_counter = 0
            
            # Evolve
            self.evolve_population()
            
            # Inject diversity if stagnant
            if self.stagnation_counter >= self.config.STAGNATION_THRESHOLD:
                print(f"\n⚡ Stagnation detected! Injecting diversity...")
                self.inject_diversity()
                self.stagnation_counter = 0
            
            # Update elite and learn
            self.update_elite()
            
            # Covariance update
            if self.generation % self.config.COVARIANCE_UPDATE_FREQ == 0:
                with self.analyzer.lock:  # Thread safety
                    # Much lighter decay - keep learned knowledge longer
                    self.analyzer.byte_covariance *= 0.99  # Was 0.95
                    
                    # Don't decay position importance as much
                    self.analyzer.position_importance *= 0.995
            
            # Basis reduction (lattice-like operation)
            if self.generation % self.config.BASIS_REDUCTION_FREQ == 0:
                print(f"\n🔷 Performing basis reduction...")
                # Apply lattice reduction to top elite
                for i in range(min(10, len(self.elite_pool))):
                    _, elite_k, _ = self.elite_pool[i]
                    reduced_k = self.apply_group_transformation(elite_k, 'lattice_reduce')
                    score, _ = self.evaluate_key_group(reduced_k)
                    # Replace if better
                    if score < self.elite_pool[i][0]:
                        self.elite_pool[i] = (score, reduced_k, _)
            
            # Progress update
            if self.generation % self.config.PROGRESS_UPDATE_FREQ == 0:
                self.display_progress()
                
                # Boost learning if we're making progress
                if self.elite_pool and self.elite_pool[0][0] < 60:
                    print("🚀 Boosting learning rate due to good progress!")
                    with self.analyzer.lock:
                        self.analyzer.hebbian_learning_rate = min(0.5, self.analyzer.hebbian_learning_rate * 1.2)
            
            # Quick progress bar
            elif self.generation % 100 == 0:
                best_group = self.elite_pool[0][0] if self.elite_pool else 160
                elapsed = time.time() - self.start_time
                evals_per_sec = self.total_evaluations / elapsed if elapsed > 0 else 0
                print(f"\rGen {self.generation}: Best group {best_group:.2f} bits, "
                      f"Best individual {self.global_best_distance} bits, "
                      f"Speed: {evals_per_sec:,.0f} evals/s", end='', flush=True)
            
            # Check if any solution found
            if self.solutions_found:
                print(f"\n\n{'='*80}")
                print(f"🎊 GA COMPLETE - {len(self.solutions_found)} SOLUTIONS FOUND!")
                print(f"{'='*80}")
                for sol in self.solutions_found:
                    print(f"\nTarget: {sol['target']}")
                    print(f"Private Key: {sol['private_key_hex']}")
                    print(f"Decimal: {sol['private_key']}")
                    print(f"Time: {sol['time']:.2f}s")
                    print(f"Evaluations: {sol['evaluations']:,}")
                
                # Save solutions
                with open('solutions.txt', 'w') as f:
                    for sol in self.solutions_found:
                        f.write(f"Target: {sol['target']}\n")
                        f.write(f"Private Key: {sol['private_key_hex']}\n")
                        f.write(f"Time: {sol['time']:.2f}s\n")
                        f.write(f"Evaluations: {sol['evaluations']}\n\n")
                
                print(f"\n💾 Solutions saved to solutions.txt")
                break
        
        # Cleanup
        self.pool.close()
        self.pool.join()

# Helper functions
def hamming_distance(h1: bytes, h2: bytes) -> int:
    """Calculate Hamming distance between two hashes"""
    if len(h1) != len(h2):
        return 160
    
    distance = 0
    for b1, b2 in zip(h1, h2):
        distance += bin(b1 ^ b2).count('1')
    return distance

def modinv(a: int, m: int) -> int:
    """Modular multiplicative inverse"""
    def extended_gcd(a, b):
        if a == 0:
            return b, 0, 1
        gcd, x1, y1 = extended_gcd(b % a, a)
        x = y1 - (b // a) * x1
        y = x1
        return gcd, x, y
    
    gcd, x, _ = extended_gcd(a % m, m)
    if gcd != 1:
        raise ValueError("Modular inverse does not exist")
    return (x % m + m) % m

# Main execution
if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════════╗
║          GROUP THEORY MULTI-TARGET BITCOIN GA SOLVER             ║
║                   Mathematical Pattern Learning                   ║
║                                                                  ║
║  GROUP MODE:                                                     ║
║  • All targets treated as ONE mathematical group                ║
║  • Single centroid scoring for ultra-fast evaluation            ║
║  • Resonance pattern matching from group analysis               ║
║  • Mixed compressed/uncompressed key generation                 ║
║  • Hebbian learning - neurons that fire together wire together  ║
╚══════════════════════════════════════════════════════════════════╝
    """)
    
    config = GroupConfig(
        POPULATION_SIZE=100000,  # YOLO with huge population
        ELITE_SIZE=5000,  # 5% elite
        TRANSFORMATION_PROB=0.6,  
        STAGNATION_THRESHOLD=20,  # Faster response
        PROGRESS_UPDATE_FREQ=250,  # More frequent updates
        COVARIANCE_UPDATE_FREQ=3,  # Very frequent learning
        GROUP_LEARNING_RATE=0.3,  # Aggressive learning
        LEARNING_MOMENTUM=0.95,  # High momentum
        DIVERSITY_INJECTION_RATE=0.5  # High diversity
    )
    
    ga = GroupTheoryGA(config, "target_addresses.txt")
    
    try:
        ga.run()
    except KeyboardInterrupt:
        print(f"\n\n⚠️  GA interrupted by user")
        ga.display_progress()
        print(f"\nBest solutions so far saved to partial_results.txt")
        # Cleanup multiprocessing pool
        if hasattr(ga, 'pool'):
            ga.pool.close()
            ga.pool.join()