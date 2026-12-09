#!/usr/bin/python3 -I
"""`cbmc` shim for the UB census: record the peak RSS of each real CBMC and its children.

Installed as `cbmc` in a directory placed first on PATH. kani-driver starts `cbmc` by name and
reads its JSON from stdout, so this shim writes nothing to stdout. It forks the real CBMC (the next
`cbmc` on PATH) into a new process group whose id is the CBMC pid, keeps stdin/stdout/stderr
shared, and appends JSON lines to $CENSUS_RSS_LOG. The group matters because CBMC runs an external
SAT solver (kissat for `#[kani::solver(kissat)]`) as a child process: the group is CBMC plus that
solver, and the shim measures, caps and kills the group, not CBMC alone.

- `start`: pid (= process group id), goto file, argv length;
- `beat`: every $CENSUS_BEAT_S seconds (default 10) the peak seen so far: `hwm_kib` is the larger
  of CBMC's VmHWM and the sampled sum of VmRSS over the group;
- `end`: wall time, `ru_maxrss` of the reaped child (KiB; the kernel folds in waited-for
  children, so it is the largest single process, not the sum), the sampled group peak
  `group_peak_kib`, `maxrss_kib` = the larger of the two, the most processes seen in the group,
  exit code or signal, and whether the census RSS cap killed it.

If the group exceeds $CENSUS_RSS_CAP_KIB (0 or unset: no cap) the shim kills the whole group with
SIGKILL and exits 137, which kani-driver reports as OUT_OF_MEMORY. After the child is reaped, the
shim kills whatever is left in its group, so a solver never outlives its CBMC. A child killed by a
signal is mirrored as exit 128+signal, the convention kani-driver applies to signals.
kani-driver enforces --harness-timeout by SIGKILL of this shim; the child has
PR_SET_PDEATHSIG=SIGKILL, so CBMC dies too, the census memguard (`census.py memguard`) kills the
rest of the group within a second, and the last `beat` is then the only RSS record (a lower bound).
"""

import ctypes
import json
import os
import select
import signal
import sys
import threading
import time
import re

PR_SET_PDEATHSIG = 1
PROC = "/proc"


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


def status_kib(pid, field):
    try:
        with open(f"{PROC}/{pid}/status", "rb") as status:
            for line in status:
                if line.startswith(field):
                    return int(line.split()[1])
    except (OSError, ValueError, IndexError):
        pass
    return 0


def group_members(pgid):
    """Pids whose process group is pgid (field 5 of /proc/<pid>/stat, after the comm)."""
    members = []
    try:
        entries = os.listdir(PROC)
    except OSError:
        return members
    for entry in entries:
        if not entry.isdigit():
            continue
        try:
            with open(f"{PROC}/{entry}/stat", "rb") as handle:
                rest = handle.read().rsplit(b")", 1)[1].split()
            if int(rest[2]) == pgid:
                members.append(int(entry))
        except (OSError, ValueError, IndexError):
            continue
    return members


def kill_group(pgid):
    try:
        os.killpg(pgid, signal.SIGKILL)
        return True
    except (ProcessLookupError, PermissionError):
        return False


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


PHASE_VALUE = re.compile(rb'"messageText"\s*:\s*("(?:\\.|[^"\\])*")')
PHASE_PATTERNS = {
    "symex_s": re.compile(r"Runtime Symex:\s*([0-9.eE+-]+)s"),
    "solver_s": re.compile(r"Runtime Solver:\s*([0-9.eE+-]+)s"),
    "decision_procedure_s": re.compile(r"Runtime decision procedure:\s*([0-9.eE+-]+)s"),
}


def write_all(fd, data):
    view = memoryview(data)
    while view:
        count = os.write(fd, view)
        view = view[count:]


