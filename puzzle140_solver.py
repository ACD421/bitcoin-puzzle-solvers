#!/usr/bin/env python3
"""
🎯 BITCOIN PUZZLE #140 SOLVER - KANGAROO EDITION (SYNTAX FIXED)
===============================================================
3 Kangaroo algorithms + Pollard Rho + Brute Force

🦘 Steady Kangaroo: Small consistent jumps
🦘 Jumper Kangaroo: Large aggressive jumps  
🦘 Ranger Kangaroo: Adaptive exploration
🧠 Pollard Rho: Collision detection
🔍 Brute Force: Direct testing

Target: 14.000016 BTC reward
"""

import sys
import os
import subprocess
import time
import json
import random
import hashlib
import multiprocessing as mp
import threading
import importlib.util

# Colors for Windows
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'

def enable_windows_colors():
    if os.name == 'nt':
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
        except:
            pass

enable_windows_colors()

def install_package(package):
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", package, "--quiet"], 
                      capture_output=True, check=True)
        return True
    except:
        return False

def check_dependencies():
    print(f"{Colors.YELLOW}🔧 Checking dependencies...{Colors.END}")
    
    required = [
        ("coincurve", "coincurve>=20.0.0"),
        ("Crypto", "pycryptodome>=3.19.0"),
    ]
    
    for module_name, package_name in required:
        if importlib.util.find_spec(module_name) is None:
            print(f"📦 Installing {package_name}...")
            if install_package(package_name):
                print(f"   ✅ Installed {package_name}")
            else:
                print(f"   ❌ Failed to install {package_name}")
    
    try:
        from coincurve import PrivateKey, PublicKey
        from coincurve.utils import bytes_to_int, int_to_bytes_padded
        from Crypto.Hash import RIPEMD160
        print(f"{Colors.GREEN}✅ All dependencies ready!{Colors.END}")
        return True
    except ImportError as e:
        print(f"{Colors.RED}❌ Import error: {e}{Colors.END}")
        return False

print(f"""
{Colors.CYAN}{Colors.BOLD}
╔══════════════════════════════════════════════════════════════╗
║           🎯 BITCOIN PUZZLE #140 KANGAROO SOLVER            ║
║                    💰 14+ BTC REWARD 💰                      ║
║                                                              ║
║       🦘🦘🦘 3 KANGAROOS + ALGORITHMS 🦘🦘🦘              ║
╚══════════════════════════════════════════════════════════════╝
{Colors.END}""")

if not check_dependencies():
    input("Press Enter to exit...")
    sys.exit(1)

# Import after dependencies confirmed
from coincurve import PrivateKey, PublicKey
from coincurve.utils import bytes_to_int, int_to_bytes_padded

# Constants
PUZZLE = {
    'start': 0x80000000000000000000000000000000000,
    'end': 0xfffffffffffffffffffffffffffffffffff,
    'target_pubkey': '031f6a332d3c5c4f2de2378c012f429cd109ba07d69690c6c701b6bb87860d6640',
    'target_address': '1QKBaU6WAeycb3DbKbLBkX7vJiaS8r42Xo',
    'reward_btc': 14.000016
}

CURVE_ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

def point_add(p1, p2):
    """Safe point addition"""
    try:
        x1_bytes = int_to_bytes_padded(p1[0], 32)
        y1_bytes = int_to_bytes_padded(p1[1], 32)
        pk1 = PublicKey(b'\x04' + x1_bytes + y1_bytes, raw=True)
        
        x2_bytes = int_to_bytes_padded(p2[0], 32)
        y2_bytes = int_to_bytes_padded(p2[1], 32)
        pk2 = PublicKey(b'\x04' + x2_bytes + y2_bytes, raw=True)
        
        result = PublicKey.combine_keys([pk1, pk2])
        result_bytes = result.format(compressed=False)
        return (bytes_to_int(result_bytes[1:33]), bytes_to_int(result_bytes[33:65]))
    except:
        return p1

