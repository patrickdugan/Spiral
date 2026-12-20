"""Single-host test fixture. SQLite models commits, not rollback-resistant storage.

Only use fresh, disposable keys. Never connect this fixture to a wallet.
"""
from contextlib import closing, contextmanager
from dataclasses import dataclass
import fcntl
import os
from pathlib import Path
import secrets
import sqlite3


class StateError(Exception):
    """The fixture cannot authorize a stateful operation."""


@contextmanager
def serialize(home):
    # Open independently on every request, including requests in the same process.
    fd = os.open(home, os.O_DIRECTORY | os.O_RDONLY)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            waited = False
        except BlockingIOError:
            fcntl.flock(fd, fcntl.LOCK_EX)
            waited = True
        yield waited
    finally:
        os.close(fd)


def reject_commit(action, op, _arg, _db, _trigger):
    if action == sqlite3.SQLITE_TRANSACTION and op == "COMMIT":
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


@dataclass(frozen=True, repr=False)
class Fixture:
    home: Path
    sk: bytes
    pk: bytes
    capacity: int
    recovered: bool

    @property
    def db(self):
        return self.home / "state.sqlite"

    @classmethod
    def fresh(cls, ref, home, shape, depth):
        # Provision only a newly sampled test key in a new, private directory.
        home.mkdir(mode=0o700)
        seed = secrets.token_bytes(48)
        descriptor = bytes((shape, depth))
        sk, pk = ref.shrincs_keygen(seed, descriptor)
        size = (1 << depth) if shape == ref.FXMSS_SHAPE_BALANCED else depth + 1
        obj = cls(home, sk, pk, size, False)
        with closing(sqlite3.connect(obj.db, isolation_level=None)) as db:
            db.execute("PRAGMA journal_mode=DELETE")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("CREATE TABLE state (pk BLOB PRIMARY KEY, capacity INTEGER,"
                       " next_slot INTEGER CHECK(next_slot >= 0 AND next_slot < capacity))")
            db.execute("INSERT INTO state VALUES (?, ?, 0)", (pk, size))
        # A static backup conveys no permission to use a stateful position.
        return obj, seed + descriptor

    @classmethod
    def recover(cls, ref, home, backup):
        if len(backup) != 50:
            raise StateError("expected a test seed and tree descriptor")
        sk, pk = ref.shrincs_keygen(backup[:48], backup[48:])
        return cls(home, sk, pk, 0, True)

    def _open(self):
        # Never let a missing database turn into a newly provisioned signer.
        return sqlite3.connect(self.db.as_uri() + "?mode=rw", uri=True, isolation_level=None)

    def _read(self, db):
        records = db.execute("SELECT pk, capacity, next_slot FROM state").fetchall()
        if len(records) != 1 or records[0][:2] != (self.pk, self.capacity):
            raise StateError("state does not belong to this fixture")
        slot = records[0][2]  # SQL NULL is the persistent exhaustion marker.
        if slot is not None and (type(slot) is not int or not 0 <= slot < self.capacity):
            raise StateError("invalid next position")
        return slot

    def read_next(self):
        with closing(self._open()) as db:
            return self._read(db)

    def _reserve(self, observe, deny_commit):
        with closing(self._open()) as db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            slot = self._read(db)
            if slot is None:
                db.rollback()
                return None
            successor = slot + 1 if slot + 1 < self.capacity else None
            db.execute("UPDATE state SET next_slot=? WHERE pk=?", (successor, self.pk))
            observe("staged", slot)
            if deny_commit:
                db.set_authorizer(reject_commit)
            db.commit()
            observe("committed", slot)
            return slot

    def sign(self, message, compute, observe, *, deny_commit=False):
        # Hold the same lock across reservation AND the entire reference call.
        with serialize(self.home) as waited:
            slot = None if self.recovered else self._reserve(observe, deny_commit)
            observe("enter", slot)
            signature = compute(message, self.sk, slot)
            observe("computed", slot)
            return slot, signature, waited
