# Privix: Privacy-Preserving Hybrid (MixNet + Tor + Secure Aggregation) System

### `Quick Start`

1. `Run MixNodes & Aggregator` (in four terminals):

   ```bash
   python -m mixnodes.mixnode1
   python -m mixnodes.mixnode2
   python -m mixnodes.mixnode3
   python -m aggregator.aggregator
   ```

2. `Run clients simulation` (fifth terminal):

   ```bash
   python -m run_simulation
   ```

   - Output: Aggregated values and original client values for verification.
   - Optional: Increase `N_CLIENTS` or set `USE_CASE="poll"`.

3. `Visualize & analyze` (sixth terminal):

   ```bash
   python -m visualize
   python -m analyze_metrics
   python -m analyze_aggregation
   python -m run_analysis
   ```

4. `Run Tor` (seventh terminal):

   ```bash
   cd D:\Program_Files\tor
   tor.exe -f .\torrc
   ```

   - `torrc` manages hidden services for MixNodes and aggregator (.onion address for mixnodes and aggregator will be found in `hidden` ).

---

## `Features`

### 1. Core Architecture

- `MixNet`

  - Multi-hop anonymization: Messages pass through 3 MixNodes.
  - Shuffling & queueing: Reduces linkability.
  - Queue-length metrics & event logging for monitoring.
- `Tor Integration`

  - Optional anonymity layer via hidden services.
  - SOCKS5 connectivity, configurable at init.
- `Secure Aggregation`

  - Masked aggregation, fault-tolerant, correctness verified.
  - Low-bit uniformity check for randomness.

### 2. Client & Messaging

- Clients send timestamped messages.
- Init messages configure runtime & Tor.
- Metrics logged per message: timestamps, queue length, dummy traffic.

### 3. Benchmarking & Privacy Metrics

- `Correctness:` Verifies aggregator output matches expected sum.
- `Anonymity:` Queue lengths & entropy per node.
- `Timing correlation:` Spearman rank correlation of send/receive times.
- `Mask randomness:` Chi-square on low 16 bits.
- `Dropout robustness:` Simulated missing clients, reports match rate.
- `Tor detection:` Checks Tor usage and hidden service endpoints.

### 4. Logging & Monitoring

- Structured JSON logs for metrics & benchmarks.
- Pretty-print summaries and post-processing JSON outputs.

### 5. Deployment & Config

- Dual transport: TCP or Tor.
- Configurable ports: MixNodes 8001–8003, Aggregator 9000.
- Dynamic init messages for flexible deployment.

### 6. Security & Privacy

- Client unlinkability via shuffling + Tor.
- Confidential aggregation with masked values.
- Resistant to dropouts & timing leaks.
- Low-bit leakage checks to prevent data exposure.

### 7. Extensibility

- Tor latency benchmarking.
- Multiple MixNet topologies.
- Large-scale client batching.
- Dummy traffic for added anonymity.

---

### `Summary`

| Component              | Purpose                                  |
| ---------------------- | ---------------------------------------- |
| `MixNet`             | Anonymize messages, shuffle traffic      |
| `Secure Aggregation` | Masked computation to hide client values |
| `Tor`                | Optional network-level anonymity         |

Supports `full benchmarking`: correctness, anonymity, timing, masking randomness, with structured logging for analysis.

