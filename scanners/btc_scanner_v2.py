#!/usr/bin/env python3
"""
Bitcoin Private Key → Hash160 as Byte-Level SAT Problem using FF1 GA
32 variables (private key bytes) → 20 clauses (hash160 bytes)
Simplified but still cryptographically hard!
"""

import time
import random
import statistics
import numpy as np
from typing import List, Tuple, Dict, Callable
from dataclasses import dataclass
import threading
from multiprocessing import Value, Array
import secrets
import hashlib

# Import Bitcoin crypto operations
try:
    from ecdsa import SECP256k1, SigningKey
    from Crypto.Hash import RIPEMD160
except ImportError:
    print("Installing required crypto libraries...")
    import subprocess
    import sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "ecdsa", "pycryptodome"])
    from ecdsa import SECP256k1, SigningKey
    from Crypto.Hash import RIPEMD160

@dataclass
class ByteSATConfig:
    """Configuration for byte-level Bitcoin SAT solver"""
    K_POOL: int = 10000                   # Population size
    ELITE_SIZE: int = 500                 # Elite pool size
    
    MUTATION_STRENGTH: float = 0.7
    MUTATION_DECAY: float = 0.96
    MUTATION_INCREASE: float = 1.4
    MUTATION_MIN: float = 0.2
    MUTATION_MAX: float = 1.5
    
    STAGNATION_ROUNDS: int = 5
    DIVERSITY_INJECTION_RATE: float = 0.5
    
    # Byte position learning
    POSITION_LEARNING_RATE: float = 0.1
    POSITION_DECAY: float = 0.97
    GLOBAL_WEIGHT_DECAY: float = 0.995
    MIN_POSITION_WEIGHT: float = 0.1
    MAX_POSITION_WEIGHT: float = 0.9
    
    MAX_ROUNDS: int = 2000000000
    
    # Simplified: byte-level
    N_VARS: int = 32      # Private key bytes
    N_CLAUSES: int = 20   # Hash160 bytes

class ByteLevelBlackBox:
    """The 'black box' that converts 32 byte vars to 20 byte outputs"""
    
    @staticmethod
    def evaluate_assignment(key_bytes: bytes) -> bytes:
        """Convert 32-byte private key to 20-byte hash160"""
        if len(key_bytes) != 32:
            return b'\x00' * 20
        
        # Check valid private key
        priv_int = int.from_bytes(key_bytes, 'big')
        if priv_int == 0 or priv_int >= SECP256k1.order:
            return b'\x00' * 20
        
        try:
            # ECC: private key -> public key
            sk = SigningKey.from_string(key_bytes, curve=SECP256k1)
            vk = sk.verifying_key
            
            # Get compressed public key
            point = vk.pubkey.point
            x = point.x()
            y = point.y()
            prefix = 0x02 if (y % 2 == 0) else 0x03
            pubkey_compressed = bytes([prefix]) + x.to_bytes(32, 'big')
            
            # SHA256
            sha256_hash = hashlib.sha256(pubkey_compressed).digest()
            
            # RIPEMD160
            h = RIPEMD160.new()
            h.update(sha256_hash)
            return h.digest()
            
        except Exception:
            return b'\x00' * 20

