
### Baseline Sample Results

This folder contains **sample outputs** of the isolation and baseline scripts.

You do **not** need to run the scripts to understand the expected results.

| File | Description |
|------|-------------|
| `sample-01-isolate.txt` | Example output of `01-isolate.sh` |
| `sample-02-baseline-jitter.txt` | Example output of a good zero-load baseline run |

These samples assume a reasonably well-isolated machine.

### Quick Start (Baseline)
```text
#### 1. Compile the measurement tool
gcc -O2 -o scripts/jitter_measure scripts/jitter_measure.c

#### 2. Apply isolation settings
sudo ./scripts/01-isolate.sh

#### 3. Run zero-load baseline (recommended way)
sudo chrt -f 99 taskset -c 2 ./scripts/02-baseline-jitter.sh 30
```