def simple_worker(worker_id, keys_to_check, result_queue, stats_queue):
    """Simple brute force worker"""
    print(f"🔍 Simple Worker {worker_id} starting...")
    
    try:
        target_pubkey = PublicKey(bytes.fromhex(PUZZLE['target_pubkey']))
        keys_checked = 0
        
        random.seed(int.from_bytes(os.urandom(8), 'big') + worker_id * 12345)
        current_key = PUZZLE['start'] + random.randrange(PUZZLE['end'] - PUZZLE['start'])
        
        while keys_checked < keys_to_check:
            if PUZZLE['start'] <= current_key <= PUZZLE['end']:
                test_privkey = PrivateKey.from_int(current_key)
                test_pubkey = test_privkey.public_key
                
                if test_pubkey.format(compressed=True).hex() == PUZZLE['target_pubkey']:
                    print(f"\n🎉 SIMPLE WORKER {worker_id} FOUND SOLUTION! 🎉")
                    result_queue.put({
                        'type': 'solution',
                        'private_key': current_key,
                        'worker_id': worker_id,
                        'method': 'brute_force'
                    })
                    return
            
            keys_checked += 1
            current_key += random.randint(1, 100)
            
            if current_key > PUZZLE['end']:
                current_key = PUZZLE['start'] + (current_key - PUZZLE['end'])
            
            if keys_checked % 10000 == 0:
                elapsed = time.time()
                stats_queue.put({
                    'worker_id': worker_id,
                    'keys_checked': keys_checked,
                    'method': 'brute_force'
                })
        
        print(f"🔍 Simple Worker {worker_id} finished: {keys_checked:,} keys")
        
    except Exception as e:
        print(f"❌ Simple Worker {worker_id} error: {e}")

def steady_kangaroo_worker(worker_id, batches, result_queue, stats_queue):
    """Steady Kangaroo - consistent small jumps"""
    print(f"🦘 Steady Kangaroo {worker_id} starting...")
    
    try:
        target_pubkey = PublicKey(bytes.fromhex(PUZZLE['target_pubkey']))
        target_bytes = target_pubkey.format(compressed=False)
        target_point = (bytes_to_int(target_bytes[1:33]), bytes_to_int(target_bytes[33:65]))
        
        random.seed(int.from_bytes(os.urandom(8), 'big') + worker_id * 11111)
        tame_start = PUZZLE['start'] + random.randrange(PUZZLE['end'] - PUZZLE['start']) // 2
        tame_privkey = PrivateKey.from_int(tame_start)
        tame_bytes = tame_privkey.public_key.format(compressed=False)
        tame_point = (bytes_to_int(tame_bytes[1:33]), bytes_to_int(tame_bytes[33:65]))
        tame_distance = tame_start
        
        wild_point = target_point
        wild_distance = 0
        
        tame_trail = {}
        keys_checked = 0
        
        for batch in range(batches):
            for step in range(5000):
                # Steady kangaroo jump (small consistent steps)
                jump_size = 1 + (tame_point[0] % 32)
                jump_privkey = PrivateKey.from_int(jump_size)
                jump_bytes = jump_privkey.public_key.format(compressed=False)
                jump_point = (bytes_to_int(jump_bytes[1:33]), bytes_to_int(jump_bytes[33:65]))
                
                tame_point = point_add(tame_point, jump_point)
                tame_distance += jump_size
                
                # Store distinguished points
                if (tame_point[0] & 0xFFFF) == 0:
                    tame_trail[tame_point[0]] = tame_distance
                
                # Move wild kangaroo
                wild_jump = 1 + (wild_point[0] % 32)
                wild_jump_privkey = PrivateKey.from_int(wild_jump)
                wild_jump_bytes = wild_jump_privkey.public_key.format(compressed=False)
                wild_jump_point = (bytes_to_int(wild_jump_bytes[1:33]), bytes_to_int(wild_jump_bytes[33:65]))
                
                wild_point = point_add(wild_point, wild_jump_point)
                wild_distance += wild_jump
                
                keys_checked += 2
                
                # Check collision
                if (wild_point[0] & 0xFFFF) == 0 and wild_point[0] in tame_trail:
                    tame_dist = tame_trail[wild_point[0]]
                    private_key = (tame_dist - wild_distance) % CURVE_ORDER
                    
                    if PUZZLE['start'] <= private_key <= PUZZLE['end']:
                        test_privkey = PrivateKey.from_int(private_key)
                        if test_privkey.public_key.format(compressed=True).hex() == PUZZLE['target_pubkey']:
                            print(f"\n🎉 STEADY KANGAROO {worker_id} FOUND SOLUTION! 🎉")
                            result_queue.put({
                                'type': 'solution',
                                'private_key': private_key,
                                'worker_id': worker_id,
                                'method': 'steady_kangaroo'
                            })
                            return
            
            if batch % 10 == 0:
                stats_queue.put({
                    'worker_id': worker_id,
                    'keys_checked': keys_checked,
                    'trail_points': len(tame_trail),
                    'method': 'steady_kangaroo'
                })
        
        print(f"🦘 Steady Kangaroo {worker_id} finished: {keys_checked:,} keys")
        
    except Exception as e:
        print(f"❌ Steady Kangaroo {worker_id} error: {e}")

