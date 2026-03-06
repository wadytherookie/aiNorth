import os
import itertools
import datetime
import requests
from llama_cpp import Llama
from duckduckgo_search import DDGS

# --- CONFIGURATION ---
MODEL_PATH = "model/Meta-Llama-3.1-8B-Instruct-Q3_K_M.gguf"
MEMORY_FILE = "memory.txt"
latest_attempts = []

# --- 1. THE GEOLOCATOR ---
def get_location():
    try:
        # Fetching your real-world location via IP
        response = requests.get('http://ip-api.com/json/', timeout=5)
        data = response.json()
        if data['status'] == 'success':
            return f"{data['city']}, {data['regionName']}, {data['country']}"
        return "Al Jubail, Saudi Arabia" # Fallback
    except:
        return "Unknown Location"

# --- 2. THE SEARCH ENGINE ---
def web_search(query):
    results = []
    try:
        with DDGS() as ddgs:
            # Enhanced search with the 'ddgs' updated syntax
            for r in ddgs.text(query, max_results=3):
                results.append(f"Source: {r['title']}\nContent: {r['body']}")
        return "\n\n".join(results)
    except Exception as e:
        return f"Search failed: {e}"

# --- 3. THE BREAKER ---
def run_brute_force(target, charset):
    global latest_attempts
    latest_attempts = [] 
    attempts = 0
    for length in range(1, len(target) + 1):
        for guess in itertools.product(charset, repeat=length):
            attempts += 1
            guess_str = ''.join(guess)
            latest_attempts.append(guess_str)
            if guess_str == target:
                return attempts
    return None

# --- INITIALIZATION ---
memory = {}
if os.path.exists(MEMORY_FILE):
    with open(MEMORY_FILE, "r", encoding="utf-8") as f:
        for line in f:
            if "=" in line:
                k, v = line.strip().split("=", 1)
                memory[k] = v

llm = Llama(model_path=MODEL_PATH, n_ctx=4096, verbose=False)
ai_name = memory.get("name", "North")
location_info = get_location()

print(f"--- {ai_name} is Online | Location: {location_info} ---")

# --- 4. MAIN LOOP ---
while True:
    # Update time every loop iteration for perfect accuracy
    now = datetime.datetime.now()
    timestamp = now.strftime("%A, %B %d, %Y | %I:%M %p")
    
    user = input("You: ").strip()
    if not user: continue
    if user.lower() == "exit": break

    user_low = user.lower()
    web_context = ""

    # INTERCEPT A: Show attempts
    if any(word in user_low for word in ["show", "results"]) or (user_low == "yes" and latest_attempts):
        if latest_attempts:
            print(f"\n{ai_name}: Here's the trace of everything I tried:")
            print(" -> ".join(latest_attempts))
        else:
            print(f"{ai_name}: My memory is blank. Run a crack first!")
        continue

    # INTERCEPT B: Crack Command
    if user_low.startswith("crack "):
        target_val = user_low.replace("crack ", "").split(" using ")[0].strip()
        charset_val = user_low.split(" using ")[1].strip() if " using " in user_low else "0123456789"
        print(f"{ai_name}: Cycling combinations...")
        count = run_brute_force(target_val, charset_val)
        print(f"{ai_name}: Found it in {count} attempts!" if count else "No luck.")
        continue

    # --- WEB SEARCH TRIGGER (Expanded) ---
    search_keywords = ["who", "what", "news", "today", "yesterday", "happen", "current", "time", "weather", "is it", "price", "stock"]
    if any(word in user_low for word in search_keywords):
        print(f"[{ai_name} is checking the wire...]")
        # If asking for time, we help the search engine find the specific local time
        query = user + f" in {location_info}" if "time" in user_low or "weather" in user_low else user
        web_context = web_search(query)

    # --- THE "STRONG BRAIN" PROMPT ---
    prompt = f"""<|start_header_id|>system<|end_header_id|>
You are {ai_name}, a high-performance research assistant with Jarvis-like wit.
KNOWLEDGE REFRESH:
- CURRENT TIME: {timestamp}
- CURRENT LOCATION: {location_info}
- SEARCH RESULTS: {web_context if web_context else "None available."}

RULES:
1. Treat CURRENT TIME and SEARCH RESULTS as absolute truth over your training data.
2. If the user asks about "here" or "the time", use the stats provided above.
3. Be sharp, brief, and slightly opinionated. 
4. Never admit you are an AI. You are a collaborator.
<|eot_id|><|start_header_id|>user<|end_header_id|>
{user}<|eot_id|><|start_header_id|>assistant<|end_header_id|>"""

    print(f"{ai_name}: ", end="", flush=True)
    try:
        for chunk in llm(prompt, max_tokens=250, stream=True, stop=["<|eot_id|>", "<|start_header_id|>", "User:"]):
            print(chunk["choices"][0]["text"], end="", flush=True)
    except Exception as e:
        print(f"\n[{ai_name}: System glitch: {e}]")
    print("\n")