class ByteAdaptiveManager:
    """Manages byte-level adaptive learning"""
    
    def __init__(self, config: ByteSATConfig):
        self.config = config
        
        # Byte-level weights and statistics
        self.byte_weights = np.ones(32, dtype=np.float32)
        self.byte_value_frequency = [{} for _ in range(32)]  # Position -> {value: success_count}
        self.byte_performance = np.zeros(32, dtype=np.float32)
        
        # Output byte correlations
        self.io_correlation = np.zeros((32, 20), dtype=np.float32)  # input_byte -> output_byte
        
        # Successful patterns
        self.successful_patterns = {}  # (start_pos, length) -> pattern_bytes
        self.pattern_sizes = [2, 3, 4, 8, 16]
        
        self.generation_count = 0
        self.lock = threading.RLock()
        
        print(f"   🧠 Byte-level Manager initialized")
        print(f"      Variables: 32 bytes (private key)")
        print(f"      Clauses: 20 bytes (hash160)")
    
    def generate_adaptive_key(self) -> bytes:
        """Generate private key using byte-level patterns"""
        with self.lock:
            self.generation_count += 1
            
            key_bytes = bytearray(32)
            
            if random.random() < 0.7 and any(self.byte_value_frequency):
                # Pattern-guided generation
                for i in range(32):
                    weight = self.byte_weights[i]
                    
                    if random.random() < weight and self.byte_value_frequency[i]:
                        # Use successful byte values
                        values = list(self.byte_value_frequency[i].items())
                        values.sort(key=lambda x: x[1], reverse=True)
                        
                        if random.random() < 0.6 and values:
                            # Use best value
                            key_bytes[i] = values[0][0]
                        else:
                            # Weighted random from successful values
                            byte_vals = [v[0] for v in values]
                            weights = [v[1] for v in values]
                            key_bytes[i] = random.choices(byte_vals, weights=weights)[0]
                    else:
                        # Exploration
                        if random.random() < 0.3:
                            # Common patterns
                            patterns = [0x00, 0x01, 0xFF, 0x55, 0xAA, 0x0F, 0xF0,
                                      0x11, 0x22, 0x44, 0x88]
                            key_bytes[i] = random.choice(patterns)
                        else:
                            key_bytes[i] = random.randint(0, 255)
                
                # Apply successful multi-byte patterns
                if self.successful_patterns and random.random() < 0.5:
                    pattern_item = random.choice(list(self.successful_patterns.items()))
                    (start_pos, length), pattern = pattern_item
                    if start_pos + length <= 32:
                        key_bytes[start_pos:start_pos+length] = pattern
            else:
                # Pure random
                key_bytes = bytearray(secrets.token_bytes(32))
            
            # Ensure valid private key
            key_int = int.from_bytes(bytes(key_bytes), 'big')
            if key_int == 0 or key_int >= SECP256k1.order:
                key_int = (key_int % (SECP256k1.order - 1)) + 1
                return key_int.to_bytes(32, 'big')
            
            return bytes(key_bytes)
    
    def learn_from_improvement(self, old_key: bytes, new_key: bytes, 
                              old_score: int, new_score: int,
                              byte_matches: List[int]):
        """Learn which byte changes led to improvement"""
        if new_score >= old_score:
            return
        
        improvement = (old_score - new_score) / old_score if old_score > 0 else 1.0
        
        with self.lock:
            # Learn byte importance
            for i in range(32):
                if old_key[i] != new_key[i]:
                    # This byte change contributed
                    learning_factor = improvement * self.config.POSITION_LEARNING_RATE
                    self.byte_weights[i] = min(
                        self.config.MAX_POSITION_WEIGHT,
                        self.byte_weights[i] + learning_factor
                    )
                    self.byte_performance[i] += improvement
                    
                    # Track successful byte values
                    byte_val = new_key[i]
                    if byte_val not in self.byte_value_frequency[i]:
                        self.byte_value_frequency[i][byte_val] = 0
                    self.byte_value_frequency[i][byte_val] += improvement
                    
                    # Update I/O correlations
                    for matched_output in byte_matches:
                        self.io_correlation[i, matched_output] += improvement * 0.2
            
            # Learn multi-byte patterns
            if improvement > 0.1:
                for size in self.pattern_sizes:
                    for start in range(33 - size):
                        pattern = new_key[start:start+size]
                        key = (start, size)
                        self.successful_patterns[key] = pattern
            
            # Limit stored patterns
            if len(self.successful_patterns) > 100:
                # Keep best 100 patterns
                items = list(self.successful_patterns.items())
                random.shuffle(items)
                self.successful_patterns = dict(items[:100])
            
            # Limit byte value frequencies
            for i in range(32):
                if len(self.byte_value_frequency[i]) > 20:
                    # Keep top 20 values
                    items = list(self.byte_value_frequency[i].items())
                    items.sort(key=lambda x: x[1], reverse=True)
                    self.byte_value_frequency[i] = dict(items[:20])
    
    def apply_decay(self):
        """Apply weight decay"""
        with self.lock:
            self.byte_weights *= self.config.GLOBAL_WEIGHT_DECAY
            self.byte_weights = np.maximum(self.config.MIN_POSITION_WEIGHT, self.byte_weights)
            
            # Decay byte value frequencies
            for i in range(32):
                for byte_val in list(self.byte_value_frequency[i].keys()):
                    self.byte_value_frequency[i][byte_val] *= 0.99
                    if self.byte_value_frequency[i][byte_val] < 0.01:
                        del self.byte_value_frequency[i][byte_val]

