#!/usr/bin/env python3
"""
Ultimate Hybrid Cryptanalytic AI for Bitcoin Puzzle #135
REWRITTEN - Clean, Working Version

Requirements: pip install coincurve tensorflow numpy

Target: 16RGFo6hjq9ym6Pj7N5H7L1NR1rVPJyw2v
Public Key: 02145d2611c823a396ef6712ce0f712f09b9b4f3135e3e0aa3230fb9b6d08d1e16
Range: 0x4000000000000000000000000000000000 to 0x7fffffffffffffffffffffffffffffffff
"""

import numpy as np
import time
import random
import threading
import queue
import os
import sys
import math
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime

# Optional imports for better experience
try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

# TensorFlow with minimal logging
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'
import tensorflow as tf
from tensorflow import keras

# Coincurve for fast ECC
from coincurve import PrivateKey, PublicKey

# Secp256k1 constants (manual for compatibility)
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

# Puzzle #135 parameters
TARGET_PUBKEY = "02145d2611c823a396ef6712ce0f712f09b9b4f3135e3e0aa3230fb9b6d08d1e16"
RANGE_START = 0x4000000000000000000000000000000000
RANGE_END = 0x7fffffffffffffffffffffffffffffffff
TARGET_ADDRESS = "16RGFo6hjq9ym6Pj7N5H7L1NR1rVPJyw2v"

@dataclass
class SearchState:
    position: int
    iterations: int
    algorithm: str
    success_rate: float
    path_history: List[int]