def jumper_kangaroo_worker(worker_id, batches, result_queue, stats_queue):
    """Jumper Kangaroo - aggressive large jumps"""
    print(f"🦘 Jumper Kangaroo {worker_id} starting...")
    
    try:
        target_pubkey = PublicKey(bytes.fromhex(PUZZLE['target_pubkey']))
        target_bytes = target_pubkey.format(compressed=False)
        target_point = (bytes_to_int(target_bytes[1:33]), bytes_to_int(target_bytes[33:65]))
        
        random.seed(int.from_bytes(os.urandom(8), 'big') + worker_id * 22222)
        tame_start = PUZZLE['start'] + random.randrange(PUZZLE['end'] - PUZZLE['start'])
        tame_privkey = PrivateKey.from_int(tame_start)
        tame_bytes = tame_privkey.public_key.format(compressed=False)
        tame_point = (bytes_to_int(tame_bytes[1:33]), bytes_to_int(tame_bytes[33:65]))
        tame_distance = tame_start
        
        wild_point = target_point
        wild_distance = 0
        
        tame_trail = {}
        keys_checked = 0
        
        for batch in range(batches):
            for step in range(2000):  # Fewer steps but bigger jumps
                # Aggressive jumper jump (large steps)
                jump_size = 1000 + (tame_point[0] % 50000)
                jump_privkey = PrivateKey.from_int(jump_size)
                jump_bytes = jump_privkey.public_key.format(compressed=False)
                jump_point = (bytes_to_int(jump_bytes[1:33]), bytes_to_int(jump_bytes[33:65]))
                
                tame_point = point_add(tame_point, jump_point)
                tame_distance += jump_size
                
                if (tame_point[0] & 0x3FFFF) == 0:  # 18-bit distinguished
                    tame_trail[tame_point[0]] = tame_distance
                
                # Wild jumper
                wild_jump = 1000 + (wild_point[0] % 50000)
                wild_jump_privkey = PrivateKey.from_int(wild_jump)
                wild_jump_bytes = wild_jump_privkey.public_key.format(compressed=False)
                wild_jump_point = (bytes_to_int(wild_jump_bytes[1:33]), bytes_to_int(wild_jump_bytes[33:65]))
                
                wild_point = point_add(wild_point, wild_jump_point)
                wild_distance += wild_jump
                
                keys_checked += (jump_size + wild_jump) // 1000
                
                # Check collision
                if (wild_point[0] & 0x3FFFF) == 0 and wild_point[0] in tame_trail:
                    tame_dist = tame_trail[wild_point[0]]
                    private_key = (tame_dist - wild_distance) % CURVE_ORDER
                    
                    if PUZZLE['start'] <= private_key <= PUZZLE['end']:
                        test_privkey = PrivateKey.from_int(private_key)
                        if test_privkey.public_key.format(compressed=True).hex() == PUZZLE['target_pubkey']:
                            print(f"\n🎉 JUMPER KANGAROO {worker_id} FOUND SOLUTION! 🎉")
                            result_queue.put({
                                'type': 'solution',
                                'private_key': private_key,
                                'worker_id': worker_id,
                                'method': 'jumper_kangaroo'
                            })
                            return
            
            if batch % 5 == 0:
                stats_queue.put({
                    'worker_id': worker_id,
                    'keys_checked': keys_checked,
                    'trail_points': len(tame_trail),
                    'method': 'jumper_kangaroo'
                })
        
        print(f"🦘 Jumper Kangaroo {worker_id} finished: {keys_checked:,} keys")
        
    except Exception as e:
        print(f"❌ Jumper Kangaroo {worker_id} error: {e}")