class ByteSATEngine:
    """Byte-level SAT solver engine"""
    
    def __init__(self, config: ByteSATConfig):
        self.config = config
        self.manager = ByteAdaptiveManager(config)
        self.black_box = ByteLevelBlackBox()
        
        # Atomics
        self.best_score = Value('i', 20, lock=True)  # Max 20 wrong bytes
        self.evaluations = Value('L', 0, lock=True)
        self.improvements = Value('L', 0, lock=True)
        self.best_key = Array('B', 32, lock=True)
        self.mutation_strength = Value('f', config.MUTATION_STRENGTH, lock=True)
        
        # Population
        self.population = []
        self.scores = []
        self.elite_keys = []
        self.elite_scores = []
        
        self.target_hash160 = None
    
    def evaluate_key(self, private_key: bytes) -> Tuple[int, List[int]]:
        """Evaluate private key - count wrong bytes"""
        with self.evaluations.get_lock():
            self.evaluations.value += 1
        
        # Get hash160
        output_hash160 = self.black_box.evaluate_assignment(private_key)
        
        # Count wrong bytes (our "unsatisfied clauses")
        wrong_bytes = 0
        matching_bytes = []
        
        for i in range(20):
            if output_hash160[i] != self.target_hash160[i]:
                wrong_bytes += 1
            else:
                matching_bytes.append(i)
        
        # Update best if improved
        with self.best_score.get_lock():
            if wrong_bytes < self.best_score.value:
                self.best_score.value = wrong_bytes
                with self.improvements.get_lock():
                    self.improvements.value += 1
                with self.best_key.get_lock():
                    for i, byte_val in enumerate(private_key[:32]):
                        self.best_key[i] = byte_val
        
        return wrong_bytes, matching_bytes
    
    def mutate_key(self, key: bytes, strength: float) -> bytes:
        """Byte-level mutations"""
        mutated = bytearray(key)
        
        # Number of bytes to mutate
        num_mutations = max(1, int(32 * strength * 0.2))
        
        for _ in range(num_mutations):
            pos = random.randint(0, 31)
            
            # Weight-based mutation
            if random.random() < self.manager.byte_weights[pos] * strength:
                mutation_type = random.random()
                
                if mutation_type < 0.4 and self.manager.byte_value_frequency[pos]:
                    # Use successful value
                    values = list(self.manager.byte_value_frequency[pos].keys())
                    mutated[pos] = random.choice(values)
                elif mutation_type < 0.6:
                    # Small delta
                    delta = random.randint(-10, 10)
                    mutated[pos] = (mutated[pos] + delta) & 0xFF
                elif mutation_type < 0.8:
                    # Bit flip
                    bit = random.randint(0, 7)
                    mutated[pos] ^= (1 << bit)
                else:
                    # Random byte
                    mutated[pos] = random.randint(0, 255)
        
        # Pattern mutations
        if self.manager.successful_patterns and random.random() < strength * 0.5:
            (start, length), pattern = random.choice(list(self.manager.successful_patterns.items()))
            if start + length <= 32:
                mutated[start:start+length] = pattern
        
        # Byte swaps
        if random.random() < strength * 0.3:
            pos1 = random.randint(0, 31)
            pos2 = random.randint(0, 31)
            mutated[pos1], mutated[pos2] = mutated[pos2], mutated[pos1]
        
        # Ensure valid
        key_int = int.from_bytes(bytes(mutated), 'big')
        if key_int == 0 or key_int >= SECP256k1.order:
            key_int = (key_int % (SECP256k1.order - 1)) + 1
            return key_int.to_bytes(32, 'big')
        
        return bytes(mutated)
    
    def crossover(self, parent1: bytes, parent2: bytes) -> bytes:
        """Byte-level crossover"""
        child = bytearray(32)
        
        for i in range(32):
            weight = self.manager.byte_weights[i]
            
            # Weighted inheritance
            if random.random() < weight:
                # Check which parent has better byte value
                p1_score = self.manager.byte_value_frequency[i].get(parent1[i], 0)
                p2_score = self.manager.byte_value_frequency[i].get(parent2[i], 0)
                
                if p1_score > p2_score:
                    child[i] = parent1[i]
                elif p2_score > p1_score:
                    child[i] = parent2[i]
                else:
                    child[i] = parent1[i] if random.random() < 0.5 else parent2[i]
            else:
                # Random inheritance
                child[i] = parent1[i] if random.random() < 0.5 else parent2[i]
        
        # Ensure valid
        key_int = int.from_bytes(bytes(child), 'big')
        if key_int == 0 or key_int >= SECP256k1.order:
            key_int = (key_int % (SECP256k1.order - 1)) + 1
            return key_int.to_bytes(32, 'big')
        
        return bytes(child)
    
    def inject_diversity(self):
        """Inject fresh keys"""
        num_inject = int(len(self.population) * self.config.DIVERSITY_INJECTION_RATE)
        indices = list(range(len(self.population)))
        indices.sort(key=lambda i: self.scores[i], reverse=True)  # Worst first
        
        for idx in indices[:num_inject]:
            fresh_key = self.manager.generate_adaptive_key()
            score, _ = self.evaluate_key(fresh_key)
            self.population[idx] = fresh_key
            self.scores[idx] = score
    
    def run_byte_sat(self, target_hash160: bytes) -> Dict:
        """Run byte-level SAT solver"""
        if len(target_hash160) != 20:
            return {'error': 'Target must be 20 bytes'}
        
        self.target_hash160 = target_hash160
        print(f"   Target: {target_hash160.hex()}")
        print(f"   This represents 20 'clauses' (output byte constraints)")
        
        start_time = time.time()
        
        # Initialize population
        print(f"\n   Initializing population of {self.config.K_POOL}...")
        self.population = []
        self.scores = []
        
        for i in range(self.config.K_POOL):
            key = self.manager.generate_adaptive_key()
            score, _ = self.evaluate_key(key)
            self.population.append(key)
            self.scores.append(score)
            
            if i % 1000 == 0:
                print(f"      Generated {i+1}/{self.config.K_POOL} keys...")
        
        best_score = min(self.scores)
        print(f"   Initial best: {20 - best_score}/20 bytes match")
        
        # Evolution loop
        stagnation = 0
        last_best = best_score
        
        for round_num in range(self.config.MAX_ROUNDS):
            # Current stats
            with self.best_score.get_lock():
                current_best = self.best_score.value
            with self.mutation_strength.get_lock():
                current_mutation = self.mutation_strength.value
            
            if round_num % 10 == 0:
                matching = 20 - current_best
                print(f"   Round {round_num}: {matching}/20 bytes match "
                      f"({current_best} wrong), mutation={current_mutation:.3f}")
            
            # Check for solution
            if current_best == 0:
                print(f"   ✅ SOLUTION FOUND! All 20 bytes match!")
                break
            
            # Evolution step
            new_population = []
            new_scores = []
            
            # Sort current population
            sorted_indices = sorted(range(len(self.scores)), key=lambda i: self.scores[i])
            
            # Keep elite
            elite_count = self.config.ELITE_SIZE // 2
            for i in range(elite_count):
                idx = sorted_indices[i]
                new_population.append(self.population[idx])
                new_scores.append(self.scores[idx])
            
            # Track elite
            self.elite_keys = [self.population[i] for i in sorted_indices[:self.config.ELITE_SIZE]]
            self.elite_scores = [self.scores[i] for i in sorted_indices[:self.config.ELITE_SIZE]]
            
            # Generate offspring
            while len(new_population) < self.config.K_POOL:
                # Tournament selection
                tournament_size = 7
                tournament = random.sample(range(len(self.population)), tournament_size)
                parent1_idx = min(tournament, key=lambda i: self.scores[i])
                
                tournament = random.sample(range(len(self.population)), tournament_size)
                parent2_idx = min(tournament, key=lambda i: self.scores[i])
                
                parent1 = self.population[parent1_idx]
                parent2 = self.population[parent2_idx]
                
                # Crossover
                if random.random() < 0.8:
                    child = self.crossover(parent1, parent2)
                else:
                    child = parent1 if self.scores[parent1_idx] < self.scores[parent2_idx] else parent2
                
                # Mutation
                old_score, _ = self.evaluate_key(child)
                mutated = self.mutate_key(child, current_mutation)
                new_score, matching_bytes = self.evaluate_key(mutated)
                
                # Learning
                if new_score < old_score:
                    self.manager.learn_from_improvement(child, mutated, old_score, new_score, matching_bytes)
                
                new_population.append(mutated)
                new_scores.append(new_score)
            
            self.population = new_population
            self.scores = new_scores
            
            # Apply decay
            self.manager.apply_decay()
            
            # Stagnation handling
            if current_best == last_best:
                stagnation += 1
                if stagnation >= self.config.STAGNATION_ROUNDS:
                    # Increase mutation
                    with self.mutation_strength.get_lock():
                        self.mutation_strength.value = min(
                            self.config.MUTATION_MAX,
                            current_mutation * self.config.MUTATION_INCREASE
                        )
                    # Inject diversity
                    self.inject_diversity()
                    print(f"      💉 Injected diversity (stagnation: {stagnation} rounds)")
            else:
                stagnation = 0
                last_best = current_best
                # Decay mutation
                with self.mutation_strength.get_lock():
                    self.mutation_strength.value = max(
                        self.config.MUTATION_MIN,
                        current_mutation * self.config.MUTATION_DECAY
                    )
                print(f"   ⭐ Improvement! {20 - last_best} -> {20 - current_best} bytes match")
        
        # Final results
        elapsed_time = time.time() - start_time
        final_score = self.best_score.value
        total_evals = self.evaluations.value
        improvements = self.improvements.value
        
        with self.best_key.get_lock():
            best_key = bytes(self.best_key[:32])
        
        # Get final hash160
        final_hash160 = self.black_box.evaluate_assignment(best_key)
        
        # Byte-level comparison
        byte_comparison = []
        for i in range(20):
            if final_hash160[i] == self.target_hash160[i]:
                byte_comparison.append(f"✓{final_hash160[i]:02x}")
            else:
                byte_comparison.append(f"✗{final_hash160[i]:02x}")
        
        return {
            'solved': final_score == 0,
            'final_score': final_score,
            'matching_bytes': 20 - final_score,
            'total_evaluations': total_evals,
            'improvements': improvements,
            'time_elapsed': elapsed_time,
            'rounds_completed': round_num + 1,
            'best_key_hex': best_key.hex(),
            'best_key_int': int.from_bytes(best_key, 'big'),
            'best_hash160': final_hash160.hex(),
            'target_hash160': target_hash160.hex(),
            'byte_comparison': byte_comparison,
            'elite_mean': statistics.mean(self.elite_scores) if self.elite_scores else 20,
            'patterns_learned': len(self.manager.successful_patterns),
            'mutation_strength': self.mutation_strength.value
        }

