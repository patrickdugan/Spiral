"""Reproduce the SHRINCS signer-state experiments on Linux with Python 3.11+."""
import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import closing
import hashlib
import json
import multiprocessing as mp
from pathlib import Path
import platform
import runpy
import signal
import sqlite3
import sys
import tempfile
from time import monotonic_ns
from types import SimpleNamespace
from urllib.request import urlopen

from signer_fixture import Fixture, StateError

PIN = "72c56c18557e030ac49fe7ade8ba054685540d03"
DIGEST = "cd481acc116bab3ada824498389e76735ca4a8f0beccfa7ee0fb8ab22228778a"
URL = f"https://raw.githubusercontent.com/SHRINCS/shrincs-bip/{PIN}/impl/shrincs.py"
CTX = b"Spiral disposable signer-state tests"
WORKERS, ROUNDS = 8, 4


def check(predicate, explanation):
    if not predicate:
        raise AssertionError(explanation)


def prepare_reference(path, root):
    if path is None:
        with urlopen(URL, timeout=30) as response:
            code = response.read(100_000)
    else:
        code = path.read_bytes()
    check(hashlib.sha256(code).hexdigest() == DIGEST, "unexpected reference revision")
    local = root / "shrincs.py"
    local.write_bytes(code)
    return local


def load_reference(local):
    check(hashlib.sha256(local.read_bytes()).hexdigest() == DIGEST, "reference mismatch")
    return SimpleNamespace(**runpy.run_path(str(local)))


def verify(pk, msg, slot, sig):
    check(isinstance(sig, bytes), "reference signing failed")
    check(REF.shrincs_verify(msg, sig, CTX, pk), "verification failed")
    check((sig[0] == REF.FXMSS_HEIGHT) == (slot is None), "wrong signing path")
    if slot is None:
        return None
    # Compare the position actually encoded in the signature, not just the counter.
    width = (min(REF.FXMSS_HEIGHT - sig[0], REF.FXMSS_INDEX_BITS) + 7) // 8
    return (int.from_bytes(sig[17:17 + width], "big"), sig[0])


def request(signer, msg, trace, *, deny_commit=False):
    def observe(phase, slot):
        if phase == "enter" and not signer.recovered:
            # Independent connection after commit, before invoking the primitives.
            expected = None if slot is None or slot + 1 == signer.capacity else slot + 1
            check(signer.read_next() == expected, "reservation not visible at entry")
        trace(phase, slot)

    def compute(message, sk, slot):
        return REF.shrincs_sign(message, CTX, sk, slot, None)

    return signer.sign(msg, compute, observe, deny_commit=deny_commit)


def init_clients(barrier, reference_path):
    global BARRIER, REF
    if reference_path is not None:
        REF = load_reference(reference_path)
    BARRIER = barrier


def client(signer, client_id, rounds):
    records = []
    for r in range(rounds):
        msg = f"client-{client_id}-round-{r}".encode()
        marks = {}

        def trace(phase, _slot):
            marks[phase] = monotonic_ns()

        BARRIER.wait(timeout=90)
        slot, sig, waited = request(signer, msg, trace)
        position = verify(signer.pk, msg, slot, sig)
        check(position == REF.shrincs_sf_leaf_select(signer.sk[64:66], slot),
              "encoded position differs from reservation")
        records.append((slot, position, marks["enter"], marks["computed"], waited))
    return records


def synchronized_requests(signer, kind, workers, rounds):
    cls = ThreadPoolExecutor if kind == "threads" else ProcessPoolExecutor
    kwargs = {} if kind == "threads" else {"mp_context": MP}
    initargs = (MP.Barrier(workers), REF_PATH if kwargs else None)
    with cls(workers, initializer=init_clients, initargs=initargs, **kwargs) as executor:
        tasks = [executor.submit(client, signer, i, rounds) for i in range(workers)]
        rows = [row for task in tasks for row in task.result(timeout=120)]
    rows.sort(key=lambda row: row[2])
    slots, positions, starts, ends, waited = zip(*rows)
    overlaps = sum(a > b for a, b in zip(ends, starts[1:]))
    check(overlaps == 0, "overlapping signing intervals")
    return slots, positions, overlaps, any(waited)


def final_position(root):
    signer, _ = Fixture.fresh(REF, root, REF.FXMSS_SHAPE_BALANCED, 1)
    slot, sig, _ = request(signer, b"first", lambda *args: None)
    verify(signer.pk, b"first", slot, sig)
    check(slot == 0 and signer.read_next() == 1, "expected one remaining position")
    slots, positions, overlaps, _ = synchronized_requests(signer, "processes", 2, 1)
    check(slots == (1, None), "expected one final position and one fallback")
    check(positions[0] is not None and positions[1] is None, "wrong signature types")
    check(signer.read_next() is None, "lost exhaustion marker")
    return dict(request_slots=slots, overlaps=overlaps, verified=len(slots), exhausted=True)