def ranger_kangaroo_worker(worker_id, batches, result_queue, stats_queue):
    """Ranger Kangaroo - adaptive exploration with multiple scouts"""
    print(f"🦘 Ranger Kangaroo {worker_id} starting...")
    
    try:
        target_pubkey = PublicKey(bytes.fromhex(PUZZLE['target_pubkey']))
        target_bytes = target_pubkey.format(compressed=False)
        target_point = (bytes_to_int(target_bytes[1:33]), bytes_to_int(target_bytes[33:65]))
        
        random.seed(int.from_bytes(os.urandom(8), 'big') + worker_id * 33333)
        
        # Multiple ranger scouts
        rangers = []
        for i in range(3):
            start_key = PUZZLE['start'] + random.randrange(PUZZLE['end'] - PUZZLE['start'])
            privkey = PrivateKey.from_int(start_key)
            pub_bytes = privkey.public_key.format(compressed=False)
            point = (bytes_to_int(pub_bytes[1:33]), bytes_to_int(pub_bytes[33:65]))
            rangers.append({'point': point, 'distance': start_key, 'exploration': 0})
        
        wild_point = target_point
        wild_distance = 0
        
        global_trail = {}
        keys_checked = 0
        
        for batch in range(batches):
            for step in range(3000):
                # Move all ranger scouts with adaptive jumps
                for ranger in rangers:
                    if ranger['exploration'] < 100:
                        jump_size = 1 + (ranger['point'][0] % 100)
                    elif ranger['exploration'] < 1000:
                        jump_size = 100 + (ranger['point'][0] % 1000)
                    else:
                        jump_size = 1000 + (ranger['point'][0] % 10000)
                    
                    jump_privkey = PrivateKey.from_int(jump_size)
                    jump_bytes = jump_privkey.public_key.format(compressed=False)
                    jump_point = (bytes_to_int(jump_bytes[1:33]), bytes_to_int(jump_bytes[33:65]))
                    
                    ranger['point'] = point_add(ranger['point'], jump_point)
                    ranger['distance'] += jump_size
                    ranger['exploration'] += 1
                    
                    if (ranger['point'][0] & 0x1FFFF) == 0:  # 17-bit distinguished
                        global_trail[ranger['point'][0]] = ranger['distance']
                
                # Wild ranger
                wild_jump = 100 + (wild_point[0] % 5000)
                wild_jump_privkey = PrivateKey.from_int(wild_jump)
                wild_jump_bytes = wild_jump_privkey.public_key.format(compressed=False)
                wild_jump_point = (bytes_to_int(wild_jump_bytes[1:33]), bytes_to_int(wild_jump_bytes[33:65]))
                
                wild_point = point_add(wild_point, wild_jump_point)
                wild_distance += wild_jump
                
                keys_checked += 4  # 3 rangers + 1 wild
                
                # Check collision
                if (wild_point[0] & 0x1FFFF) == 0 and wild_point[0] in global_trail:
                    tame_dist = global_trail[wild_point[0]]
                    private_key = (tame_dist - wild_distance) % CURVE_ORDER
                    
                    if PUZZLE['start'] <= private_key <= PUZZLE['end']:
                        test_privkey = PrivateKey.from_int(private_key)
                        if test_privkey.public_key.format(compressed=True).hex() == PUZZLE['target_pubkey']:
                            print(f"\n🎉 RANGER KANGAROO {worker_id} FOUND SOLUTION! 🎉")
                            result_queue.put({
                                'type': 'solution',
                                'private_key': private_key,
                                'worker_id': worker_id,
                                'method': 'ranger_kangaroo'
                            })
                            return
            
            if batch % 8 == 0:
                stats_queue.put({
                    'worker_id': worker_id,
                    'keys_checked': keys_checked,
                    'trail_points': len(global_trail),
                    'method': 'ranger_kangaroo'
                })
        
        print(f"🦘 Ranger Kangaroo {worker_id} finished: {keys_checked:,} keys")
        
    except Exception as e:
        print(f"❌ Ranger Kangaroo {worker_id} error: {e}")

