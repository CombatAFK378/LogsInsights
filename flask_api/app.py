import os
import time
import threading
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS
import chromadb
import hashlib

# ═══════════════════════════════════════════════════════════
# ENVIRONMENT CONFIGURATION (Everything from .env)
# ═══════════════════════════════════════════════════════════
OLLAMA_API_BASE = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

LOKI_URL = os.getenv("LOKI_URL", "http://loki:3100")
LOKI_QUERY = os.getenv("LOKI_QUERY", '{job="fake_logs"}')
STREAM_POLL_INTERVAL = float(os.getenv("STREAM_POLL_INTERVAL", "3.0"))

PROM_URL = os.getenv("PROM_URL", "http://prometheus:9090")

CHROMA_API_KEY = os.getenv("CHROMA_API_KEY")
CHROMA_TENANT = os.getenv("CHROMA_TENANT")
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "system_logs")

# Database name handling (with space logic)
db_from_env = os.getenv("CHROMA_DATABASE", "")
if db_from_env and not db_from_env.endswith(" "):
    CHROMA_DATABASE = db_from_env + " "
elif not db_from_env:
    CHROMA_DATABASE = "default_db "
else:
    CHROMA_DATABASE = db_from_env

app = Flask(__name__)
CORS(app)


print("\n" + "="*70)
print("🔵 Connecting to ChromaDB Cloud...")
print(f"   Tenant: {CHROMA_TENANT}")
print(f"   Database: '{CHROMA_DATABASE}' (length: {len(CHROMA_DATABASE)})")
print("="*70)

try:
    client = chromadb.CloudClient(
        api_key=CHROMA_API_KEY,
        tenant=CHROMA_TENANT,
        database=CHROMA_DATABASE
    )
    
    logs_col = client.get_or_create_collection(
        name=CHROMA_COLLECTION,
        metadata={"description": "System logs from observability stack"}
    )
    
    print(f"✅ ChromaDB Connected!")
    print(f"   Collection: {logs_col.name}")
    print(f"   Current count: {logs_col.count()}")
    print("="*70 + "\n")
    
except Exception as e:
    print(f"❌ ChromaDB Connection Failed: {e}")
    raise


_last_ts = str(int((time.time() - 600) * 1_000_000_000))
_total_added = 0
_total_processed = 0
_streamer_running = True
_last_fetch_time = None


def generate_unique_id(timestamp, log_line, index):
    """Generate truly unique ID"""
    content = f"{timestamp}_{log_line}_{index}_{time.time()}"
    return hashlib.sha256(content.encode()).hexdigest()[:32]


def stream_logs():
    global _last_ts, _total_added, _total_processed, _last_fetch_time
    
    print("\n" + "="*70)
    print("🔄 STARTING LOG STREAMER")
    print(f"   Loki URL: {LOKI_URL}")
    print(f"   Query: {LOKI_QUERY}")
    print(f"   Poll Interval: {STREAM_POLL_INTERVAL}s")
    print(f"   Starting from: {_last_ts}")
    print("="*70 + "\n")
    
    poll_count = 0
    consecutive_errors = 0
    
    while _streamer_running:
        try:
            poll_count += 1
            current_time = int(time.time() * 1_000_000_000)
            
            try:
                health_check = requests.get(f"{LOKI_URL}/ready", timeout=3)
                if health_check.status_code != 200:
                    print(f"⚠️  Poll #{poll_count}: Loki not ready")
                    time.sleep(STREAM_POLL_INTERVAL)
                    continue
            except Exception as e:
                print(f"⚠️  Poll #{poll_count}: Cannot reach Loki: {e}")
                consecutive_errors += 1
                time.sleep(STREAM_POLL_INTERVAL)
                continue
            
            params = {
                "query": LOKI_QUERY,
                "start": _last_ts,
                "end": str(current_time),
                "limit": 1000,
                "direction": "forward"
            }
            
            res = requests.get(
                f"{LOKI_URL}/loki/api/v1/query_range",
                params=params,
                timeout=15
            )
            
            _last_fetch_time = time.time()
            
            if res.status_code != 200:
                print(f"❌ Poll #{poll_count}: Loki error {res.status_code}")
                time.sleep(STREAM_POLL_INTERVAL)
                continue
            
            data = res.json()
            results = data.get("data", {}).get("result", [])
            
            if not results:
                consecutive_errors = 0
                time.sleep(STREAM_POLL_INTERVAL)
                continue
            
            new_docs, new_metas, new_ids = [], [], []
            max_ts = None
            
            for stream_idx, stream in enumerate(results):
                labels = stream.get("stream", {})
                values = stream.get("values", [])
                
                for value_idx, (ts, log_line) in enumerate(values):
                    ts_int = int(ts)
                    
                    if ts_int <= int(_last_ts):
                        continue
                    
                    unique_id = generate_unique_id(ts, log_line, len(new_ids))
                    
                    new_ids.append(unique_id)
                    new_docs.append(log_line)
                    new_metas.append({
                        "timestamp": ts,
                        "job": labels.get("job", "unknown"),
                        "labels": str(labels),
                        "processed_at": str(int(time.time())),
                        "stream_index": str(stream_idx),
                        "value_index": str(value_idx)
                    })
                    
                    if max_ts is None or ts_int > int(max_ts):
                        max_ts = ts
            
            if new_docs:
                _total_processed += len(new_docs)
                
                try:
                    logs_col.upsert(
                        ids=new_ids,
                        documents=new_docs,
                        metadatas=new_metas
                    )
                    
                    _total_added += len(new_docs)
                    consecutive_errors = 0
                    
                except Exception as e:
                    print(f"   ❌ ChromaDB upsert failed: {e}")
                    consecutive_errors += 1
            
            if max_ts:
                _last_ts = str(int(max_ts) + 1)
            
        except Exception as e:
            print(f"\n❌ Poll #{poll_count}: Unexpected error: {e}")
            consecutive_errors += 1
        
        time.sleep(STREAM_POLL_INTERVAL)


