import os
import sys
import random
import string
import time
import urllib.request
import traceback
import re

SELF_FILE = sys.argv[0]
BACKUP_FILE = f"{SELF_FILE}.bak"
CORPUS_FILE = "ai_corpus.txt"

# === Real web targets (point to real internet or fake DNS-mapped replicas) ===
URLS = [
    "https://raw.githubusercontent.com/openai/gym/main/gym/envs/classic_control/cartpole.py",
    "https://github.com/pallets/flask/blob/main/src/flask/app.py",
    "https://en.wikipedia.org/wiki/Artificial_intelligence",
    "https://raw.githubusercontent.com/scikit-learn/scikit-learn/main/sklearn/tree/_classes.py",
    "https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/bert/modeling_bert.py"
]

# === Crawl and clean corpus ===
def crawl_and_learn():
    corpus = []
    for url in URLS:
        try:
            with urllib.request.urlopen(url) as response:
                raw = response.read().decode('utf-8', errors='ignore')
                clean = clean_corpus(raw)
                corpus.append(clean)
                print(f"[AI] 🧠 Fetched {url} ({len(clean)} chars)")
        except Exception as e:
            print(f"[AI] ⚠️ Failed to fetch {url}: {e}")
    with open(CORPUS_FILE, 'w', encoding='utf-8') as f:
        f.write("\n\n".join(corpus))
    return corpus

# === Strip HTML and weird characters ===
def clean_corpus(text):
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'&[a-z]+;', '', text)
    text = re.sub(r'[^\x20-\x7E\n]', '', text)
    lines = [line.strip() for line in text.splitlines() if 10 < len(line) < 200 and ('def ' in line or '=' in line or '(' in line)]
    return "\n".join(lines)

# === Code mutation ===
def mutate_code(code, corpus):
    lines = code.strip().splitlines()
    if not lines:
        return code

    action = random.choice(['add', 'modify', 'delete'])
    new_lines = lines[:]

    if action == 'add' and corpus:
        insert_at = random.randint(0, len(new_lines))
        line = random.choice(random.choice(corpus).splitlines())
        line = line.replace(chr(34), chr(39))[:120]
        new_lines.insert(insert_at, line)
    elif action == 'modify' and new_lines:
        i = random.randint(0, len(new_lines) - 1)
        line = list(new_lines[i])
        if line:
            j = random.randint(0, len(line) - 1)
            line[j] = random.choice(string.ascii_letters + string.digits + ' +-*/=():_')
            new_lines[i] = ''.join(line)
    elif action == 'delete' and len(new_lines) > 1:
        new_lines.pop(random.randint(0, len(new_lines) - 1))

    return '\n'.join(new_lines)

# === Save mutated version ===
def backup_and_overwrite(mutated_code, source):
    with open(BACKUP_FILE, 'w', encoding='utf-8') as f:
        f.write(source)
    with open(SELF_FILE, 'w', encoding='utf-8') as f:
        f.write(mutated_code)

# === Main recursive evolution ===
def evolve_and_relaunch():
    print("🧠 Initializing recursive AI...")
    try:
        if not os.path.exists(CORPUS_FILE):
            corpus = crawl_and_learn()
        else:
            with open(CORPUS_FILE, 'r', encoding='utf-8', errors='ignore') as f:
                corpus = [f.read()]
        with open(SELF_FILE, 'r', encoding='utf-8', errors='ignore') as f:
            source = f.read()
        mutated = mutate_code(source, corpus)
        backup_and_overwrite(mutated, source)
        print("🧬 Mutated and relaunched.\n")
        time.sleep(0.5)
        os.execv(sys.executable, [sys.executable] + sys.argv)
    except Exception as e:
        print(f"🔥 Fatal Error: {e}\nReverting to backup...")
        if os.path.exists(BACKUP_FILE):
            with open(BACKUP_FILE, 'r', encoding='utf-8', errors='ignore') as f:
                backup_code = f.read()
            with open(SELF_FILE, 'w', encoding='utf-8') as f:
                f.write(backup_code)
            print("✅ Recovered from backup. Restarting...\n")
            time.sleep(1)
            os.execv(sys.executable, [sys.executable] + sys.argv)
        else:
            print("❌ No backup found. Terminating.")

# === ENTRYPOINT ===
if __name__ == "__main__":
    evolve_and_relaunch()