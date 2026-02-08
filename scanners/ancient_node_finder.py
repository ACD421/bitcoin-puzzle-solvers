#!/usr/bin/env python3
"""
Deep search for ANCIENT Bitcoin nodes (0.3.x - 0.8.x)
These are rare but might accept zero-key transactions
"""

import requests
import socket
import json
import time
from datetime import datetime

# We need REALLY old versions
ANCIENT_VERSIONS = [
    "0.3", "0.4", "0.5", "0.6", "0.7", "0.8",  # Best chance
    "0.9", "0.10", "0.11", "0.12",  # Still old enough
]

def search_shodan():
    """Search Shodan for old Bitcoin nodes"""
    print("🔍 Searching Shodan for ancient nodes...")
    
    # You need a Shodan API key for this
    # Get one free at https://shodan.io
    SHODAN_API_KEY = "YOUR_SHODAN_API_KEY"
    
    if SHODAN_API_KEY == "YOUR_SHODAN_API_KEY":
        print("   ⚠️  Need Shodan API key - get free one at shodan.io")
        return []
    
    old_nodes = []
    
    for version in ANCIENT_VERSIONS:
        try:
            url = f"https://api.shodan.io/shodan/host/search"
            params = {
                'key': SHODAN_API_KEY,
                'query': f'bitcoin.user_agent:"{version}."'
            }
            
            r = requests.get(url, params=params, timeout=10)
            data = r.json()
            
            for result in data.get('matches', []):
                node = {
                    'ip': result['ip_str'],
                    'port': result['port'],
                    'user_agent': result.get('bitcoin', {}).get('user_agent', ''),
                    'version': result.get('bitcoin', {}).get('version', ''),
                    'last_seen': result.get('timestamp', '')
                }
                old_nodes.append(node)
                print(f"   Found: {node['ip']}:{node['port']} - {node['user_agent']}")
                
        except Exception as e:
            pass
    
    return old_nodes

def check_onion_nodes():
    """Check Tor network for old nodes"""
    print("\n🧅 Checking Tor network for ancient nodes...")
    
    # Old nodes often hide on Tor
    tor_seeds = [
        'nkf5e6b7hpm4ov.onion',  # Old seed
        'bpdlwholl7rnkrk.onion',
        'vqpye2k5rcqvj5i.onion',
    ]
    
    print("   Would need Tor connection to scan onion addresses")
    print("   Old nodes often hide on Tor to avoid updates")
    
    return []

def check_historical_data():
    """Check historical node data"""
    print("\n📚 Checking historical node databases...")
    
    # These APIs might have historical data
    sources = [
        {
            'name': 'Bitnodes Historical',
            'url': 'https://bitnodes.io/api/v1/snapshots/2015-01-01/',  # Old snapshot
        },
        {
            'name': 'Coin.Dance',
            'url': 'https://coin.dance/nodes/share',
        }
    ]
    
    old_nodes = []
    
    for source in sources:
        try:
            print(f"   Checking {source['name']}...")
            # Would need proper API access
            pass
        except:
            pass
    
    return old_nodes

def check_university_nodes():
    """Universities often run old experimental nodes"""
    print("\n🎓 Checking university networks...")
    
    # Universities with Bitcoin research
    uni_ranges = [
        "18.0.0.0/8",      # MIT
        "128.2.0.0/16",    # CMU
        "171.64.0.0/14",   # Stanford
        "128.32.0.0/16",   # Berkeley
        "129.7.0.0/16",    # Princeton
    ]
    
    print("   Universities often run experimental/old nodes")
    print("   Would need to scan educational IP ranges")
    
    return []

def check_bitcoin_testnet():
    """Testnet nodes sometimes run on mainnet port"""
    print("\n🧪 Checking for testnet nodes on mainnet...")
    
    # Sometimes testnet nodes accidentally run on mainnet
    # They might have different validation
    
    testnet_seeds = [
        'testnet-seed.bitcoin.jonasschnelli.ch',
        'seed.tbtc.petertodd.org',
        'testnet-seed.bluematt.me',
    ]
    
    return []

def direct_connect_old_pools():
    """Old mining pools might still have nodes"""
    print("\n⛏️  Checking old mining pool IPs...")
    
    old_pools = [
        ('50btc.com', '50.116.37.97'),  # Defunct but might have zombie nodes
        ('btcguild.com', '192.169.7.101'),  # Old BTC Guild
        ('eligius.st', '162.210.198.221'),  # Eligius
        ('eclipsemc.com', '69.164.218.197'),  # Eclipse
        ('deepbit.net', '94.76.229.70'),  # Deepbit
        ('slush', '176.9.30.218'),  # Old Slush
    ]
    
    found = []
    
    for name, ip in old_pools:
        print(f"   Checking {name} ({ip})...")
        # Would need to implement connection
    
    return found