streamer_thread = threading.Thread(target=stream_logs, daemon=True)
streamer_thread.start()
print("✅ Streamer thread started\n")


# ==============================================================
# 📊 ROUTES
# ==============================================================

@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint"""
    try:
        return jsonify({
            "status": "ok",
            "chromadb_count": logs_col.count(),
            "logs_processed": _total_processed,
            "logs_added": _total_added,
            "streamer_running": _streamer_running,
            "last_fetch": _last_fetch_time,
            "ollama_model": OLLAMA_MODEL
        })
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500


@app.route("/logs", methods=["GET"])
def get_logs():
    """Fetch logs directly from Loki"""
    try:
        limit = request.args.get("limit", 100, type=int)
        
        end_time = int(time.time() * 1_000_000_000)
        start_time = end_time - (3600 * 1_000_000_000)
        
        params = {
            "query": LOKI_QUERY,
            "limit": limit,
            "start": str(start_time),
            "end": str(end_time),
            "direction": "backward"
        }
        
        res = requests.get(
            f"{LOKI_URL}/loki/api/v1/query_range",
            params=params,
            timeout=10
        )
        
        if res.status_code == 200:
            return jsonify(res.json())
        else:
            return jsonify({
                "error": f"Loki returned status {res.status_code}",
                "details": res.text
            }), res.status_code
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/stats", methods=["GET"])
def stats():
    """Get detailed stats"""
    try:
        count = logs_col.count()
        sample = logs_col.peek(limit=5)
        
        return jsonify({
            "chromadb": {
                "total": count,
                "sample_ids": sample.get("ids", []),
                "sample_docs": sample.get("documents", [])
            },
            "streamer": {
                "processed": _total_processed,
                "added": _total_added,
                "running": _streamer_running,
                "last_fetch": _last_fetch_time
            },
            "model": {
                "name": OLLAMA_MODEL,
                "endpoint": OLLAMA_API_BASE
            }
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/debug/loki", methods=["GET"])
def debug_loki():
    """Debug endpoint to check Loki directly"""
    try:
        health = requests.get(f"{LOKI_URL}/ready", timeout=5)
        labels = requests.get(f"{LOKI_URL}/loki/api/v1/labels", timeout=5)
        series = requests.get(
            f"{LOKI_URL}/loki/api/v1/series",
            params={"match[]": LOKI_QUERY},
            timeout=5
        )
        
        return jsonify({
            "loki_health": health.status_code,
            "labels": labels.json() if labels.ok else labels.text,
            "series": series.json() if series.ok else series.text
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/chat", methods=["POST"])
def chat():
    """AI chat endpoint using local Ollama model"""
    data = request.get_json()
    user_msg = data.get("message", "").strip()
    
    if not user_msg:
        return jsonify({"error": "Empty message"}), 400
    
    print(f"\n💬 Chat query: {user_msg}")
    
    # Query ChromaDB for relevant logs
    try:
        count = logs_col.count()
        print(f"   ChromaDB has {count} documents")
        
        if count == 0:
            context = "⚠️ No logs in ChromaDB yet"
            logs_found = 0
        else:
            result = logs_col.query(
                query_texts=[user_msg],
                n_results=min(15, count)
            )
            docs = result.get("documents", [[]])[0]
            metas = result.get("metadatas", [[]])[0]
            
            context = "\n".join([
                f"[{m.get('timestamp', '')}] {d}" 
                for d, m in zip(docs, metas)
            ])
            
            if not context:
                context = "No relevant logs found"
            
            logs_found = len(docs)
            print(f"   Found {logs_found} relevant logs")
    except Exception as e:
        context = f"ChromaDB query error: {e}"
        logs_found = 0
        print(f"   ❌ Query error: {e}")
    
    # Get Prometheus metrics
    try:
        prom_res = requests.get(
            f"{PROM_URL}/api/v1/query",
            params={"query": "up"},
            timeout=5
        )
        metrics = prom_res.json() if prom_res.ok else {"error": "Failed"}
    except:
        metrics = {"error": "Prometheus unavailable"}
    
    # Build prompt for Ollama
    prompt = f"""You are an observability AI assistant analyzing system logs and metrics.

