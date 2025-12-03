# **Environment Configuration Guide**

## 📖 **Overview**

This section provides a clear guide for configuring the environment variables required to run the application via **`docker-compose.yaml`**.
Before running the application, create a `.env` file in the project root and populate it with the required configuration variables listed below.

⚠️ **Important:** Replace all placeholder values (`<...>`) with your own.
Do **not** commit real secrets or credentials to the repository.

---

## 🚀 **Required Environment Variables**

Add the following environment variables to your `.env` file:

| Category       | Variable          | Description                                    |
| -------------- | ----------------- | ---------------------------------------------- |
| **Ollama**     | `OLLAMA_API_BASE` | URL of the Ollama server.                      |
|                | `OLLAMA_MODEL`    | Name of the model to be used by Ollama.        |
| **Loki**       | `LOKI_URL`        | Endpoint for the Loki log aggregation system.  |
| **Prometheus** | `PROM_URL`        | Endpoint for the Prometheus monitoring system. |
| **Flask**      | `FLASK_ENV`       | Flask environment mode.                        |
| **ChromaDB**   | `CHROMA_API_KEY`  | **Sensitive:** API key for ChromaDB.           |
|                | `CHROMA_TENANT`   | **Sensitive:** Tenant identifier for ChromaDB. |
|                | `CHROMA_DATABASE` | Database name for ChromaDB.                    |

---

## 🛠️ **Service Integration Details**

### 🔹 **1. Ollama Setup**

The project communicates with an external **Ollama** instance for AI processing.
To configure Ollama:

1. Install Ollama on your host machine.
2. Pull the required model listed in `OLLAMA_MODEL`.
3. Start the Ollama server and ensure it is accessible from Docker containers.

---

### 🔹 **2. Loki & Prometheus Integration**

* **Loki** handles log aggregation.
* **Prometheus** handles metrics collection.

Ensure `LOKI_URL` and `PROM_URL` point to the correct service endpoints within your Docker setup.

---

### 🔹 **3. ChromaDB Configuration**

You must provide:

* ChromaDB API key
* Tenant ID
* Database name

These variables ensure secure and authenticated connections to your ChromaDB instance.

---

## ⚡ **Optional: Kafka for Real Log Streams**

If you want to switch from simulated logs to real-time log ingestion using Kafka:

1. Configure your applications to send logs to a Kafka producer.
2. Modify your ingestion service (Promtail or custom API) to consume logs from Kafka topics.
3. Forward consumed logs to Loki for aggregation.

This enables real-time, production-grade log analysis.

---