def pollard_rho_worker(worker_id, batches, result_queue, stats_queue):
    """Pollard Rho collision detection"""
    print(f"🧠 Pollard Rho {worker_id} starting...")
    
    try:
        target_pubkey = PublicKey(bytes.fromhex(PUZZLE['target_pubkey']))
        target_bytes = target_pubkey.format(compressed=False)
        target_point = (bytes_to_int(target_bytes[1:33]), bytes_to_int(target_bytes[33:65]))
        
        g_pubkey = PrivateKey.from_int(1).public_key
        g_bytes = g_pubkey.format(compressed=False)
        g_point = (bytes_to_int(g_bytes[1:33]), bytes_to_int(g_bytes[33:65]))
        
        random.seed(int.from_bytes(os.urandom(8), 'big') + worker_id * 54321)
        start_key = PUZZLE['start'] + random.randrange(PUZZLE['end'] - PUZZLE['start'])
        
        start_privkey = PrivateKey.from_int(start_key)
        start_bytes = start_privkey.public_key.format(compressed=False)
        current_point = (bytes_to_int(start_bytes[1:33]), bytes_to_int(start_bytes[33:65]))
        
        a, b = start_key, 0
        keys_checked = 0
        distinguished_points = {}
        
        for batch in range(batches):
            for step in range(10000):
                # Pollard Rho random walk
                x = current_point[0]
                if x % 3 == 0:
                    current_point = point_add(current_point, current_point)
                    a = (2 * a) % CURVE_ORDER
                    b = (2 * b) % CURVE_ORDER
                elif x % 3 == 1:
                    current_point = point_add(current_point, g_point)
                    a = (a + 1) % CURVE_ORDER
                else:
                    current_point = point_add(current_point, target_point)
                    b = (b + 1) % CURVE_ORDER
                
                keys_checked += 1
                
                if (current_point[0] & 0xFFFF) == 0:
                    dp_key = current_point[0]
                    
                    if dp_key in distinguished_points:
                        old_a, old_b = distinguished_points[dp_key]
                        da = (a - old_a) % CURVE_ORDER
                        db = (old_b - b) % CURVE_ORDER
                        
                        if db != 0:
                            try:
                                db_inv = pow(db, CURVE_ORDER - 2, CURVE_ORDER)
                                private_key = (da * db_inv) % CURVE_ORDER
                                
                                if PUZZLE['start'] <= private_key <= PUZZLE['end']:
                                    test_privkey = PrivateKey.from_int(private_key)
                                    if test_privkey.public_key.format(compressed=True).hex() == PUZZLE['target_pubkey']:
                                        print(f"\n🎉 POLLARD RHO {worker_id} FOUND SOLUTION! 🎉")
                                        result_queue.put({
                                            'type': 'solution',
                                            'private_key': private_key,
                                            'worker_id': worker_id,
                                            'method': 'pollard_rho'
                                        })
                                        return
                            except:
                                pass
                    else:
                        distinguished_points[dp_key] = (a, b)
            
            if batch % 10 == 0:
                stats_queue.put({
                    'worker_id': worker_id,
                    'keys_checked': keys_checked,
                    'distinguished_points': len(distinguished_points),
                    'method': 'pollard_rho'
                })
        
        print(f"🧠 Pollard Rho {worker_id} finished: {keys_checked:,} keys")
        
    except Exception as e:
        print(f"❌ Pollard Rho {worker_id} error: {e}")

