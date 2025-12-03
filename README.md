# **AI Log Monitoring & Analysis System (With Ollama, Loki, Prometheus & ChromaDB Integration)**

## 📖 **Project Overview**

This repository contains a complete end-to-end system for **AI-powered log monitoring, analysis, and retrieval**, combining:

* **Real-time log aggregation** (Loki + Promtail)
* **Metrics monitoring** (Prometheus)
* **AI inference for log interpretation** (Ollama)
* **Vector storage for embeddings and retrieval** (ChromaDB)
* **A Flask-based API/UI** for interacting with the entire pipeline

The system is designed to read logs (simulated or real), index them, analyze them using an LLM, and make them retrievable through semantic search.
It is fully containerized using **Docker Compose**, allowing all services to run in a unified environment.

---

## 🚀 **Key Features**

### 🔹 **1. Centralized Log Collection (Loki + Promtail)**

* Promtail ingests logs from the filesystem or external sources
* Logs are forwarded to Loki for storage and querying
* Enables real-time aggregation and visualization

### 🔹 **2. Metrics Collection (Prometheus)**

* Prometheus monitors application metrics
* Enables system health monitoring and dashboard creation

### 🔹 **3. AI-Powered Log Analysis (Ollama)**

* The application connects to an external **Ollama** server
* Uses a local LLM (configured via `.env`) to:

  * Analyze logs
  * Detect potential issues
  * Generate summaries
  * Provide insights (AI-log component)

### 🔹 **4. Vector Search using ChromaDB**

* Logs or extracted text are embedded and stored in ChromaDB
* Supports semantic search
* Enables fast retrieval of related logs or patterns

### 🔹 **5. Flask Application Interface**

* Acts as the main backend service
* Communicates with Loki, Prometheus, Ollama, and ChromaDB
* Exposes API endpoints for log analysis, insights, and retrieval

### 🔹 **6. Docker Compose Integration**

All major components run together via:

```
docker-compose.yaml
```

---

## 📂 **Repository Structure**

| File / Directory      | Description                                               |
| --------------------- | --------------------------------------------------------- |
| `app.py`              | Main Flask backend for AI-log analysis and API endpoints. |
| `src/`                | Core source code: utilities, functions, model handlers.   |
| `templates/`          | HTML templates for the web interface.                     |
| `static/`             | Static assets (CSS, JS, images).                          |
| `prometheus/`         | Prometheus configuration files.                           |
| `promtail/`           | Promtail configuration for log ingestion.                 |
| `fake_logs/`          | Simulated logs used for testing the pipeline.             |
| `store_index.py`      | Script to create/manage the ChromaDB vector index.        |
| `requirements.txt`    | Python dependencies.                                      |
| `docker-compose.yaml` | Brings all services up in a single command.               |
| `.env`                | Environment variables (created by user, not committed).   |

---

## ⚙️ **Configuration Guide**

Before running the system, create a `.env` file at the project root:

### **Required Environment Variables**

| Category       | Variable          | Description                        |
| -------------- | ----------------- | ---------------------------------- |
| **Ollama**     | `OLLAMA_API_BASE` | URL of the Ollama server.          |
|                | `OLLAMA_MODEL`    | Model name used by Ollama.         |
| **Loki**       | `LOKI_URL`        | Loki endpoint for log aggregation. |
| **Prometheus** | `PROM_URL`        | Prometheus metrics endpoint.       |
| **Flask**      | `FLASK_ENV`       | Flask environment mode.            |
| **ChromaDB**   | `CHROMA_API_KEY`  | ChromaDB API key.                  |
|                | `CHROMA_TENANT`   | ChromaDB tenant ID.                |
|                | `CHROMA_DATABASE` | ChromaDB database name.            |

⚠️ Keep this file private and never commit real credentials.

---

## 🛠️ **Running the Application**

### **1. Install Dependencies**

If running outside Docker:

```bash
pip install -r requirements.txt
```

### **2. Start All Services using Docker**

```bash
docker-compose up --build
```

This launches:

* Flask application
* Prometheus
* Promtail
* Loki
* ChromaDB
* Any other included services

### **3. Access the System**

| Component  | URL                                              |
| ---------- | ------------------------------------------------ |
| Flask App  | [http://localhost](http://localhost):<your_port> |
| Loki       | [http://localhost:3100](http://localhost:3100)   |
| Prometheus | [http://localhost:9090](http://localhost:9090)   |

(Ollama runs externally on the host.)

---

## 📊 **Optional: Real Log Streaming with Kafka**

The system currently includes `fake_logs/`, but you can replace this with **Kafka** for real-time production logs.

### Steps:

1. Configure your applications to send logs to Kafka.
2. Modify ingestion services to read from Kafka topics.
3. Forward the data into Loki for indexing.
4. Use the AI + vector search to analyze and retrieve logs.

---

## 🧠 **How the AI Log Analysis Works**

1. Log entries are ingested (Promtail → Loki).
2. When a user requests analysis:

   * The Flask API fetches logs from Loki using `LOKI_URL`.
   * They are passed to an LLM via `OLLAMA_API_BASE`.
   * The model produces:

     * Summaries
     * Insights
     * Error diagnoses
3. Logs may also be embedded and saved in ChromaDB for future retrieval.
4. Users can query similar logs using semantic search.

---

## 👥 **Contributors**

* **CombatAFK378** (Maintainer)
* **CombatAF** (Contributor)

---

## 📄 **License**

This project is licensed under the **Apache-2.0 License**.

---