def contention(root, kind, shape, depth):
    signer, _ = Fixture.fresh(REF, root, shape, depth)
    check(signer.capacity == WORKERS * ROUNDS, "incorrect test capacity")
    slots, positions, overlaps, contended = synchronized_requests(signer, kind, WORKERS, ROUNDS)
    check(contended, "no lock contention observed")
    check(list(slots) == list(range(signer.capacity)), "unexpected counter sequence")
    check(len(set(positions)) == len(slots), "repeated position")
    check(signer.read_next() is None, "exhaustion was not persisted")
    return dict(clients=kind, workers=WORKERS, rounds=ROUNDS, depth=depth,
                tree="BXMSS" if shape == REF.FXMSS_SHAPE_BALANCED else "UXMSS",
                verified=len(slots), distinct_positions=len(set(positions)),
                overlaps=overlaps, contention_observed=contended, exhausted=True)


def child(pipe, signer, msg, halt_at, backup, reference_path):
    global REF
    REF = load_reference(reference_path)
    if backup is not None:
        # The recovering process receives the directory and a static backup only.
        signer = Fixture.recover(REF, signer, backup)
    with pipe:
        def trace(phase, slot):
            pipe.send((phase, slot, None))
            if phase == halt_at:
                signal.pause()
            if phase == "enter" and halt_at == "inside_sign":
                # Suspend on entry to FXMSS while shrincs_sign is on the stack.
                # Observe the call event only. Never read the frame's arguments.
                def on_call(frame, event, _arg):
                    if event == "call" and frame.f_code is REF.fxmss_sign.__code__:
                        pipe.send(("inside_sign", slot, None))
                        signal.pause()

                sys.setprofile(on_call)

        slot, sig, _ = request(signer, msg, trace)
        pipe.send(("returned", slot, sig))
        if halt_at == "returned":
            signal.pause()


def once(signer, msg, halt_at=None, backup=None):
    # The parent receives the exact checkpoint before sending SIGKILL. No sleeps.
    reader, writer = MP.Pipe(duplex=False)
    proc = MP.Process(target=child, args=(writer, signer, msg, halt_at, backup, REF_PATH))
    proc.start()
    writer.close()
    events = []
    try:
        with reader:
            while True:
                check(reader.poll(120), "child failed to reach checkpoint")
                phase, slot, sig = reader.recv()
                events.append(phase)
                if phase == halt_at:
                    proc.kill()
                    break
                if phase == "returned":
                    break
        proc.join(30)
        check(proc.exitcode == (-signal.SIGKILL if halt_at else 0), "wrong worker exit")
        return events, slot, sig
    finally:
        if proc.is_alive():
            proc.kill()
            proc.join()
        proc.close()


def crash_matrix(root):
    signer, _ = Fixture.fresh(REF, root, REF.FXMSS_SHAPE_UNBALANCED, 9)
    # Stage, interrupted slot, expected next slot on disk, expected after retry.
    cases = [("staged", 0, 0, 1), ("committed", 1, 2, 3),
             ("inside_sign", 3, 4, 5), ("computed", 5, 6, 7),
             ("returned", 7, 8, 9), ("committed", 9, None, None)]
    sequence = ["staged", "committed", "enter", "computed", "returned"]
    report, entered = [], []
    for phase, current, expected, after in cases:
        msg = f"restart-{current}".encode()
        check(signer.read_next() == current, "bad starting state")
        events, interrupted, sig = once(signer, msg, phase)
        expected_trace = (sequence[:3] + ["inside_sign"] if phase == "inside_sign"
                          else sequence[:sequence.index(phase) + 1])
        check(events == expected_trace, "wrong checkpoint order")
        check(interrupted == current, "unexpected interrupted slot")
        if "enter" in events:
            entered.append(interrupted)
        if phase == "returned":
            verify(signer.pk, msg, interrupted, sig)
        else:
            check(sig is None, "premature result delivery")
        observed = signer.read_next()
        check(observed == expected, "wrong persisted state after process death")
        # A different worker retries the identical request using the same store.
        retry_events, slot, retry_sig = once(signer, msg)
        check(slot == expected, "retry used an unexpected slot")
        check(retry_events == (sequence if slot is not None else sequence[2:]),
              "wrong retry event order")
        verify(signer.pk, msg, slot, retry_sig)
        if slot is not None:
            entered.append(slot)
        check(signer.read_next() == after, "wrong state after retry")
        report.append(dict(killed_at=phase, interrupted_slot=current, after_kill=observed,
                           retry_slot=slot, after_retry=signer.read_next(),
                           delivered_before_kill=sig is not None, retry_verified=True))
    check(entered == [0, 2, 3, 4, 5, 6, 7, 8], "wrong stateful entry history")
    return dict(cases=report, stateful_entries=entered, signals=len(report))


