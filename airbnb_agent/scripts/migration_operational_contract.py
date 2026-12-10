"""Policy for a future operational adapter. No live transport or service commands."""

from contextlib import contextmanager
from dataclasses import dataclass
import json
from pathlib import PurePosixPath
import re
from types import MappingProxyType

from code_only_release import SHA, git, resolve_tag
from code_only_transaction import ReleaseError, digest, json_bytes


REQUIRED_WRITERS = frozenset({"web", "scheduled_payments", "manual_and_external"})


@dataclass(frozen=True)
class OperationalManifest:
    base: str
    target: str
    fallback: str
    previous_migration: str
    forward_migration: str
    writers: dict
    rollback_scopes: frozenset
    checksum: str
    tags: tuple[str, str, str]

    @classmethod
    def load(cls, root, approval_commit, path):
        filename = PurePosixPath(path)
        if (not re.fullmatch(SHA, approval_commit) or filename.parent != PurePosixPath("docs/releases")
                or filename.suffix != ".json" or str(filename) != path):
            raise ReleaseError("an exact reviewed release-manifest commit and path are required")
        raw = git(root, "show", f"{approval_commit}:{path}")
        manifest = cls.parse(raw)
        for sha, tag in zip((manifest.base, manifest.target, manifest.fallback), manifest.tags, strict=True):
            if resolve_tag(root, tag) != sha:
                raise ReleaseError("release tag does not match the approved application identity")
        return manifest

    @classmethod
    def parse(cls, raw):
        try:
            def unique(entries):
                result = dict(entries)
                if len(entries) != len(result):
                    raise ValueError("duplicate manifest key")
                return result

            value = json.loads(raw, object_pairs_hook=unique)
            keys = {"mode", "base", "target", "fallback", "migration", "writers", "rollback_scopes", "tags"}
            if set(value) != keys or value["mode"] != "migration-capable":
                raise ValueError("unexpected manifest shape or mode")
            commits = [value[name] for name in ("base", "target", "fallback")]
            if len(set(commits)) != 3 or not all(re.fullmatch(SHA, sha) for sha in commits):
                raise ValueError("exact distinct application identities are required")
            tags = value["tags"]
            if (set(tags) != {"base", "target", "fallback"} or len(set(tags.values())) != 3
                    or not all(isinstance(tag, str) and tag for tag in tags.values())):
                raise ValueError("distinct release tags are required")
            app, previous, forward = value["migration"]
            if app != "bookings" or not all(re.fullmatch(r"[0-9]{4}_[a-z0-9_]+", key) for key in (previous, forward)):
                raise ValueError("unsupported migration")
            if int(forward[:4]) != int(previous[:4]) + 1:
                raise ValueError("only one forward migration may be approved")
            writers = value["writers"]
            if (not REQUIRED_WRITERS <= set(writers)
                    or not all(isinstance(x, str) and x.strip() for x in writers.values())
                    or len(set(writers.values())) != len(writers)):
                raise ValueError("writer inventory is incomplete or ambiguous")
            scopes = value["rollback_scopes"]
            if type(scopes) is not list or not all(re.fullmatch(r"[a-z][a-z0-9_.]+", x) for x in scopes):
                raise ValueError("rollback scopes must be explicit stable identifiers")
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            raise ReleaseError("invalid operational release manifest") from error
        return cls(*commits, previous, forward, MappingProxyType(writers), frozenset(scopes),
                   digest(json_bytes(value)), tuple(tags[side] for side in ("base", "target", "fallback")))

    def recovery_side(self, schema, failure_scope):
        if schema == self.previous_migration[:4]:
            return "base"
        if schema == self.forward_migration[:4] and failure_scope in self.rollback_scopes:
            return "fallback"
        raise ReleaseError("no approved compatible recovery for this failure; retain schema and fix forward")


@dataclass(frozen=True)
class WriterObservation:
    writer: str
    state: str
    fenced: bool


class OperationalAdapter:
    """Guard an injected runtime adapter; no concrete live writer controller."""

    def __init__(self, manifest, runtime, writer_adapter, *, failure_scope=None):
        self.manifest = manifest
        self.manifest_sha256 = manifest.checksum
        self.runtime = runtime
        self.writer_adapter = writer_adapter
        self.failure_scope = failure_scope
        self.lease = None

    def __getattr__(self, name):
        return getattr(self.runtime, name)

    def check_writers(self):
        if self.lease is None:
            raise ReleaseError("a retained writer fence is required")
        expected = set(self.manifest.writers.values())
        observations = list(self.writer_adapter.observe(self.lease))
        names = [item.writer for item in observations]
        if (set(names) != expected or len(names) != len(expected)
                or any(item.state != "drained" or item.fenced is not True
                       for item in observations)):
            raise ReleaseError("writer inventory or retained admission fence is not verified")

    def proof(self):
        if self.lease is None:
            raise ReleaseError("a retained writer fence is required")
        return str(self.lease)

    @contextmanager
    def quiesced(self):
        # The adapter must keep admission closed even if this worker exits.
        lease = self.writer_adapter.acquire_fence(self.manifest.checksum, self.manifest.writers)
        if not lease:
            raise ReleaseError("writer adapter cannot establish a retained fence")
        with self.runtime.quiesced():
            self.lease = lease
            try:
                self.check_writers()
                yield
            finally:
                self.lease = None

    def schema(self, database_id):
        self.check_writers()
        return self.runtime.schema(database_id)

    def migrate(self, database_id):
        self.check_writers()
        self.runtime.migrate(database_id)

    def activate(self, side):
        self.check_writers()
        self.runtime.activate(side)

    def finish(self, side, database_id):
        self.check_writers()
        # Marking verified does not reopen admission. The same lease must stay
        # observable and accept repeated evidence after an interruption.
        self.writer_adapter.mark_verified(self.lease, side, database_id)

    def recovery_side(self, schema, *, operator_requested=False):
        return self.manifest.recovery_side(schema, self.failure_scope if operator_requested else None)