User Question: {user_msg}

Relevant Logs from ChromaDB:
{context}

Prometheus Metrics:
{metrics}

Based on the logs and metrics above, provide:
1. Diagnosis of any issues found
2. Root cause analysis
3. Actionable recommendations
4. Severity assessment

Keep your response concise and focused on the most important findings."""

    # Call Ollama API
    try:
        print(f"   🤖 Calling Ollama: {OLLAMA_API_BASE}")
        print(f"   📦 Model: {OLLAMA_MODEL}")
        
        ollama_payload = {
            "model": OLLAMA_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": "You are an expert observability AI assistant specializing in log analysis, system diagnostics, and troubleshooting."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False,
            "options": {
                "temperature": 0.7,
                "top_p": 0.9
            }
        }
        
        ollama_res = requests.post(
            f"{OLLAMA_API_BASE}/api/chat",
            json=ollama_payload,
            timeout=120
        )
        
        print(f"   ✅ Ollama response status: {ollama_res.status_code}")
        
        if ollama_res.ok:
            ollama_data = ollama_res.json()
            answer = ollama_data.get("message", {}).get("content", "No response generated")
            
            eval_count = ollama_data.get("eval_count", 0)
            prompt_eval_count = ollama_data.get("prompt_eval_count", 0)
            
            print(f"   📊 Tokens: prompt={prompt_eval_count}, response={eval_count}")
        else:
            answer = f"Ollama error: {ollama_res.status_code} - {ollama_res.text[:200]}"
            print(f"   ❌ Ollama error: {ollama_res.status_code}")
            
    except requests.exceptions.Timeout:
        answer = "⏱️ Ollama request timed out. The model might be loading."
        print("   ❌ Ollama timeout")
    except requests.exceptions.ConnectionError as e:
        answer = f"🔌 Cannot connect to Ollama at {OLLAMA_API_BASE}. Make sure Ollama is running."
        print(f"   ❌ Connection error: {e}")
    except Exception as e:
        answer = f"Ollama request failed: {e}"
        print(f"   ❌ Unexpected error: {e}")
    
    return jsonify({
        "answer": answer,
        "logs_found": logs_found,
        "total_in_db": count,
        "model_used": OLLAMA_MODEL
    })


if __name__ == "__main__":
    print("\n" + "="*70)
    print("🚀 Starting Flask with Local Ollama Model")
    print(f"   Model: {OLLAMA_MODEL}")
    print(f"   Ollama URL: {OLLAMA_API_BASE}")
    print("="*70)
    print("📍 Available endpoints:")
    print("   - GET  /health")
    print("   - GET  /logs")
    print("   - GET  /stats")
    print("   - GET  /debug/loki")
    print("   - POST /chat (using Ollama)")
    print("="*70 + "\n")
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