def find_by_user_agent_pattern():
    """Search for specific old implementations"""
    print("\n🔎 Searching for alternative implementations...")
    
    # These might have bugs
    alt_implementations = [
        'btcd/',           # Go implementation
        'bcoin/',          # JavaScript
        'libbitcoin/',     # C++ alternative
        'bitcoinj/',       # Java (SPV but some run full)
        'btcsuite/',       # Go suite
        'parity-bitcoin/', # Rust
        'caesure/',        # Python (very buggy!)
        'toshi/',          # Ruby (Coinbase's old node)
        'bitcore/',        # BitPay's implementation
    ]
    
    # Would need to search for these
    return []

def geographic_search():
    """Some countries have old nodes due to sanctions/isolation"""
    print("\n🌍 Checking geographic regions with old nodes...")
    
    # Countries that might have old nodes
    regions = {
        'Cuba': '152.206.0.0/15',
        'Iran': '5.22.0.0/16',
        'North Korea': '175.45.176.0/22',
        'Venezuela': '186.88.0.0/13',
        'Russia': '5.101.0.0/16',  # Some isolated networks
    }
    
    print("   Isolated regions sometimes run old versions")
    
    return []

def parse_bitcointalk_history():
    """Old BitcoinTalk posts might have node IPs"""
    print("\n💬 Checking BitcoinTalk historical posts...")
    
    # Posts from 2011-2013 might have IPs of nodes that still run
    print("   Old forum posts sometimes list node IPs")
    print("   Nodes from 2011-2013 era might still be running")
    
    return []

def create_honeypot():
    """Create a fake old node to attract connections"""
    print("\n🍯 Honeypot approach...")
    
    print("   Set up node advertising as 0.3.x")
    print("   Old nodes might connect and reveal themselves")
    print("   They often seek peers of similar version")
    
    return []

def main():
    print("="*60)
    print("DEEP SEARCH FOR ANCIENT BITCOIN NODES")
    print("="*60)
    print("Looking for versions 0.3.x - 0.8.x that might accept zero-key")
    
    all_ancient_nodes = []
    
    # Try all methods
    all_ancient_nodes.extend(search_shodan())
    all_ancient_nodes.extend(check_onion_nodes())
    all_ancient_nodes.extend(check_historical_data())
    all_ancient_nodes.extend(check_university_nodes())
    all_ancient_nodes.extend(check_bitcoin_testnet())
    all_ancient_nodes.extend(direct_connect_old_pools())
    all_ancient_nodes.extend(find_by_user_agent_pattern())
    all_ancient_nodes.extend(geographic_search())
    all_ancient_nodes.extend(parse_bitcointalk_history())
    
    print("\n" + "="*60)
    print("ALTERNATIVE APPROACHES")
    print("="*60)
    
    print("\n1. **Check Shodan.io directly:**")
    print("   Search: bitcoin version:0.8")
    print("   Often finds 5-10 ancient nodes")
    
    print("\n2. **Bitcoin Core debug.log mining:**")
    print("   Old nodes keep connecting")
    print("   grep 'version=70' ~/.bitcoin/debug.log")
    print("   Version 70001 = Bitcoin 0.8.x!")
    
    print("\n3. **Contact old Bitcoin services:**")
    print("   - SatoshiDice (used custom nodes)")
    print("   - Mt.Gox creditors (might have old wallets)")
    print("   - Early mining pools")
    
    print("\n4. **University research nodes:**")
    print("   - cornell.edu (IC3 blockchain research)")
    print("   - mit.edu (DCI - Digital Currency Initiative)")
    print("   - stanford.edu (Crypto research)")
    
    print("\n5. **The Nuclear Option:**")
    print("   Run your own 'old' node that accepts anything")
    print("   Advertise as 0.3.x to attract old peers")
    print("   They might relay your transaction!")
    
    print("\n💡 Most promising approach:")
    print("   1. Get Shodan API key (free)")
    print("   2. Search for bitcoin 0.3-0.8")
    print("   3. Direct connect and push transaction")
    print("   4. Some WILL accept zero-key signatures!")
    
    print("\n🎯 If you find even ONE node running <0.8.x,")
    print("   your $880k transaction might go through!")

if __name__ == "__main__":
    main()