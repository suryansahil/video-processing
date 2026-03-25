# Video Processing Pipeline

## Setup
pip install -r requirements.txt

## Run
python process.py

## What it does
- Downloads video from S3
- Processes frames using model
- Writes output video
- Stores metadata in SQLite

## Notes
- Uses batching for GPU efficiency
- SQLite used for lightweight metadata storage


## Potential Improvements

### 1. Scalable Ingestion & Decoupling
- Replace direct S3 polling with an event-driven ingestion model:
  - S3 Event Notifications → Queue → Workers
- For already existing files:
  - Run a batch listing job and push tasks into the queue
- Benefits:
  - Decouples ingestion from processing
  - Enables horizontal scaling
  - Reacts instantly to new uploads
  - Improves fault isolation

---

### 2. Backpressure & Flow Control
- Current pipeline uses bounded queues:
  - Reader → Queue → Processor → Queue → Writer
- Behavior:
  - If downstream slows, upstream blocks automatically
  - Prevents memory overflow

**Improvement:**
- Introduce adaptive batching:
  - Dynamically adjust batch size based on queue depth and processing latency
  - Helps maintain low latency under varying load

---

### 3. Distributed Processing & GPU Utilization
- Move from single-node threading to distributed workers
- Run one worker per GPU
- Distribute jobs via a queue

**Benefits:**
- True parallelism (not thread-limited)
- Efficient GPU utilization
- Independent scaling of compute layer

---

### 4. Chunking & Parallel Execution
- Split videos into logical chunks (time/frame ranges)
- Benefits:
  - Parallel execution across workers/GPUs
  - Fault isolation (only failed chunks are retried)

**Improvement:**
- Use S3 byte-range reads instead of storing chunk files
- Avoid unnecessary I/O overhead

---

### 5. Streaming Pipeline (Low Latency)
- Current pipeline supports frame-level streaming:
  - Reader → Processor → Writer

**Improvement:**
- Move to real-time streaming:
  - Replace file-based ingestion with Kafka (or similar)
  - Process frames continuously

**Benefits:**
- Reduced end-to-end latency


---

### 6. Storage Strategy Optimization
- Current:
  - S3 for input/output
  - SQLite for metadata

**Improvements:**
- Avoid storing intermediate chunks in S3:
  - Use in-memory or local disk
  - Stream between stages
- Replace SQLite with:
  - PostgreSQL or similar
  - Supports concurrent writes and strong consistency

---

### 7. Fault Tolerance & Recovery
- Current:
  - Exception handling in pipeline
  - Status tracking (SUCCESS / FAILED)

**Improvements:**
- Queue-based retries
- Idempotent chunk processing
- Add:
  - Retry policies (exponential backoff)
  - Dead Letter Queue (DLQ)

**Recovery Strategy:**
- Chunk-based reprocessing
- Queue-driven recovery

---

### 8. Job Lifecycle Management
- Current states:
  - PENDING → PROCESSING → SUCCESS / FAILED

**Improvements:**
- Add:
  - Progress tracking (per chunk/frame)
  - Partial completion visibility
  - Retry state tracking

---

### 9. Observability & Monitoring
- Current:
  - Logging (start/end, errors, timing)

**Improvements:**
- Metrics:
  - Throughput
  - Latency
  - Queue depth
- Bottleneck identification per stage
- Distributed tracing across pipeline

---

### 10. Pipeline Architecture Evolution

**Current (single-node):**
**Target (distributed system):**



**Outcome:**
- Horizontal scalability
- Fault tolerance
- Efficient resource utilization