def backup_recovery(root):
    signer, backup = Fixture.fresh(REF, root, REF.FXMSS_SHAPE_UNBALANCED, 3)
    original_pk = signer.pk
    check(len(backup) == 50, "static backup length")
    for n in range(2):
        msg = f"before-recovery-{n}".encode()
        slot, sig, _ = request(signer, msg, lambda *args: None)
        check(slot == n, "unexpected pre-recovery position")
        verify(original_pk, msg, slot, sig)
    check(signer.read_next() == 2, "fixture must still have unused positions")
    recovered = []
    for database_present in (True, False):
        if not database_present:
            signer.db.unlink()  # Only this disposable fixture's database.
        msg = f"after-recovery-{database_present}".encode()
        events, slot, sig = once(root, msg, backup=backup)
        check(events == ["enter", "computed", "returned"] and slot is None,
              "static restore attempted stateful signing")
        verify(original_pk, msg, slot, sig)
        check(len(sig) == REF.SHRINCS_SL_SIGNATURE_SIZE, "unexpected fallback size")
        if database_present:
            check(signer.read_next() == 2, "recovery changed the live counter")
        else:
            check(not signer.db.exists(), "recovery re-created state")
        recovered.append(dict(previous_store_present=database_present, slot=slot,
                              verified_under_original_key=True, bytes=len(sig)))
    return dict(stateful_before_backup_restore=2, restores=recovered)


def storage_errors(root):
    signer, _ = Fixture.fresh(REF, root, REF.FXMSS_SHAPE_BALANCED, 2)
    outcomes = []

    def must_abort(name, exception, *, deny_commit=False):
        events = []
        try:
            request(signer, name.encode(), lambda phase, _: events.append(phase),
                    deny_commit=deny_commit)
        except exception:
            check(events == (["staged"] if deny_commit else []), "unexpected progress")
            outcomes.append(dict(case=name, events=events, outcome="aborted"))
        else:
            raise AssertionError("signing did not abort")

    must_abort("commit_denied", sqlite3.DatabaseError, deny_commit=True)
    check(signer.read_next() == 0, "denied transaction was not rolled back")
    slot, sig, _ = request(signer, b"retry", lambda *args: None)
    check(slot == 0 and signer.read_next() == 1, "incorrect retry after denied commit")
    verify(signer.pk, b"retry", slot, sig)
    with closing(signer._open()) as db:
        db.execute("UPDATE state SET pk=?", (bytes(len(signer.pk)),))
    must_abort("wrong_key", StateError)
    signer.db.unlink()
    must_abort("missing_store", sqlite3.OperationalError)
    check(not signer.db.exists(), "missing state was silently reinitialized")
    return dict(cases=outcomes, verified_after_denied_commit=1)


def main():
    global MP, REF_PATH, REF
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, help="use a local pinned shrincs.py")
    parser.add_argument("--output", type=Path, help="write JSON after all checks pass")
    args = parser.parse_args()
    check(platform.system() == "Linux", "Linux flock semantics required")
    check(__debug__, "run without -O so reference assertions are active")
    MP = mp.get_context("spawn")
    with tempfile.TemporaryDirectory(prefix="shrincs-fixtures-") as work:
        root = Path(work).resolve()
        REF_PATH = prepare_reference(args.reference, root)
        REF = load_reference(REF_PATH)
        runs = []
        for shape, depth in ((REF.FXMSS_SHAPE_BALANCED, 5),
                             (REF.FXMSS_SHAPE_UNBALANCED, 31)):
            for kind in ("threads", "processes"):
                runs.append(contention(root / f"{shape}-{kind}", kind, shape, depth))
        report = dict(reference_revision=PIN, reference_sha256=DIGEST,
                      environment=dict(python=platform.python_version(),
                                       sqlite=sqlite3.sqlite_version, os=platform.system(),
                                       process_start_method=MP.get_start_method()),
                      concurrency=runs, final_position=final_position(root / "final"),
                      crashes=crash_matrix(root / "crash"),
                      backup=backup_recovery(root / "recover"),
                      storage=storage_errors(root / "errors"))
    here = Path(__file__).parent
    report["test_sha256"] = {f: hashlib.sha256((here / f).read_bytes()).hexdigest()
                             for f in ("run.py", "signer_fixture.py")}
    data = json.dumps(report, sort_keys=True, indent=2) + "\n"
    if args.output:
        args.output.write_text(data, encoding="utf-8")
    print(data, end="")


if __name__ == "__main__":
    main()
