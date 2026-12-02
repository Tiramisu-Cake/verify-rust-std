#!/usr/bin/python3 -I
"""`cbmc` shim for the UB census: record the peak RSS of each real CBMC process.

Installed as `cbmc` in a directory placed first on PATH. kani-driver starts `cbmc` by name and
reads its JSON from stdout, so this shim writes nothing to stdout. It forks the real CBMC (the next
`cbmc` on PATH), keeps stdin/stdout/stderr shared, and appends JSON lines to $CENSUS_RSS_LOG:

- `start`: pid, goto file, argv length;
- `beat`: every $CENSUS_BEAT_S seconds (default 10) the VmHWM high-water mark seen so far;
- `end`: wall time, `ru_maxrss` of the reaped child (KiB, authoritative), exit code or signal,
  and whether the census RSS cap killed it.

If the child's VmHWM exceeds $CENSUS_RSS_CAP_KIB (0 or unset: no cap) the shim kills it with
SIGKILL and exits 137, which kani-driver reports as OUT_OF_MEMORY. A child killed by a signal is
mirrored as exit 128+signal, the convention kani-driver applies to signals. kani-driver enforces
--harness-timeout by SIGKILL of this shim; the child has PR_SET_PDEATHSIG=SIGKILL, so it dies too,
and the last `beat` is then the only RSS record (a lower bound).
"""

import ctypes
import json
import os
import select
import signal
import sys
import time

PR_SET_PDEATHSIG = 1


def find_real_cbmc():
    me = os.path.realpath(__file__)
    my_dir = os.path.dirname(me)
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if not entry or os.path.realpath(entry) == my_dir:
            continue
        cand = os.path.join(entry, "cbmc")
        if os.path.isfile(cand) and os.access(cand, os.X_OK) and os.path.realpath(cand) != me:
            return cand
    return None


def goto_file(argv):
    for arg in reversed(argv):
        if arg.endswith(".out") and not arg.startswith("-"):
            return arg
    return None


def read_hwm_kib(pid):
    try:
        with open(f"/proc/{pid}/status", "rb") as status:
            for line in status:
                if line.startswith(b"VmHWM:"):
                    return int(line.split()[1])
    except (OSError, ValueError, IndexError):
        pass
    return 0


class Log:
    def __init__(self, path):
        self.path = path

    def write(self, record):
        if not self.path:
            return
        record["t"] = round(time.time(), 3)
        line = json.dumps(record, sort_keys=True) + "\n"
        try:
            fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
            try:
                os.write(fd, line.encode())
            finally:
                os.close(fd)
        except OSError as err:
            print(f"cbmc_wrap: cannot write {self.path}: {err}", file=sys.stderr)


def env_number(name, default, kind=float):
    raw = os.environ.get(name, "")
    try:
        return kind(raw) if raw else default
    except ValueError:
        return default


def main(argv):
    log = Log(os.environ.get("CENSUS_RSS_LOG", ""))
    cap = env_number("CENSUS_RSS_CAP_KIB", 0, int)
    sample = env_number("CENSUS_SAMPLE_S", 0.25)
    beat_every = env_number("CENSUS_BEAT_S", 10.0)
    real = find_real_cbmc()
    if real is None:
        print("cbmc_wrap: no real cbmc found on PATH", file=sys.stderr)
        log.write({"event": "error", "reason": "no real cbmc on PATH"})
        return 127

    parent = os.getpid()
    start = time.monotonic()
    pid = os.fork()
    if pid == 0:
        try:
            ctypes.CDLL(None, use_errno=True).prctl(PR_SET_PDEATHSIG, signal.SIGKILL, 0, 0, 0)
        except (OSError, AttributeError):
            pass
        if os.getppid() != parent:
            os._exit(137)
        try:
            os.execv(real, [real] + argv)
        except OSError:
            os._exit(127)

    goto = goto_file(argv)
    log.write({"event": "start", "pid": pid, "goto": goto, "real": real, "argc": len(argv)})
    try:
        pidfd = os.pidfd_open(pid)
        poller = select.poll()
        poller.register(pidfd, select.POLLIN)
    except (AttributeError, OSError):
        pidfd, poller = None, None

    peak, capped, last_beat = 0, False, start
    while True:
        done, status, usage = os.wait4(pid, os.WNOHANG)
        if done == pid:
            break
        peak = max(peak, read_hwm_kib(pid))
        if cap and peak > cap and not capped:
            capped = True
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        now = time.monotonic()
        if now - last_beat >= beat_every:
            last_beat = now
            log.write({"event": "beat", "pid": pid, "goto": goto, "hwm_kib": peak,
                       "elapsed_s": round(now - start, 3)})
        if poller is not None:
            poller.poll(int(sample * 1000))
        else:
            time.sleep(sample)
    if pidfd is not None:
        os.close(pidfd)

    wall = time.monotonic() - start
    record = {"event": "end", "pid": pid, "goto": goto, "wall_s": round(wall, 3),
              "maxrss_kib": max(peak, usage.ru_maxrss), "ru_maxrss_kib": usage.ru_maxrss,
              "hwm_sampled_kib": peak, "capped": capped, "cap_kib": cap}
    if os.WIFSIGNALED(status):
        record["signal"] = os.WTERMSIG(status)
        code = 128 + os.WTERMSIG(status)
    else:
        code = os.WEXITSTATUS(status)
    if capped:
        code = 137
    record["exit"] = code
    log.write(record)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