def extract_phase_messages(data, carry, log, pid, goto):
    """Inspect JSON-UI messages with bounded memory; stdout itself is tee'd byte-for-byte."""
    old_len = len(carry)
    pending = carry + data
    for match in PHASE_VALUE.finditer(pending):
        if match.end() <= old_len:
            continue
        try:
            message = json.loads(match.group(1).decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            continue
        values = {}
        for key, pattern in PHASE_PATTERNS.items():
            found = pattern.search(message)
            if found:
                try:
                    values[key] = float(found.group(1))
                except ValueError:
                    pass
        if values:
            log.write({"event": "phase", "pid": pid, "goto": goto, **values})
    # A messageText field is normally short. Cap parser carry so unusual output cannot add
    # unbounded overhead; losing phase telemetry never changes stdout or the CBMC result.
    return pending[-4096:]


def env_number(name, default, kind=float):
    raw = os.environ.get(name, "")
    try:
        return kind(raw) if raw else default
    except ValueError:
        return default


def main(argv):
    log = Log(os.environ.get("CENSUS_RSS_LOG", ""))
    phase_log = Log(os.environ.get("CENSUS_PHASE_LOG", ""))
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
    capture_stdout = bool(phase_log.path and "--json-ui" in argv)
    if capture_stdout:
        read_out, write_out = os.pipe()
    else:
        read_out = write_out = None
    pid = os.fork()
    if pid == 0:
        if capture_stdout:
            os.close(read_out)
            os.dup2(write_out, 1)
            os.close(write_out)
        try:
            os.setpgid(0, 0)
        except OSError:
            os._exit(126)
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
    if capture_stdout:
        os.close(write_out)
    try:
        os.setpgid(pid, pid)  # also from the parent, so the group exists before any sampling
    except OSError:
        pass  # the child already did it, or already exec'd

    goto = goto_file(argv)
    log.write({"event": "start", "pid": pid, "pgid": pid, "goto": goto, "real": real,
               "argc": len(argv)})
    try:
        pidfd = os.pidfd_open(pid)
        poller = select.poll()
        poller.register(pidfd, select.POLLIN)
    except (AttributeError, OSError):
        pidfd, poller = None, None
    peak, group_peak, most, capped, last_beat = 0, 0, 0, False, start
    stdout_thread = None
    if capture_stdout:
        def forward_stdout():
            carry = b""
            relay = True
            while True:
                chunk = os.read(read_out, 65536)
                if not chunk:
                    return
                if relay:
                    try:
                        write_all(1, chunk)
                    except BrokenPipeError:
                        relay = False
                carry = extract_phase_messages(chunk, carry, phase_log, pid, goto)

        stdout_thread = threading.Thread(target=forward_stdout, daemon=True)
        stdout_thread.start()
    while True:
        done, status, usage = os.wait4(pid, os.WNOHANG)
        if done == pid:
            break
        members = group_members(pid)
        most = max(most, len(members))
        group_now = sum(status_kib(m, b"VmRSS:") for m in members)
        group_peak = max(group_peak, group_now)
        peak = max(peak, status_kib(pid, b"VmHWM:"), group_peak)
        if cap and peak > cap and not capped:
            capped = True
            kill_group(pid)
        now = time.monotonic()
        if now - last_beat >= beat_every:
            last_beat = now
            log.write({"event": "beat", "pid": pid, "goto": goto, "hwm_kib": peak,
                       "group_kib": group_now, "procs": len(members),
                       "elapsed_s": round(now - start, 3)})
        if poller is not None:
            poller.poll(int(sample * 1000))
        else:
            time.sleep(sample)
    if pidfd is not None:
        os.close(pidfd)
    wall = time.monotonic() - start
    leftovers = group_members(pid)
    if leftovers:
        kill_group(pid)  # a solver must not outlive its CBMC
    if stdout_thread is not None:
        stdout_thread.join()
        os.close(read_out)

    record = {"event": "end", "pid": pid, "goto": goto, "wall_s": round(wall, 3),
              "maxrss_kib": max(peak, usage.ru_maxrss), "ru_maxrss_kib": usage.ru_maxrss,
              "group_peak_kib": group_peak, "hwm_sampled_kib": peak, "max_procs": most,
              "leftovers_killed": len(leftovers), "capped": capped, "cap_kib": cap}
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
