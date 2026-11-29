#!/usr/bin/env bash
# run_all.sh – One-command reproduction with PASS/FAIL summary
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
	echo "ERROR: Run as root (sudo ./scripts/run_all.sh)" >&2
	exit 1
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT}"

FAIL_COUNT=0
declare -a STATUS_LINES=()

record() {
	local name="$1"
	local rc="$2"
	if [[ "$rc" -eq 0 ]]; then
		STATUS_LINES+=("PASS  ${name}")
	else
		STATUS_LINES+=("FAIL  ${name}")
		FAIL_COUNT=$((FAIL_COUNT + 1))
	fi
}

echo "=============================================="
echo " eBPF Bench – Full Reproduction"
echo "=============================================="
echo

if [[ "${SKIP_BASELINE:-0}" != "1" ]]; then
	echo "[1/3] Isolation + zero-load baseline"
	rc=0
	if [[ -x scripts/01-isolate.sh ]]; then
		./scripts/01-isolate.sh || rc=$?
	fi
	if [[ -x scripts/02-baseline-jitter.sh ]]; then
		chrt -f 99 taskset -c 2 ./scripts/02-baseline-jitter.sh 20 || rc=$?
	fi
	record "baseline (isolation + jitter)" "$rc"
	echo
else
	STATUS_LINES+=("SKIP  baseline (SKIP_BASELINE=1)")
fi

echo "[2/3] Experiment Set A – RingBuf vs Perf"
rc=0
if [[ -d experiments/set-a-ringbuf-vs-perf ]]; then
	pushd experiments/set-a-ringbuf-vs-perf >/dev/null
	if [[ ! -f bpf/vmlinux.h ]]; then
		bpftool btf dump file /sys/kernel/btf/vmlinux format c > bpf/vmlinux.h || rc=$?
	fi
	make all || rc=$?
	./scripts/run_comparison.sh || rc=$?
	popd >/dev/null
else
	rc=1
fi
record "Experiment Set A (RingBuf vs Perf)" "$rc"
echo

echo "[3/3] Experiment Set B – XDP vs TC vs fentry"
rc=0
if [[ -d experiments/set-b-xdp-tc-fentry ]]; then
	pushd experiments/set-b-xdp-tc-fentry >/dev/null
	if [[ ! -f bpf/vmlinux.h ]]; then
		bpftool btf dump file /sys/kernel/btf/vmlinux format c > bpf/vmlinux.h || rc=$?
	fi
	make all || rc=$?
	./scripts/run_comparison.sh || rc=$?
	popd >/dev/null
else
	rc=1
fi
record "Experiment Set B (XDP vs TC vs fentry)" "$rc"

echo
echo "=============================================="
echo " Summary"
echo "=============================================="
for line in "${STATUS_LINES[@]}"; do
	echo "  ${line}"
done
echo
if [[ "$FAIL_COUNT" -eq 0 ]]; then
	echo "Overall: PASS"
	echo "Results under:"
	echo "  experiments/set-a-ringbuf-vs-perf/results/"
	echo "  experiments/set-b-xdp-tc-fentry/results/"
	exit 0
else
	echo "Overall: FAIL (${FAIL_COUNT} step(s) failed)"
	echo "Check logs above for vmlinux.h, make, or run_comparison errors."
	exit 1
fi