class StatusDisplay:
    """Real-time status display"""
    
    def __init__(self):
        self.start_time = time.time()
        self.last_update = 0
        self.update_interval = 3.0
        
    def startup_banner(self):
        print("\n" + "="*80)
        print("🚀 ULTIMATE HYBRID CRYPTANALYTIC AI - BITCOIN PUZZLE #135")
        print("="*80)
        print(f"🎯 Target: {TARGET_ADDRESS}")
        print(f"🔑 Public Key: {TARGET_PUBKEY}")
        print(f"📊 Range: {hex(RANGE_START)} to {hex(RANGE_END)}")
        print(f"🕐 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*80 + "\n")
    
    def log(self, message, level="INFO"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        emoji = "📋" if level == "INFO" else "⚠️" if level == "WARNING" else "🚨"
        print(f"[{timestamp}] {emoji} {message}")
    
    def status(self, component, status, details=""):
        timestamp = datetime.now().strftime("%H:%M:%S")
        emoji = "✅" if status == "OK" else "⚠️" if status == "WARNING" else "❌"
        print(f"[{timestamp}] {emoji} {component}: {status} {details}")
    
    def show_progress(self, desc, total):
        if HAS_TQDM:
            return tqdm(total=total, desc=desc, unit="ops")
        else:
            print(f"📊 {desc}: Starting {total:,} operations...")
            return None
    
    def update_progress(self, pbar, increment=1):
        if pbar and HAS_TQDM:
            pbar.update(increment)
    
    def close_progress(self, pbar):
        if pbar and HAS_TQDM:
            pbar.close()
    
    def print_live_status(self, stats, feedback_system, neural_guide):
        current_time = time.time()
        if current_time - self.last_update < self.update_interval:
            return
        
        self.last_update = current_time
        elapsed = current_time - self.start_time
        
        # Clear screen
        if os.name == 'nt':
            os.system('cls')
        else:
            os.system('clear')
        
        print("🔍 " + "="*70 + " 🔍")
        print("    ULTIMATE HYBRID AI - LIVE STATUS")
        print("🔍 " + "="*70 + " 🔍")
        
        # Runtime stats
        print(f"\n⏱️  RUNTIME: {self.format_time(elapsed)}")
        print(f"🔢 Iterations: {stats['total_iterations']:,}")
        print(f"⚡ Rate: {stats['total_iterations']/elapsed:.1f} iter/sec")
        print(f"🎯 Best Distance: {stats.get('best_distance', float('inf')):,}")
        print(f"📊 Collision Table: {len(stats.get('collision_table', {})):,}")
        
        # Algorithm performance
        print(f"\n📊 ALGORITHM PERFORMANCE:")
        for alg, metrics in feedback_system.performance_metrics.items():
            attempts = metrics['attempts']
            success_rate = (metrics['improvements'] / attempts * 100) if attempts > 0 else 0
            allocation = feedback_system.resource_allocation[alg] * 100
            print(f"   {alg.upper():>8}: {attempts:>8,} ops | {success_rate:>5.1f}% | {allocation:>5.1f}% resources")
        
        # Neural network
        nn_samples = neural_guide.feedback_buffer.qsize()
        nn_perf = "Learning..." if len(neural_guide.performance_history) < 10 else f"{np.mean(neural_guide.performance_history[-50:]):.4f}"
        print(f"\n🧠 NEURAL NETWORK: {nn_samples:,} samples | Performance: {nn_perf}")
        
        print(f"\n💡 Press Ctrl+C to stop")
        print("🔍 " + "="*70 + " 🔍\n")
    
    def format_time(self, seconds):
        if seconds < 60:
            return f"{seconds:.1f}s"
        elif seconds < 3600:
            return f"{seconds/60:.1f}m"
        elif seconds < 86400:
            return f"{seconds/3600:.1f}h"
        else:
            return f"{seconds/86400:.1f}d"

class FastECC:
    """Fast elliptic curve operations using coincurve"""
    
    @staticmethod
    def scalar_mult(k):
        try:
            if k <= 0 or k >= N:
                return None
            return PrivateKey.from_int(k).public_key
        except:
            return None
    
    @staticmethod
    def decompress_pubkey(hex_str):
        try:
            return PublicKey(bytes.fromhex(hex_str))
        except:
            return None
    
    @staticmethod
    def pubkey_to_point(pubkey):
        if not pubkey:
            return None
        try:
            uncompressed = pubkey.format(compressed=False)
            coords = uncompressed[1:]
            x = int.from_bytes(coords[:32], 'big')
            y = int.from_bytes(coords[32:], 'big')
            return (x, y)
        except:
            return None
    
    @staticmethod
    def batch_scalar_mult(k_values):
        results = []
        for k in k_values:
            results.append(FastECC.scalar_mult(k))
        return results

class AdaptiveNeuralGuide:
    """Neural network for search guidance"""
    
    def __init__(self):
        self.model = self._build_model()
        self.feedback_buffer = queue.Queue(maxsize=5000)
        self.performance_history = []
        
    def _build_model(self):
        model = keras.Sequential([
            keras.layers.Dense(256, activation='relu', input_shape=(32,)),
            keras.layers.Dropout(0.2),
            keras.layers.Dense(128, activation='relu'),
            keras.layers.Dense(64, activation='relu'),
            keras.layers.Dense(1, activation='sigmoid')
        ])
        model.compile(optimizer='adam', loss='binary_crossentropy')
        return model
    
    def encode_state(self, state):
        features = []
        # Position features (16 bits)
        pos_bits = [(state.position >> i) & 1 for i in range(16)]
        features.extend(pos_bits)
        
        # Performance features (16 bits)
        perf_features = [
            state.success_rate,
            state.iterations / 100000,
            len(state.path_history) / 100,
            np.mean(state.path_history[-5:]) / RANGE_END if state.path_history else 0
        ]
        perf_features.extend([0] * (16 - len(perf_features)))
        features.extend(perf_features)
        
        return np.array(features, dtype=np.float32)
    
    def predict_direction(self, state):
        try:
            encoded = self.encode_state(state).reshape(1, -1)
            prediction = self.model.predict(encoded, verbose=0)[0][0]
            direction = int((prediction - 0.5) * (RANGE_END - RANGE_START) / 10000)
            confidence = float(prediction)
            return direction, confidence
        except:
            return 0, 0.5
    
    def add_feedback(self, state, success, improvement):
        if not self.feedback_buffer.full():
            self.feedback_buffer.put({
                'state': state,
                'success': success,
                'improvement': improvement
            })
    
    def adaptive_training(self):
        while True:
            if self.feedback_buffer.qsize() >= 16:
                batch_data = []
                batch_labels = []
                
                for _ in range(16):
                    if not self.feedback_buffer.empty():
                        feedback = self.feedback_buffer.get()
                        batch_data.append(self.encode_state(feedback['state']))
                        label = feedback['success'] * 0.8 + feedback['improvement'] * 0.2
                        batch_labels.append([label])
                
                if batch_data:
                    try:
                        X = np.array(batch_data)
                        y = np.array(batch_labels)
                        self.model.fit(X, y, epochs=1, verbose=0, batch_size=8)
                        self.performance_history.append(np.mean(y))
                    except:
                        pass
            
            time.sleep(2)

class AdaptiveFeedbackSystem:
    """Performance tracking and resource allocation"""
    
    def __init__(self, neural_guide):
        self.neural_guide = neural_guide
        self.performance_metrics = {
            'kangaroo': {'attempts': 0, 'improvements': 0, 'avg_time': 0},
            'rho': {'attempts': 0, 'improvements': 0, 'avg_time': 0},
            'bsgs': {'attempts': 0, 'improvements': 0, 'avg_time': 0}
        }
        self.resource_allocation = {'kangaroo': 0.4, 'rho': 0.4, 'bsgs': 0.2}
    
    def update_performance(self, algorithm, improvement, execution_time):
        metrics = self.performance_metrics[algorithm]
        metrics['attempts'] += 1
        
        if improvement > 0:
            metrics['improvements'] += 1
        
        # Update average time
        alpha = 0.1
        metrics['avg_time'] = alpha * execution_time + (1 - alpha) * metrics['avg_time']
        
        # Adaptive allocation
        self._adapt_allocation(algorithm)
    
    def _adapt_allocation(self, algorithm):
        metrics = self.performance_metrics[algorithm]
        if metrics['attempts'] > 10:
            success_rate = metrics['improvements'] / metrics['attempts']
            efficiency = success_rate / (metrics['avg_time'] + 1e-6)
            
            # Simple adaptation
            total_eff = sum(
                self.performance_metrics[alg]['improvements'] / 
                (self.performance_metrics[alg]['avg_time'] * self.performance_metrics[alg]['attempts'] + 1e-6)
                for alg in self.performance_metrics
            )
            
            if total_eff > 0:
                new_allocation = efficiency / total_eff
                alpha = 0.1
                self.resource_allocation[algorithm] = (
                    alpha * new_allocation + (1 - alpha) * self.resource_allocation[algorithm]
                )
        
        # Normalize
        total = sum(self.resource_allocation.values())
        for alg in self.resource_allocation:
            self.resource_allocation[alg] /= total

class GuidedBSGS:
    """BSGS with neural guidance"""
    
    def __init__(self, target_point, neural_guide, status_display):
        self.target_point = target_point
        self.neural_guide = neural_guide
        self.status_display = status_display
        self.baby_steps = {}
        self.giant_steps = {}
        self.precompute_tables()
    
    def precompute_tables(self):
        self.status_display.log("Starting BSGS precomputation...")
        
        # Baby steps - use math.sqrt for large integers
        baby_count = 2**16  # 64K baby steps
        range_size = RANGE_END - RANGE_START
        base_step = int(math.sqrt(float(range_size)) / 1000)  # Convert to float first
        
        self.status_display.log(f"Base step size: {base_step}")
        
        pbar = self.status_display.show_progress("Baby steps", baby_count)
        
        for i in range(baby_count):
            k = RANGE_START + i * base_step
            if RANGE_START <= k <= RANGE_END:
                pubkey = FastECC.scalar_mult(k)
                if pubkey:
                    point = FastECC.pubkey_to_point(pubkey)
                    if point:
                        self.baby_steps[point] = k
            
            if i % 1000 == 0:
                self.status_display.update_progress(pbar, 1000)
        
        self.status_display.close_progress(pbar)
        
        # Giant steps
        giant_count = 2**12  # 4K giant steps
        giant_step = base_step * baby_count
        
        self.status_display.log(f"Giant step size: {giant_step}")
        
        pbar = self.status_display.show_progress("Giant steps", giant_count)
        
        for j in range(giant_count):
            k = RANGE_START + j * giant_step
            if RANGE_START <= k <= RANGE_END:
                pubkey = FastECC.scalar_mult(k)
                if pubkey:
                    point = FastECC.pubkey_to_point(pubkey)
                    if point:
                        self.giant_steps[point] = k
            
            if j % 100 == 0:
                self.status_display.update_progress(pbar, 100)
        
        self.status_display.close_progress(pbar)
        self.status_display.status("BSGS", "OK", f"{len(self.baby_steps)} baby, {len(self.giant_steps)} giant")
    
    def search(self, state):
        direction, confidence = self.neural_guide.predict_direction(state)
        search_start = max(RANGE_START, min(RANGE_END, state.position + direction))
        
        # Check around guided position
        for offset in range(-500, 500):
            k = search_start + offset
            if RANGE_START <= k <= RANGE_END:
                pubkey = FastECC.scalar_mult(k)
                if pubkey:
                    if pubkey.format(compressed=True) == self.target_point.format(compressed=True):
                        return k
                    
                    point = FastECC.pubkey_to_point(pubkey)
                    if point in self.baby_steps:
                        candidate = self.baby_steps[point]
                        candidate_pubkey = FastECC.scalar_mult(candidate)
                        if candidate_pubkey and candidate_pubkey.format(compressed=True) == self.target_point.format(compressed=True):
                            return candidate
        
        return None

class GuidedKangaroo:
    """Kangaroo with neural guidance"""
    
    def __init__(self, kangaroo_id, is_tame, neural_guide):
        self.id = kangaroo_id
        self.is_tame = is_tame
        self.neural_guide = neural_guide
        self.position = self._init_position()
        self.distance = 0
        self.path = [self.position]
    
    def _init_position(self):
        if self.is_tame:
            return RANGE_START + (RANGE_END - RANGE_START) // 2
        else:
            return random.randint(RANGE_START, RANGE_END)
    
    def jump_function(self, pubkey):
        if not pubkey:
            return random.randint(1, 1024)
        
        point = FastECC.pubkey_to_point(pubkey)
        if not point:
            return random.randint(1, 1024)
        
        x, y = point
        base_jump = (x % 1024) + 1
        
        # Neural guidance
        state = SearchState(
            position=self.position,
            iterations=len(self.path),
            algorithm="kangaroo",
            success_rate=0.0,
            path_history=self.path[-5:]
        )
        
        direction, confidence = self.neural_guide.predict_direction(state)
        guided_jump = base_jump + int(direction * confidence / 1000)
        
        return max(1, guided_jump)
    
    def step(self):
        current_pubkey = FastECC.scalar_mult(self.position)
        if not current_pubkey:
            self.position = random.randint(RANGE_START, RANGE_END)
            return self.position, None
        
        jump = self.jump_function(current_pubkey)
        self.position += jump
        self.distance += jump
        
        # Keep in range
        if self.position > RANGE_END:
            self.position = RANGE_START + (self.position - RANGE_START) % (RANGE_END - RANGE_START)
        elif self.position < RANGE_START:
            self.position = RANGE_START
        
        self.path.append(self.position)
        new_pubkey = FastECC.scalar_mult(self.position)
        
        return self.position, new_pubkey

class GuidedRho:
    """Rho with neural guidance"""
    
    def __init__(self, walk_id, neural_guide):
        self.id = walk_id
        self.neural_guide = neural_guide
        self.position = random.randint(RANGE_START, RANGE_END)
        self.path = [self.position]
        self.cycle_detection = {}
    
    def iteration_function(self, pubkey):
        if not pubkey:
            return random.randint(RANGE_START, RANGE_END)
        
        point = FastECC.pubkey_to_point(pubkey)
        if not point:
            return random.randint(RANGE_START, RANGE_END)
        
        x, y = point
        base_iteration = self.position + ((x % 3) + 1)
        
        # Neural guidance
        state = SearchState(
            position=self.position,
            iterations=len(self.path),
            algorithm="rho",
            success_rate=0.0,
            path_history=self.path[-5:]
        )
        
        direction, confidence = self.neural_guide.predict_direction(state)
        guided_iteration = base_iteration + int(direction * confidence / 1000)
        
        return RANGE_START + (guided_iteration - RANGE_START) % (RANGE_END - RANGE_START)
    
    def step(self):
        current_pubkey = FastECC.scalar_mult(self.position)
        if not current_pubkey:
            self.position = random.randint(RANGE_START, RANGE_END)
            return self.position, None
        
        self.position = self.iteration_function(current_pubkey)
        
        # Cycle detection
        if self.position in self.cycle_detection:
            state = SearchState(
                position=self.position,
                iterations=len(self.path),
                algorithm="rho",
                success_rate=0.0,
                path_history=self.path
            )
            direction, _ = self.neural_guide.predict_direction(state)
            self.position = random.randint(RANGE_START, RANGE_END) + direction
            self.position = max(RANGE_START, min(RANGE_END, self.position))
            self.cycle_detection.clear()
        
        self.cycle_detection[self.position] = len(self.path)
        self.path.append(self.position)
        
        new_pubkey = FastECC.scalar_mult(self.position)
        return self.position, new_pubkey

class UltimateHybridSearch:
    """Main search coordinator"""
    
    def __init__(self):
        self.status_display = StatusDisplay()
        self.status_display.startup_banner()
        
        self.status_display.log("Initializing components...")
        self.target_point = FastECC.decompress_pubkey(TARGET_PUBKEY)
        self.target_coords = FastECC.pubkey_to_point(self.target_point)
        
        self.neural_guide = AdaptiveNeuralGuide()
        self.feedback_system = AdaptiveFeedbackSystem(self.neural_guide)
        
        self.bsgs = GuidedBSGS(self.target_point, self.neural_guide, self.status_display)
        self.kangaroos = []
        self.rho_walks = []
        
        self.collision_table = {}
        self.solution_found = False
        self.solution = None
        
        self.stats = {
            'total_iterations': 0,
            'start_time': time.time(),
            'best_distance': float('inf'),
            'collision_table': self.collision_table
        }
        
        self.status_display.status("INIT", "OK", "All components ready")
    
    def init_agents(self):
        self.status_display.log("Creating search agents...")
        
        # Kangaroos
        num_kangaroos = int(500 * self.feedback_system.resource_allocation['kangaroo'])
        for i in range(num_kangaroos):
            is_tame = i < num_kangaroos // 2
            kangaroo = GuidedKangaroo(i, is_tame, self.neural_guide)
            self.kangaroos.append(kangaroo)
        
        # Rho walks
        num_rho = int(500 * self.feedback_system.resource_allocation['rho'])
        for i in range(num_rho):
            rho_walk = GuidedRho(i, self.neural_guide)
            self.rho_walks.append(rho_walk)
        
        self.status_display.status("AGENTS", "OK", f"{len(self.kangaroos)} kangaroos, {len(self.rho_walks)} rho walks")
    
    def check_collision(self, position, pubkey, algorithm):
        if not pubkey:
            return False
        
        # Direct target check
        if pubkey.format(compressed=True) == self.target_point.format(compressed=True):
            self.solution_found = True
            self.solution = position
            self.status_display.log(f"🎉 SOLUTION FOUND by {algorithm}! Key: {hex(position)}")
            return True
        
        # Collision table
        point = FastECC.pubkey_to_point(pubkey)
        if not point:
            return False
        
        point_key = (point[0], point[1])
        if point_key in self.collision_table:
            other_pos, other_alg = self.collision_table[point_key]
            if other_pos != position:
                self.status_display.log(f"Collision: {algorithm} vs {other_alg}")
                return True
        
        self.collision_table[point_key] = (position, algorithm)
        
        # Distance tracking
        if self.target_coords and point:
            target_x = self.target_coords[0]
            distance = abs(point[0] - target_x)
            if distance < self.stats['best_distance']:
                self.stats['best_distance'] = distance
                self.status_display.log(f"Best distance: {distance} ({algorithm})")
        
        return False
    
    def search_iteration(self):
        # BSGS
        if random.random() < self.feedback_system.resource_allocation['bsgs']:
            start_time = time.time()
            state = SearchState(
                position=random.randint(RANGE_START, RANGE_END),
                iterations=self.stats['total_iterations'],
                algorithm="bsgs",
                success_rate=0.0,
                path_history=[]
            )
            
            result = self.bsgs.search(state)
            exec_time = time.time() - start_time
            
            if result:
                self.solution_found = True
                self.solution = result
                return True
            
            improvement = 1.0 if result else 0.0
            self.feedback_system.update_performance('bsgs', improvement, exec_time)
            self.neural_guide.add_feedback(state, result is not None, improvement)
        
        # Kangaroos
        for kangaroo in self.kangaroos:
            if random.random() < self.feedback_system.resource_allocation['kangaroo']:
                start_time = time.time()
                position, pubkey = kangaroo.step()
                exec_time = time.time() - start_time
                
                if self.check_collision(position, pubkey, f"kangaroo-{kangaroo.id}"):
                    return True
                
                state = SearchState(
                    position=position,
                    iterations=len(kangaroo.path),
                    algorithm="kangaroo",
                    success_rate=0.0,
                    path_history=kangaroo.path[-5:]
                )
                
                improvement = 1.0 / (self.stats['best_distance'] + 1)
                self.feedback_system.update_performance('kangaroo', improvement, exec_time)
                self.neural_guide.add_feedback(state, False, improvement)
        
        # Rho walks
        for rho_walk in self.rho_walks:
            if random.random() < self.feedback_system.resource_allocation['rho']:
                start_time = time.time()
                position, pubkey = rho_walk.step()
                exec_time = time.time() - start_time
                
                if self.check_collision(position, pubkey, f"rho-{rho_walk.id}"):
                    return True
                
                state = SearchState(
                    position=position,
                    iterations=len(rho_walk.path),
                    algorithm="rho",
                    success_rate=0.0,
                    path_history=rho_walk.path[-5:]
                )
                
                improvement = 1.0 / (self.stats['best_distance'] + 1)
                self.feedback_system.update_performance('rho', improvement, exec_time)
                self.neural_guide.add_feedback(state, False, improvement)
        
        self.stats['total_iterations'] += 1
        return False
    
    def run(self):
        self.status_display.log("Starting neural training thread...")
        training_thread = threading.Thread(target=self.neural_guide.adaptive_training, daemon=True)
        training_thread.start()
        
        self.init_agents()
        self.status_display.log("🚀 Search started!")
        
        try:
            while not self.solution_found:
                if self.search_iteration():
                    break
                
                # Live status
                self.status_display.print_live_status(self.stats, self.feedback_system, self.neural_guide)
                
                # Rebalance
                if self.stats['total_iterations'] % 50000 == 0:
                    self.status_display.log("🔄 Rebalancing agents...")
                    self.init_agents()
                
        except KeyboardInterrupt:
            self.status_display.log("⏹️ Search interrupted by user")
        
        # Results
        elapsed = time.time() - self.stats['start_time']
        if self.solution_found:
            print(f"\n🎉 SUCCESS! Private key: {hex(self.solution)}")
            print(f"🔑 Decimal: {self.solution}")
            print(f"⏱️ Time: {elapsed:.1f}s")
        else:
            print(f"\n⏹️ Search completed")
            print(f"🔢 Iterations: {self.stats['total_iterations']:,}")
            print(f"⏱️ Time: {elapsed:.1f}s")
            print(f"📊 Rate: {self.stats['total_iterations']/elapsed:.1f} iter/sec")

def system_checks():
    """Perform system checks before starting"""
    print("🔧 SYSTEM CHECKS:")
    
    # Coincurve test
    try:
        test_key = PrivateKey.from_int(1)
        test_pubkey = test_key.public_key
        print("✅ coincurve working")
        
        # Test our FastECC
        result = FastECC.scalar_mult(1)
        if result:
            print("✅ FastECC working")
        else:
            print("❌ FastECC failed")
            return False
            
    except Exception as e:
        print(f"❌ coincurve error: {e}")
        print("Install: pip install coincurve")
        return False
    
    # TensorFlow test
    try:
        tf.get_logger().setLevel('ERROR')
        test_model = keras.Sequential([keras.layers.Dense(1)])
        print("✅ TensorFlow working")
    except Exception as e:
        print(f"❌ TensorFlow error: {e}")
        print("Install: pip install tensorflow")
        return False
    
    # Performance test
    print("\n⚡ PERFORMANCE TEST:")
    start = time.time()
    test_keys = [random.randint(1, 100) for _ in range(100)]
    results = FastECC.batch_scalar_mult(test_keys)
    valid = [r for r in results if r is not None]
    elapsed = time.time() - start
    
    if len(valid) > 0:
        ops_per_sec = len(test_keys) / elapsed
        print(f"✅ Performance: {ops_per_sec:.0f} ops/sec")
        print(f"✅ Success rate: {len(valid)}/{len(test_keys)}")
    else:
        print("❌ Performance test failed")
        return False
    
    # Memory check
    if HAS_PSUTIL:
        memory = psutil.virtual_memory()
        print(f"💾 RAM: {memory.available / 1024**3:.1f} GB available")
    
    print(f"🖥️ CPU cores: {os.cpu_count()}")
    print()
    
    return True

def main():
    print("🧠 ULTIMATE HYBRID CRYPTANALYTIC AI")
    print("Bitcoin Puzzle #135 - Clean Rewritten Version")
    print("="*60)
    
    if not system_checks():
        print("❌ System checks failed!")
        return
    
    print("🚀 All checks passed! Starting search...")
    
    try:
        input("Press ENTER to begin (Ctrl+C to cancel)...")
    except KeyboardInterrupt:
        print("\n❌ Cancelled")
        return
    
    try:
        search = UltimateHybridSearch()
        search.run()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # Suppress TensorFlow warnings
    os.environ['CUDA_VISIBLE_DEVICES'] = '-1'
    os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'
    
    main()