class UltimateKangarooSolver:
    """Ultimate solver with all algorithms"""
    
    def __init__(self):
        self.running = False
        self.workers = []
        self.start_time = time.time()
        self.worker_stats = {}
        
        print(f"{Colors.GREEN}🎯 Ultimate Kangaroo Solver initialized!{Colors.END}")
        print(f"🔍 Brute Force: Direct key testing")
        print(f"🦘 Steady Kangaroo: Small consistent jumps")  
        print(f"🦘 Jumper Kangaroo: Aggressive large jumps")
        print(f"🦘 Ranger Kangaroo: Adaptive exploration")
        print(f"🧠 Pollard Rho: Collision detection")
        print(f"Target: {PUZZLE['target_address']}")
        print(f"Reward: {Colors.YELLOW}{PUZZLE['reward_btc']} BTC 💰{Colors.END}")
    
    def run(self):
        try:
            import psutil
            cpu_count = mp.cpu_count()
        except:
            cpu_count = 4
        
        num_workers = max(1, cpu_count - 2)
        
        print(f"\n{Colors.GREEN}🚀 Starting Ultimate Solver{Colors.END}")
        print(f"💻 Workers: {num_workers}")
        
        self.running = True
        self.start_time = time.time()
        
        result_queue = mp.Queue()
        stats_queue = mp.Queue()
        
        # Distribute workers across algorithms
        simple_workers = max(1, num_workers // 5)
        steady_workers = max(1, num_workers // 5)
        jumper_workers = max(1, num_workers // 5)
        ranger_workers = max(1, num_workers // 5)
        rho_workers = num_workers - simple_workers - steady_workers - jumper_workers - ranger_workers
        
        print(f"🔍 Algorithm distribution:")
        print(f"   {simple_workers} Simple | {steady_workers} Steady | {jumper_workers} Jumper | {ranger_workers} Ranger | {rho_workers} Rho")
        
        worker_id = 0
        
        # Start all worker types
        for i in range(simple_workers):
            p = mp.Process(target=simple_worker, args=(worker_id, 1000000, result_queue, stats_queue))
            p.start()
            self.workers.append(p)
            worker_id += 1
        
        for i in range(steady_workers):
            p = mp.Process(target=steady_kangaroo_worker, args=(worker_id, 1000, result_queue, stats_queue))
            p.start()
            self.workers.append(p)
            worker_id += 1
        
        for i in range(jumper_workers):
            p = mp.Process(target=jumper_kangaroo_worker, args=(worker_id, 1000, result_queue, stats_queue))
            p.start()
            self.workers.append(p)
            worker_id += 1
        
        for i in range(ranger_workers):
            p = mp.Process(target=ranger_kangaroo_worker, args=(worker_id, 1000, result_queue, stats_queue))
            p.start()
            self.workers.append(p)
            worker_id += 1
        
        for i in range(rho_workers):
            p = mp.Process(target=pollard_rho_worker, args=(worker_id, 1000, result_queue, stats_queue))
            p.start()
            self.workers.append(p)
            worker_id += 1
        
        # Statistics display
        def display_stats():
            total_keys = 0
            while self.running:
                try:
                    os.system('cls')
                    
                    print(f"{Colors.CYAN}{Colors.BOLD}")
                    print("╔" + "═" * 78 + "╗")
                    print("║" + " " * 20 + "BITCOIN PUZZLE #140 KANGAROO SOLVER" + " " * 21 + "║")
                    print("║" + " " * 30 + "💰 14+ BTC REWARD 💰" + " " * 27 + "║")
                    print("╚" + "═" * 78 + "╝")
                    print(f"{Colors.END}")
                    
                    elapsed = time.time() - self.start_time
                    rate = total_keys / max(elapsed, 1)
                    
                    print(f"{Colors.WHITE}📊 Statistics:{Colors.END}")
                    print(f"⏱️  Runtime:        {self._format_time(elapsed)}")
                    print(f"🔍 Keys Checked:   {total_keys:,}")
                    print(f"⚡ Keys/Second:    {rate:,.0f}")
                    print(f"👥 Workers:        {len(self.workers)}")
                    
                    print(f"\n{Colors.YELLOW}🦘 Kangaroo Status:{Colors.END}")
                    for worker_id, stats in self.worker_stats.items():
                        method = stats.get('method', 'unknown')
                        keys = stats.get('keys_checked', 0)
                        
                        if 'kangaroo' in method:
                            trail = stats.get('trail_points', 0)
                            print(f"  🦘 Worker {worker_id}: {keys:,} keys, {trail} trails [{method}]")
                        elif method == 'pollard_rho':
                            dp = stats.get('distinguished_points', 0)
                            print(f"  🧠 Worker {worker_id}: {keys:,} keys, {dp} distinguished [{method}]")
                        else:
                            print(f"  🔍 Worker {worker_id}: {keys:,} keys [{method}]")
                    
                    print(f"\n{Colors.GREEN}{Colors.BOLD}🦘🦘🦘 KANGAROOS HUNTING... 🦘🦘🦘{Colors.END}")
                    print(f"{Colors.MAGENTA}Press Ctrl+C to stop{Colors.END}")
                    
                    time.sleep(3)
                except:
                    time.sleep(1)
        
        stats_thread = threading.Thread(target=display_stats)
        stats_thread.daemon = True
        stats_thread.start()
        
        try:
            # Main loop
            while self.running:
                # Check results
                try:
                    result = result_queue.get(timeout=0.1)
                    if result['type'] == 'solution':
                        private_key = result['private_key']
                        worker_id = result['worker_id']
                        method = result['method']
                        
                        os.system('cls')
                        print(f"{Colors.GREEN}{Colors.BOLD}")
                        print("╔" + "═" * 60 + "╗")
                        print("║" + " " * 20 + "🎉 SOLUTION FOUND! 🎉" + " " * 19 + "║")
                        print("╚" + "═" * 60 + "╝")
                        print(f"{Colors.END}")
                        
                        print(f"\n{Colors.YELLOW}{method.upper()} Worker {worker_id} found it!{Colors.END}")
                        print(f"\n{Colors.WHITE}Private Key (hex): {Colors.GREEN}0x{private_key:x}{Colors.END}")
                        print(f"{Colors.WHITE}Private Key (dec): {Colors.GREEN}{private_key}{Colors.END}")
                        
                        # Verify
                        test_privkey = PrivateKey.from_int(private_key)
                        if test_privkey.public_key.format(compressed=True).hex() == PUZZLE['target_pubkey']:
                            print(f"\n{Colors.GREEN}✅ VERIFIED! CLAIM YOUR {PUZZLE['reward_btc']} BTC! 🏆{Colors.END}")
                            
                            # Save solution
                            with open(f"SOLUTION_{int(time.time())}.json", 'w') as f:
                                json.dump({
                                    'private_key_hex': f"{private_key:x}",
                                    'private_key_decimal': str(private_key),
                                    'method': method,
                                    'worker_id': worker_id,
                                    'timestamp': time.time()
                                }, f, indent=2)
                        
                        self.running = False
                        break
                except:
                    pass
                
                # Update stats
                try:
                    while True:
                        stat = stats_queue.get_nowait()
                        self.worker_stats[stat['worker_id']] = stat
                except:
                    pass
        
        except KeyboardInterrupt:
            print(f"\n{Colors.YELLOW}🛑 Stopping...{Colors.END}")
        
        finally:
            self.running = False
            for p in self.workers:
                p.terminate()
                p.join(timeout=5)
            
            print(f"{Colors.GREEN}🏁 Solver stopped{Colors.END}")
    
    def _format_time(self, seconds):
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

def main():
    try:
        solver = UltimateKangarooSolver()
        solver.run()
    except Exception as e:
        print(f"{Colors.RED}❌ Error: {e}{Colors.END}")
    
    input(f"\n{Colors.WHITE}Press Enter to exit...{Colors.END}")

if __name__ == "__main__":
    mp.freeze_support()
    main()