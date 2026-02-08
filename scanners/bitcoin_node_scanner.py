#!/usr/bin/env python3
"""
Bitcoin Node Scanner - Find old nodes with weak validation
"""

import socket
import struct
import time
import hashlib
import random
import json
import threading
from datetime import datetime

# Bitcoin protocol constants
MAINNET_MAGIC = b'\xf9\xbe\xb4\xd9'
PROTOCOL_VERSION = 70015
USER_AGENT = b"/Scanner:0.0.1/"

# Old versions that might accept our transaction
TARGET_VERSIONS = [
    "0.3.", "0.4.", "0.5.", "0.6.", "0.7.", "0.8.",  # Very old
    "0.9.", "0.10.", "0.11.", "0.12.",  # Old
    "btcd", "bcoin", "libbitcoin",  # Alternative implementations
    "BitcoinUnlimited", "BitcoinClassic",  # Forks with different rules
]

class BitcoinNode:
    def __init__(self, ip, port=8333):
        self.ip = ip
        self.port = port
        self.sock = None
        self.version_info = {}
        
    def connect(self):
        """Connect to Bitcoin node"""
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(5)
            self.sock.connect((self.ip, self.port))
            return True
        except:
            return False
    
    def send_message(self, command, payload):
        """Send Bitcoin protocol message"""
        command = command.encode('utf-8').ljust(12, b'\x00')
        length = struct.pack('<I', len(payload))
        checksum = hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
        
        message = MAINNET_MAGIC + command + length + checksum + payload
        self.sock.send(message)
    
    def receive_message(self):
        """Receive Bitcoin protocol message"""
        # Read header
        header = self.sock.recv(24)
        if len(header) < 24:
            return None, None
            
        magic = header[:4]
        if magic != MAINNET_MAGIC:
            return None, None
            
        command = header[4:16].rstrip(b'\x00').decode('utf-8')
        length = struct.unpack('<I', header[16:20])[0]
        checksum = header[20:24]
        
        # Read payload
        payload = b''
        while len(payload) < length:
            chunk = self.sock.recv(min(length - len(payload), 4096))
            if not chunk:
                break
            payload += chunk
            
        return command, payload
    
    def send_version(self):
        """Send version message"""
        # Build version payload
        payload = struct.pack('<I', PROTOCOL_VERSION)  # Protocol version
        payload += struct.pack('<Q', 1)  # Services
        payload += struct.pack('<Q', int(time.time()))  # Timestamp
        
        # addr_recv
        payload += struct.pack('<Q', 1)  # Services
        payload += b'\x00' * 10 + b'\xff\xff' + socket.inet_aton(self.ip)
        payload += struct.pack('>H', self.port)
        
        # addr_from
        payload += struct.pack('<Q', 1)  # Services
        payload += b'\x00' * 10 + b'\xff\xff' + b'\x00' * 4
        payload += struct.pack('>H', 8333)
        
        payload += struct.pack('<Q', random.randint(0, 0xffffffffffffffff))  # Nonce
        payload += struct.pack('<B', len(USER_AGENT)) + USER_AGENT  # User agent
        payload += struct.pack('<I', 0)  # Start height
        payload += b'\x00'  # Relay
        
        self.send_message('version', payload)
    
    def get_version_info(self):
        """Get version information from node"""
        if not self.connect():
            return None
            
        try:
            # Send version
            self.send_version()
            
            # Wait for version response
            start_time = time.time()
            while time.time() - start_time < 5:
                cmd, payload = self.receive_message()
                
                if cmd == 'version':
                    # Parse version message
                    version = struct.unpack('<I', payload[:4])[0]
                    services = struct.unpack('<Q', payload[4:12])[0]
                    timestamp = struct.unpack('<Q', payload[12:20])[0]
                    
                    # Skip addresses
                    offset = 20 + 26 + 26
                    
                    # Nonce
                    nonce = struct.unpack('<Q', payload[offset:offset+8])[0]
                    offset += 8
                    
                    # User agent
                    ua_len = payload[offset]
                    offset += 1
                    user_agent = payload[offset:offset+ua_len].decode('utf-8', errors='ignore')
                    offset += ua_len
                    
                    # Start height
                    start_height = struct.unpack('<I', payload[offset:offset+4])[0]
                    
                    self.version_info = {
                        'version': version,
                        'services': services,
                        'timestamp': timestamp,
                        'user_agent': user_agent,
                        'start_height': start_height,
                        'ip': self.ip,
                        'port': self.port
                    }
                    
                    self.sock.close()
                    return self.version_info
                    
        except Exception as e:
            pass
            
        if self.sock:
            self.sock.close()
        return None

