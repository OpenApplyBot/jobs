"""Ordered CPU work with bounded submission and one owner for output writes."""
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from itertools import islice
import multiprocessing
import os
from pathlib import Path
import time


def capacity():
    cores = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()
        if quota != "max":
            cores = min(cores, max(1, int(quota) // int(period)))
        available = int(Path("/proc/meminfo").read_text().split("MemAvailable:")[1].split()[0]) // 1024
        limit = Path("/sys/fs/cgroup/memory.max").read_text().strip()
        if limit != "max":
            usage = int(Path("/sys/fs/cgroup/memory.current").read_text())
            available = min(available, (int(limit) - usage) // 1024**2)
        reserve = int(os.environ.get("OPENAPPLY_RESERVE_MB", "3072"))
        # Reserve at least the current process high-water mark per additional worker.
        import resource
        worker_mb = max(1, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
        return max(1, min(cores, (available - reserve) // worker_mb))
    except (OSError, ValueError, IndexError):
        return 1


def transform(function, batch):
    return [function(item) for item in batch]


def ordered_map(function, items, *, enabled, stage, batch_size=256, context="spawn"):
    if not enabled:
        yield from map(function, items)
        return
    iterator = iter(items)
    first = list(islice(iterator, batch_size))
    ceiling = capacity()
    if len(first) < batch_size or ceiling <= 1:
        yield from map(function, first)
        yield from map(function, iterator)
        return
    pending = deque()
    target = min(2, ceiling)
    sampled = time.monotonic()
    pool = ProcessPoolExecutor(max_workers=ceiling, mp_context=multiprocessing.get_context(context))
    try:
        batch = first
        while batch or pending:
            while batch and len(pending) < target:
                future = pool.submit(transform, function, batch)
                pending.append((batch, future))
                batch = list(islice(iterator, batch_size))
            rows = pending[0][1].result()
            pending.popleft()
            yield from rows
            if time.monotonic() - sampled >= .5:
                allowed = capacity()
                target = min(ceiling, allowed, target + 1)
                sampled = time.monotonic()
                print(f"controller: {stage} active batch limit={target} queued={len(pending)}", flush=True)
    except BrokenProcessPool:
        # Only pure transformations run in children. Replay uncommitted batches in order.
        for outstanding, _ in pending:
            yield from map(function, outstanding)
        yield from map(function, batch)
        yield from map(function, iterator)
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