def run_byte_sat_test():
    """Run byte-level Bitcoin SAT test"""
    print("🧬 BITCOIN BYTE-LEVEL SAT SOLVER")
    print("=" * 70)
    print("📊 Model: 32 variables (key bytes) → 20 clauses (hash160 bytes)")
    print("🎯 Black box: ECC + SHA256 + RIPEMD160")
    print("⚡ Simplified but still cryptographically hard!")
    print("=" * 70)
    
    config = ByteSATConfig()
    
    # Generate a random target
    print("\n🎲 Generating random target hash160...")
    true_private_key = secrets.token_bytes(32)
    true_private_int = int.from_bytes(true_private_key, 'big')
    
    # Ensure valid
    if true_private_int >= SECP256k1.order:
        true_private_int = true_private_int % (SECP256k1.order - 1) + 1
        true_private_key = true_private_int.to_bytes(32, 'big')
    
    # Generate target
    target_hash160 = ByteLevelBlackBox.evaluate_assignment(true_private_key)
    
    print(f"   True private key: {true_private_key.hex()}")
    print(f"   Target hash160:   {target_hash160.hex()}")
    
    # Run solver
    print(f"\n🚀 Starting byte-level SAT solver...")
    print(f"   Population: {config.K_POOL}")
    print(f"   Max rounds: {config.MAX_ROUNDS}")
    
    engine = ByteSATEngine(config)
    results = engine.run_byte_sat(target_hash160)
    
    # Print results
    print("\n" + "=" * 70)
    print("📊 RESULTS")
    print("=" * 70)
    
    if results['solved']:
        print("🚨🚨🚨 SOLVED THE BYTE-LEVEL BITCOIN SAT! 🚨🚨🚨")
        print(f"   Found private key: {results['best_key_hex']}")
        print(f"   Produces hash160:  {results['best_hash160']}")
        print(f"   Time: {results['time_elapsed']:.2f}s")
        print(f"   Evaluations: {results['total_evaluations']:,}")
        
        if results['best_key_hex'] == true_private_key.hex():
            print("   ✅ EXACT original private key found!")
        else:
            print("   ⚠️  Different key with same hash160 (collision!)")
    else:
        print(f"❌ Could not solve completely")
        print(f"   Matching: {results['matching_bytes']}/20 bytes")
        print(f"   Wrong: {results['final_score']} bytes")
        print(f"   Time: {results['time_elapsed']:.2f}s")
        print(f"   Evaluations: {results['total_evaluations']:,}")
        print(f"   Improvements: {results['improvements']:,}")
        print(f"   Patterns learned: {results['patterns_learned']}")
        
        # Show byte comparison
        print(f"\n   Byte-level comparison:")
        print(f"   Target: {results['target_hash160']}")
        print(f"   Best:   {' '.join(results['byte_comparison'])}")
        
        # Show best key
        print(f"\n   Best key found: {results['best_key_hex'][:32]}...")
        print(f"                   {results['best_key_hex'][32:]}")
    
    # Performance stats
    print(f"\n📈 Performance:")
    print(f"   Speed: {results['total_evaluations']/results['time_elapsed']:,.0f} evals/sec")
    print(f"   Improvement rate: {results['improvements']/results['rounds_completed']:.2f} per round")
    print(f"   Final mutation strength: {results['mutation_strength']:.3f}")
    
    # Show learned byte weights
    print(f"\n🧠 Learned byte importance (top 10):")
    weights = [(i, engine.manager.byte_weights[i]) for i in range(32)]
    weights.sort(key=lambda x: x[1], reverse=True)
    for i, (pos, weight) in enumerate(weights[:10]):
        print(f"   Byte {pos:2d}: {weight:.3f}")
    
    return results

if __name__ == "__main__":
    results = run_byte_sat_test()