def scan_nodes_from_dns():
    """Get initial nodes from DNS seeds"""
    dns_seeds = [
        'seed.bitcoin.sipa.be',
        'dnsseed.bluematt.me',
        'dnsseed.bitcoin.dashjr.org',
        'seed.bitcoinstats.com',
        'seed.bitcoin.jonasschnelli.ch',
        'seed.btc.petertodd.org',
        'seed.bitcoin.sprovoost.nl',
        'dnsseed.emzy.de',
        'seed.bitcoin.wiz.biz'
    ]
    
    nodes = set()
    
    for seed in dns_seeds:
        try:
            print(f"Querying DNS seed: {seed}")
            import dns.resolver
            answers = dns.resolver.resolve(seed, 'A')
            for rdata in answers:
                nodes.add(str(rdata))
        except:
            # Fallback to socket
            try:
                ips = socket.gethostbyname_ex(seed)[2]
                nodes.update(ips)
            except:
                pass
    
    return list(nodes)

def scan_node(ip, results, old_nodes):
    """Scan a single node"""
    node = BitcoinNode(ip)
    info = node.get_version_info()
    
    if info:
        user_agent = info['user_agent']
        print(f"✓ {ip} - {user_agent}")
        
        # Check if it's an old version
        for target in TARGET_VERSIONS:
            if target in user_agent:
                print(f"  🎯 OLD VERSION FOUND: {user_agent}")
                old_nodes.append(info)
                break
        
        results.append(info)

def scan_bitnodes_api():
    """Get nodes from Bitnodes API"""
    print("\nChecking Bitnodes API for old versions...")
    
    try:
        import requests
        r = requests.get('https://bitnodes.io/api/v1/snapshots/latest/', timeout=10)
        data = r.json()
        
        old_nodes = []
        
        for node, info in data.get('nodes', {}).items():
            if info[1]:  # Has user agent
                user_agent = info[1]
                for target in TARGET_VERSIONS:
                    if target in user_agent:
                        ip, port = node.split(':')
                        old_nodes.append({
                            'ip': ip,
                            'port': int(port),
                            'user_agent': user_agent,
                            'version': info[0],
                            'services': info[3],
                            'height': info[7]
                        })
                        print(f"  Found: {ip}:{port} - {user_agent}")
                        break
        
        return old_nodes
        
    except Exception as e:
        print(f"Bitnodes API error: {e}")
        return []

def direct_transaction_push(ip, port, hex_tx):
    """Try to push transaction directly to a node"""
    print(f"\n📡 Attempting direct push to {ip}:{port}")
    
    try:
        # This would need full P2P protocol implementation
        # Including inv/getdata/tx messages
        print("  Would need full P2P implementation")
        return False
        
    except Exception as e:
        print(f"  Error: {e}")
        return False

def main():
    print("="*60)
    print("BITCOIN NODE SCANNER - Finding Old Versions")
    print("="*60)
    
    # Try Bitnodes API first (easier)
    print("\n🌐 Scanning via Bitnodes API...")
    old_from_api = scan_bitnodes_api()
    
    print(f"\nFound {len(old_from_api)} old nodes from API")
    
    # Direct scanning
    print("\n🔍 Direct node scanning...")
    print("Getting seed nodes...")
    
    seed_nodes = scan_nodes_from_dns()
    print(f"Found {len(seed_nodes)} seed nodes")
    
    # Scan nodes
    results = []
    old_nodes = []
    threads = []
    
    print("\nScanning nodes (this takes time)...")
    
    # Limit concurrent connections
    max_threads = 50
    
    for i, ip in enumerate(seed_nodes[:100]):  # Limit to 100 for demo
        thread = threading.Thread(target=scan_node, args=(ip, results, old_nodes))
        thread.start()
        threads.append(thread)
        
        # Limit concurrent threads
        if len(threads) >= max_threads:
            threads[0].join()
            threads.pop(0)
    
    # Wait for remaining threads
    for thread in threads:
        thread.join()
    
    # Combine results
    all_old_nodes = old_from_api + old_nodes
    
    print("\n" + "="*60)
    print(f"SCAN COMPLETE - Found {len(all_old_nodes)} old nodes")
    print("="*60)
    
    # Save results
    with open('old_bitcoin_nodes.json', 'w') as f:
        json.dump(all_old_nodes, f, indent=2)
    
    print("\n🎯 Target nodes for zero-key transaction:")
    
    # Group by version
    by_version = {}
    for node in all_old_nodes:
        ua = node.get('user_agent', '')
        version = ua.split('/')[1].split('.')[0:2] if '/' in ua else 'unknown'
        version = '.'.join(version)
        
        if version not in by_version:
            by_version[version] = []
        by_version[version].append(node)
    
    for version, nodes in sorted(by_version.items()):
        print(f"\n{version}.x - {len(nodes)} nodes")
        for node in nodes[:3]:  # Show first 3
            print(f"  {node['ip']}:{node.get('port', 8333)} - {node.get('user_agent', 'unknown')}")
    
    print("\n💡 Next steps:")
    print("1. Connect to these old nodes directly")
    print("2. Try submitting your transaction via P2P protocol")
    print("3. Nodes running 0.3.x - 0.8.x most likely to accept")
    print("4. Alternative implementations (btcd, bcoin) might have bugs")
    
    print("\n📄 Full results saved to: old_bitcoin_nodes.json")

if __name__ == "__main__":
    main()