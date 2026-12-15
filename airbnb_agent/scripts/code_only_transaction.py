"""Apply a reviewed code-only release without writing application data."""

import base64
from contextlib import nullcontext
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile

FRONTEND_PROFILE = "logout-ef124fa"
FRONTEND_BASE = "d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942"
FRONTEND_REVIEWED = "ef124fabcfcd295da544b68eefe52ef06926d68b"
FRONTEND_SOURCE = "frontend/src/ui/pages/PublicSitePage.tsx"
FRONTEND_ASSET = "frontend/modern-dashboard/assets/app.js"
FRONTEND_JS = "bookings/static/" + FRONTEND_ASSET
FRONTEND_DIGESTS = {
    "base": "f533d740d1e8f998ab4db151179d9410922ba542cdf601d65a6bf1f668a7484b",
    "target": "0de8ff65ee5ac75828fbfa9a9fd9d5fbd2115baf37ef63f89f124a64a8287fca",
}
CSS_PROFILE = "booking-css-5f858fd"
CSS_BASE = "1e8cfadb1fd614d58d9de9c211ba25b788962d79"
CSS_REVIEWED = "5f858fd40e6ad176574f69e7097d427302067b50"
CSS_SOURCE = "frontend/src/styles.css"
CSS_ASSET = "frontend/modern-dashboard/assets/app.css"
FRONTEND_CSS = "bookings/static/" + CSS_ASSET
CSS_DIGESTS = {
    "base": "6c58a36266ddb59df632cd2f45daeb460b0c39bd10410d597044dd90e53322b3",
    "target": "4d21a32b4de125a82c501bce3d06d5dc8ea03805cea029a308f209435023e2ae",
}
LOGIN_CSS_PROFILE = "login-css-723a6b1"
LOGIN_CSS_BASE = "442c19fbe63a154e794ebf99807ef29a380a284e"
LOGIN_CSS_REVIEWED = "723a6b1653b979c76678acb1552ea21280ada8b8"
LOGIN_CSS_DIGESTS = {
    "base": "4d21a32b4de125a82c501bce3d06d5dc8ea03805cea029a308f209435023e2ae",
    "target": "8d026f88a4ac9ee6ca65d6a200ae3c7be56d17eb426e5f5a19a5a44fea70c9d8",
}
CSS_IMAGE = "frontend/modern-dashboard/stays/stay-6br.jpg"
CSS_IMAGE_COLLECTED = CSS_IMAGE.removesuffix(".jpg") + ".581af208b2c5.jpg"
CSS_IMAGE_FACT = ["45080d16269ecf3ef4168ef28cf5572437128879dc8c3fa1879476bd50bb09fe", 0o644]

# Each CSS profile pins both application identities and uses the same static dependencies.
CSS_PROFILES = {
    CSS_PROFILE: (CSS_BASE, CSS_REVIEWED, CSS_SOURCE, FRONTEND_CSS, CSS_DIGESTS),
    LOGIN_CSS_PROFILE: (LOGIN_CSS_BASE, LOGIN_CSS_REVIEWED, CSS_SOURCE, FRONTEND_CSS, LOGIN_CSS_DIGESTS),
}
FRONTEND_PROFILES = {
    FRONTEND_PROFILE: (FRONTEND_BASE, FRONTEND_REVIEWED, FRONTEND_SOURCE, FRONTEND_JS, FRONTEND_DIGESTS),
    **CSS_PROFILES,
}

# Template profiles use source replacement, not static-bundle handling.
LOGIN_PROFILE = "login-feedback-a72237e"
LOGIN_BASE = "cadfb8daf2911e5791312dabb53e5cc27a0a94c7"
LOGIN_REVIEWED = "a72237eb45ef6147204e76344b10c9276e7050f7"
LOGIN_TEMPLATE = "bookings/templates/registration/login.html"
LOGIN_TEST = "bookings/test_signin_contracts.py"
LOGIN_FACTS = {
    "base": {
        LOGIN_TEMPLATE: ["7daa639ce7334fac2f44b27610583a894d2f1a83aa8785d06732680696b7f42a", 0o644],
        LOGIN_TEST: ["839e7f005b12dba479b99ac2d362303603a4837a55ff491d6d08ebe392984c2c", 0o644],
    },
    "target": {
        LOGIN_TEMPLATE: ["eed0d70deb3846ebe73d5c01f5568c840d52bee5a95845f956c4ee2952926810", 0o644],
        LOGIN_TEST: ["de524a7ce0a862224d005645e1fd96987b8a399ef95eb27559438c43fa24400e", 0o644],
    },
}
RECOVERY_PROFILE = "login-recovery-df5fb66"
RECOVERY_BASE = "8ed0bd55919fcc8f7e1f3a217a3885f3daf692d9"
RECOVERY_REVIEWED = "df5fb661782c7b7b2fbe61b470eccdc72dde4901"
RECOVERY_FACTS = {
    "base": LOGIN_FACTS["target"],
    "target": {
        LOGIN_TEMPLATE: ["c5c34c1a0dcef368101237aad94c04267400512751f90cc69b05fb3f326519d0", 0o644],
        LOGIN_TEST: ["321a28d9462954439fe0f04b384ed206cedde5a94f9d8e9d5c9bfb40788859bf", 0o644],
    },
}
LOGIN_PROFILES = {
    LOGIN_PROFILE: (LOGIN_BASE, LOGIN_REVIEWED, LOGIN_FACTS, CSS_DIGESTS["target"]),
    RECOVERY_PROFILE: (RECOVERY_BASE, RECOVERY_REVIEWED, RECOVERY_FACTS, LOGIN_CSS_DIGESTS["target"]),
}

# Each reviewed app pair pins the complete archived sources and their modes.
AGENT_GUIDANCE_PROFILE = "agent-guidance-e84663c"
AGENT_GUIDANCE_BASE_TAG = "release/2026.12.12-2"
AGENT_GUIDANCE_BASE = "4438f31ad361ef70b193bbb2ced890687f4ffba8"
AGENT_GUIDANCE_REVIEWED = "e84663cd057e38e6cfe0cbb9831913ea13e58cac"
AGENT_GUIDANCE_PATHS = frozenset({"bookings/services.py", "bookings/tests.py"})
AGENT_GUIDANCE_SNAPSHOTS = {
    "base": "a9d9c7f3da90d555be20fd69052a35052d58a8b755b5304fd4f7b54589894b60",
    "target": "75c76832188ff3282af23304a3c9e3171130261bfd47feaaa1b888a993a7834c",
}
AGENT_PROMPT_PROFILE = "agent-prompt-3853304"
AGENT_PROMPT_BASE_TAG = "release/2026.12.12-3"
AGENT_PROMPT_BASE = "cb1b89edb48a25a9213c45cd818cd1e5ad619a4d"
AGENT_PROMPT_REVIEWED = "38533041309454dc71e744d3682032f4727e8140"
AGENT_PROMPT_SNAPSHOTS = {
    "base": AGENT_GUIDANCE_SNAPSHOTS["target"],
    "target": "13cd8aba1b29a0edaa1fc6d85c627517dedbbea1909adb2cce62f231eb1449ec",
}
AGENT_GUIDANCE_PROFILES = {
    AGENT_GUIDANCE_PROFILE: (
        AGENT_GUIDANCE_BASE, AGENT_GUIDANCE_REVIEWED, AGENT_GUIDANCE_BASE_TAG, AGENT_GUIDANCE_SNAPSHOTS,
    ),
    AGENT_PROMPT_PROFILE: (
        AGENT_PROMPT_BASE, AGENT_PROMPT_REVIEWED, AGENT_PROMPT_BASE_TAG, AGENT_PROMPT_SNAPSHOTS,
    ),
}
AGENT_GUIDANCE_REVIEWED_COMMITS = frozenset(spec[1] for spec in AGENT_GUIDANCE_PROFILES.values())
RATINGS_PROFILE = "guest-ratings-860585d"
RATINGS_REVIEWED = "860585d5b3adcc5281f309d4fe42d6b0082a6f8b"
RATINGS_RESTORATION_PROFILE = "guest-ratings-d851cfb"
RATINGS_RESTORATION_REVIEWED = "d851cfb308b2ddcd492fcdd74147c21e11276236"
RATINGS_ROTATION_TEST = "frontend/tests/public-guest-ratings-rotation.test.cjs"
RATINGS_RUNTIME_PATHS = frozenset({"bookings/views.py", "bookings/tests.py", FRONTEND_JS, FRONTEND_CSS})
RATINGS_AUTHORING_PATHS = frozenset({
    FRONTEND_SOURCE, CSS_SOURCE, "frontend/src/domain/models.ts", "frontend/src/infrastructure/PublicSiteRepository.ts",
})
RATINGS_INPUTS = frozenset({
    *("airbnb_agent/" + name for name in RATINGS_RUNTIME_PATHS), *RATINGS_AUTHORING_PATHS,
})
RATINGS_SNAPSHOTS = {
    "base": AGENT_PROMPT_SNAPSHOTS["base"],
    "target": "26b07c97eab93e3305f7f07d2fb870f921f3ab915739ab597aa144262094cc0b",
}
RATINGS_PROFILES = {
    RATINGS_PROFILE: (RATINGS_REVIEWED, RATINGS_SNAPSHOTS, RATINGS_AUTHORING_PATHS),
    RATINGS_RESTORATION_PROFILE: (
        RATINGS_RESTORATION_REVIEWED,
        {"base": RATINGS_SNAPSHOTS["base"],
         "target": "b2f78d9638565658c1e199460f756303223dc3601943f82e6c796fafccc609c0"},
        RATINGS_AUTHORING_PATHS | {RATINGS_ROTATION_TEST},
    ),
}
RATINGS_REVIEWED_COMMITS = frozenset(spec[0] for spec in RATINGS_PROFILES.values())
MODE_PRESERVING_PROFILES = frozenset({RECOVERY_PROFILE, *AGENT_GUIDANCE_PROFILES, *RATINGS_PROFILES})


def ratings_inputs(profile):
    return frozenset("airbnb_agent/" + path for path in RATINGS_RUNTIME_PATHS) | RATINGS_PROFILES[profile][2]


class ReleaseError(RuntimeError):
    pass


class FenceLost(ReleaseError):
    """The retained exclusion proof failed; do not write or auto-restore."""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(data):
    return base64.b64encode(data).decode("ascii")


def decoded(data):
    return base64.b64decode(data, validate=True)


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def file_state(path, *, owner=None):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ReleaseError(f"not an independent regular file: {path.name}")
    if owner is not None and info.st_uid != owner:
        raise ReleaseError(f"unexpected release file owner: {path.name}")
    return [digest(path.read_bytes()), stat.S_IMODE(info.st_mode)]


def sync_dir(directory):
    fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def replace(path, content, mode, *, scratch=None):
    fd, name = tempfile.mkstemp(prefix=".pending-", dir=scratch or path.parent)
    pending = Path(name)
    try:
        with os.fdopen(fd, "wb") as output:
            os.fchmod(output.fileno(), mode)
            output.write(content)
            output.flush()
            # Avoid accepting a timestamp-based .pyc for a same-size replacement.
            if path.suffix == ".py" and path.exists():
                before = path.stat().st_mtime_ns
                after = os.fstat(output.fileno()).st_mtime_ns
                if before // 10**9 == after // 10**9:
                    os.utime(output.fileno(), ns=(after, after + 10**9))
            os.fsync(output.fileno())
        pending.replace(path)
        sync_dir(path.parent)
        if scratch is not None and scratch != path.parent:
            sync_dir(scratch)
    finally:
        pending.unlink(missing_ok=True)


def remove(path):
    path.unlink()
    sync_dir(path.parent)


def safe_path(app, name):
    rel = PurePosixPath(name)
    if rel.is_absolute() or ".." in rel.parts or str(rel) != name or name == ".":
        raise ReleaseError("invalid release path")
    current = app
    for part in rel.parts[:-1]:
        current /= part
        if current.is_symlink() or not current.is_dir():
            raise ReleaseError(f"symlink or missing release directory: {name}")
    return current / rel.name


def changeable(name):
    return bool(re.fullmatch(r"bookings/[a-z][a-z0-9_]*\.py", name)) and name not in {
        "bookings/apps.py", "bookings/admin.py", "bookings/urls.py", "bookings/middleware.py",
        "bookings/signals.py", "bookings/social_auth.py", "bookings/adapters.py",
    }


def validate_login_profile(plan):
    base, reviewed, facts, css = LOGIN_PROFILES[plan["profile"]]
    if ((plan["base_sha"], plan["reviewed_sha"]) != (base, reviewed)
            or set(plan["delta"]) != set(facts["base"])
            or any(plan[side].get(name) != fact for side, snapshot in facts.items()
                   for name, fact in snapshot.items())
            or any(plan[side].get(FRONTEND_JS) != [FRONTEND_DIGESTS["target"], 0o644]
                   or plan[side].get(FRONTEND_CSS) != [css, 0o644]
                   for side in facts)):
        raise ReleaseError("login release requires the exact reviewed template, contract test and rollback")


def validate_agent_guidance_profile(plan):
    spec = AGENT_GUIDANCE_PROFILES.get(plan.get("profile"))
    if (spec is None
            or (plan["base_sha"], plan.get("reviewed_sha"), plan["base_tag"]) != spec[:3]
            or set(plan["delta"]) != AGENT_GUIDANCE_PATHS
            or any(digest(json_bytes(plan[side])) != expected
                   for side, expected in spec[3].items())):
        raise ReleaseError("agent guidance release requires the exact reviewed Python files and rollback")


def validate_ratings_profile(plan):
    spec = RATINGS_PROFILES.get(plan.get("profile"))
    if (spec is None or (plan["base_sha"], plan.get("reviewed_sha"), plan["base_tag"])
            != (AGENT_PROMPT_BASE, spec[0], AGENT_PROMPT_BASE_TAG)
            or set(plan["delta"]) != RATINGS_RUNTIME_PATHS
            or any(digest(json_bytes(plan[side])) != expected for side, expected in spec[1].items())):
        raise ReleaseError("guest ratings release requires its exact reviewed source, paired bundles and rollback")


class Transaction:
    IDENTITY = ".mladis-release-identity.json"

    def __init__(self, app, plan, adapter):
        self.app = Path(app)
        if not self.app.is_absolute() or self.app.resolve(strict=True) != self.app or self.app.name != "airbnb_agent":
            raise ReleaseError("runtime path must be the canonical nonsymlink app directory")
        self.plan = plan
        self.adapter = adapter
        self.fence = None
        self.state = self.app / ".mladis-code-only"
        self.identity = self.app / self.IDENTITY
        self.journal = self.state / "pending.json"
        self.plan_sha = digest(json_bytes(plan))
        if not plan["delta"] or not plan["base"] or set(plan["delta"]) - set(plan["target"]):
            raise ReleaseError("invalid release delta")
        profile = plan.get("profile")
        self.frontend = profile in FRONTEND_PROFILES or profile in RATINGS_PROFILES
        if profile in RATINGS_PROFILES or plan.get("reviewed_sha") in RATINGS_REVIEWED_COMMITS:
            validate_ratings_profile(plan)
        elif profile in AGENT_GUIDANCE_PROFILES or plan.get("reviewed_sha") in AGENT_GUIDANCE_REVIEWED_COMMITS:
            validate_agent_guidance_profile(plan)
        elif self.frontend:
            base, reviewed, _, bundle, digests = FRONTEND_PROFILES[profile]
            if ((plan["base_sha"], plan["reviewed_sha"]) != (base, reviewed)
                    or set(plan["delta"]) != {bundle}
                    or any(plan[side].get(bundle) != [sha, 0o644] for side, sha in digests.items())
                    or (profile in CSS_PROFILES and any(
                        plan[side].get(FRONTEND_JS) != [FRONTEND_DIGESTS["target"], 0o644]
                        or plan[side].get("bookings/static/" + CSS_IMAGE) != CSS_IMAGE_FACT
                        for side in digests))):
                raise ReleaseError("frontend release requires the exact reviewed bundle and rollback")
        elif profile in LOGIN_PROFILES:
            validate_login_profile(plan)
        elif profile is not None or any(not changeable(name) for name in plan["delta"]):
            raise ReleaseError("only reviewed booking Python changes are supported")
        self.preserve_modes = profile in MODE_PRESERVING_PROFILES and getattr(
            adapter, "preserve_recovery_modes", lambda app: False
        )(self.app)
        self.local_modes = None
        changed = {name for name in plan["base"].keys() | plan["target"].keys()
                   if plan["base"].get(name) != plan["target"].get(name)}
        if changed != set(plan["delta"]):
            raise ReleaseError("inconsistent release delta")
        for name, value in plan["delta"].items():
            if name not in plan["target"] or digest(decoded(value[1])) != plan["target"][name][0]:
                raise ReleaseError("invalid target content")
            if (name in plan["base"]) != (value[0] is not None):
                raise ReleaseError("missing rollback content")
            if value[0] is not None and digest(decoded(value[0])) != plan["base"][name][0]:
                raise ReleaseError("invalid rollback content")

    def source_state(self, path):
        return file_state(path, owner=os.getuid() if self.preserve_modes else None)

    def expected_source(self, side, name):
        expected = self.plan[side].get(name)
        if expected is None or self.local_modes is None:
            return expected
        return [expected[0], self.local_modes[name]]

    def allowed_sources(self, side, name, partial):
        if partial and name in self.plan["delta"]:
            return [self.expected_source(s, name) for s in ("base", "target")]
        return [self.expected_source(side, name)]

    def bind_local_modes(self, modes):
        base, target = (self.plan[s] for s in ("base", "target"))
        narrower = {0o644: 0o600, 0o755: 0o700}
        if (not isinstance(modes, dict) or base.keys() != target.keys()
                or modes.keys() != base.keys()
                or any(base[name][1] != target[name][1]
                       or type(mode) is not int
                       or mode not in (base[name][1], narrower.get(base[name][1]))
                       for name, mode in modes.items())):
            raise ReleaseError("invalid local release mode snapshot")
        self.local_modes = modes

    def capture_local_modes(self):
        modes = {}
        for name in self.plan["base"]:
            observed = self.source_state(safe_path(self.app, name))
            if observed is None:
                raise ReleaseError(f"missing local release source: {name}")
            modes[name] = observed[1]
        self.bind_local_modes(modes)

    def mode_record_hash(self, record):
        return digest(json_bytes([self.plan_sha, record["identity"],
                                 record["destination"], record["local_modes"]]))

    def identity_state(self):
        observed = self.source_state(self.identity)
        if self.preserve_modes and observed is not None and observed[1] not in {0o600, 0o644}:
            raise ReleaseError("invalid local release identity mode")
        return observed

    def verify_identity_snapshot(self, identity):
        if identity[0] is None:
            unchanged = self.identity_state() is None
        else:
            unchanged = self.read_identity() == identity
        if not unchanged:
            raise ReleaseError("local release identity changed after capture")

    def verify_recovery_identity_mode(self, observed, content, mode, *, has_snapshot):
        if ((content is None) != (mode is None)
                or (mode is not None and (type(mode) is not int or mode not in {0o600, 0o644}))
                or (observed is None and content is not None)
                or (observed is not None and mode is not None and observed[1] != mode)
                or (has_snapshot and observed is not None and mode is None and observed[1] != 0o600)):
            raise ReleaseError("local release identity mode differs from the journal")

    def verify(self, side, *, partial=False):
        for name in self.plan["base"].keys() | self.plan["target"].keys():
            observed = self.source_state(safe_path(self.app, name))
            allowed = self.allowed_sources(side, name, partial)
            if observed not in allowed:
                raise ReleaseError(f"unexpected source or owner file: {name}")

    def read_identity(self):
        state = self.identity_state()
        if state is None:
            if self.adapter.baseline_identity() != self.plan["base_sha"]:
                raise ReleaseError("no verified starting runtime identity")
            return None, None, "base"
        content = self.identity.read_bytes()
        data = json.loads(content)
        for side in ("base", "target"):
            if (data.get("commit_sha") == self.plan[f"{side}_sha"]
                    and data.get("release") == self.plan[f"{side}_tag"]):
                return encoded(content), state[1], side
        raise ReleaseError("runtime identity does not match either release")

    def set_source(self, side):
        for name, value in sorted(self.plan["delta"].items()):
            path = safe_path(self.app, name)
            target = self.expected_source(side, name)
            observed = self.source_state(path)
            if self.local_modes is not None and observed not in self.allowed_sources(side, name, True):
                raise ReleaseError(f"local release source changed after capture: {name}")
            if observed == target:
                continue
            self.fence_checkpoint()
            if target is None:
                remove(path)
            else:
                replace(path, decoded(value[0 if side == "base" else 1]), target[1], scratch=self.state)
            self.adapter.after_file()
        self.verify(side)

    def restore_identity(self, content, mode):
        self.fence_checkpoint()
        if content is None:
            if self.identity.exists():
                remove(self.identity)
        else:
            replace(self.identity, decoded(content), mode, scratch=self.state)

    def restore(self, record):
        self.fence_checkpoint(record)
        if record["plan_sha256"] != self.plan_sha:
            raise ReleaseError("recovery requires the exact original release plan")
        self.local_modes = None
        has_snapshot = "local_modes" in record or "local_modes_sha256" in record
        if has_snapshot:
            if (not self.preserve_modes or "local_modes" not in record
                    or record.get("local_modes_sha256") != self.mode_record_hash(record)):
                raise ReleaseError("local release mode snapshot does not match this transaction")
            self.bind_local_modes(record["local_modes"])
        content, mode, original = record["identity"]
        current_state = self.identity_state()
        if self.preserve_modes:
            self.verify_recovery_identity_mode(current_state, content, mode, has_snapshot=has_snapshot)
        # A first local forward may be interrupted before writing any identity.
        # The original absence was journaled under lock after baseline verification.
        if current_state is not None or content is not None:
            current, _, side = self.read_identity()
            if current != content and side != record["destination"]:
                raise ReleaseError("identity changed outside the recorded transaction")
        self.verify(original, partial=True)
        self.adapter.verify_checkout(record["checkout"], original, partial=True)
        if self.frontend:
            self.adapter.verify_static(self, record["static"], original, partial=True)
        self.adapter.expect_bundle(self, original)
        self.set_source(original)
        if self.frontend:
            self.adapter.set_static(self, record["static"], original)
        self.adapter.set_checkout(record["checkout"], original, restoring=True)
        self.fence_checkpoint()
        self.adapter.activate()
        self.adapter.health()
        self.fence_checkpoint()
        self.verify(original)
        if self.frontend:
            self.adapter.finish_static(self, original)
            self.adapter.verify_static(self, record["static"], original)
        self.adapter.verify_checkout(record["checkout"], original)
        if self.preserve_modes:
            self.verify_recovery_identity_mode(self.identity_state(), content, mode, has_snapshot=has_snapshot)
        self.restore_identity(content, mode)
        self.fence_checkpoint()
        remove(self.journal)

    def fence_checkpoint(self, record=None):
        if self.fence is not None:
            self.fence.checkpoint(self, record)
        elif getattr(self.adapter, "hold_fence", None):
            raise FenceLost("fenced operation requires the locked transaction entrypoint")

    def collect_pending_files(self):
        # Only this release engine writes these files in its private directory.
        for path in self.state.glob(".pending-*"):
            if file_state(path) is not None:
                self.fence_checkpoint()
                remove(path)

    def run(self, action):
        if action not in {"forward", "rollback", "recover"}:
            raise ReleaseError("unknown code-only action")
        self.state.mkdir(mode=0o700, exist_ok=True)
        stat_result = self.state.lstat()
        if (not stat.S_ISDIR(stat_result.st_mode) or stat_result.st_uid != os.getuid()
                or stat.S_IMODE(stat_result.st_mode) != 0o700):
            raise ReleaseError("release journal directory is not private and owned by this operator")
        sync_dir(self.app)
        fd = os.open(self.state / "lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            lock_stat = os.fstat(fd)
            if not stat.S_ISREG(lock_stat.st_mode) or lock_stat.st_nlink != 1:
                raise ReleaseError("release lock is not an independent file")
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise ReleaseError("another release holds the runtime lock") from error
            hold = getattr(self.adapter, "hold_fence", None)
            with (hold(self, action) if hold else nullcontext()) as fence:
                self.fence = fence
                try:
                    self.run_locked(action)
                finally:
                    self.fence = None
        finally:
            os.close(fd)

    def run_locked(self, action):
        self.fence_checkpoint()
        self.local_modes = None
        pending = self.source_state(self.journal)
        if pending is not None:
            if self.preserve_modes and pending[1] != 0o600:
                raise ReleaseError("local release journal is not private")
            try:
                record = json.loads(self.journal.read_bytes())
            except ValueError:
                if action != "recover":
                    raise ReleaseError("unfinished release; run recover with the exact original plan") from None
                raise
            if self.fence is None and "fence" in record:
                raise ReleaseError("fenced journal requires its original fenced adapter")
            if action != "recover":
                raise ReleaseError("unfinished release; run recover with the exact original plan")
            self.fence_checkpoint(record)
            self.collect_pending_files()
            self.adapter.validate(recovery=True)
            self.restore(record)
            return
        if action == "recover":
            raise ReleaseError("no interrupted release to recover")
        self.collect_pending_files()
        identity = self.read_identity()
        original, destination = ("base", "target") if action == "forward" else ("target", "base")
        if identity[2] != original:
            raise ReleaseError("wrong starting release identity")
        if self.preserve_modes:
            self.capture_local_modes()
        self.verify(original)
        self.adapter.validate(recovery=False)
        checkout = self.adapter.capture_checkout(self.plan, identity)
        if self.frontend:
            static = self.adapter.prepare_static(self, original)
        self.fence_checkpoint()
        self.adapter.preflight(self, destination)
        self.fence_checkpoint()
        backup = self.adapter.verify_backup(self, original)
        self.fence_checkpoint()
        self.adapter.validate(recovery=False)
        self.verify(original)
        self.adapter.verify_checkout(checkout, original)
        if self.read_identity() != identity:
            raise ReleaseError("starting identity changed during preflight")
        record = {"plan_sha256": self.plan_sha, "identity": identity, "destination": destination,
                  "checkout": checkout, "backup": backup}
        if self.local_modes is not None:
            record["local_modes"] = self.local_modes
            record["local_modes_sha256"] = self.mode_record_hash(record)
        if self.frontend:
            self.adapter.verify_static(self, static, original)
            record["static"] = static
        if self.fence is not None:
            self.fence.seal_record(self, record)
        self.fence_checkpoint()
        replace(self.journal, json_bytes(record), 0o600)
        try:
            self.fence_checkpoint(record)
            self.set_source(destination)
            if self.frontend:
                self.adapter.set_static(self, static, destination)
                self.adapter.expect_bundle(self, destination)
            self.adapter.set_checkout(checkout, destination)
            self.fence_checkpoint()
            self.adapter.activate()
            self.adapter.health()
            self.fence_checkpoint()
            self.verify(destination)
            if self.frontend:
                self.adapter.finish_static(self, destination)
                self.adapter.verify_static(self, static, destination)
            self.adapter.verify_checkout(checkout, destination)
            payload = {
                "release": self.plan[f"{destination}_tag"],
                "commit_sha": self.plan[f"{destination}_sha"],
                "rollback_target": self.plan[f"{original}_tag"],
                "artifact_sha256": self.plan_sha,
            }
            if checkout:
                payload["return_ref"] = checkout["base_ref"]
            identity_mode = 0o644
            if self.local_modes is not None:
                self.verify_identity_snapshot(identity)
                identity_mode = identity[1] if identity[1] is not None else 0o600
            self.fence_checkpoint()
            replace(self.identity, json_bytes(payload), identity_mode, scratch=self.state)
        except FenceLost:
            raise
        except Exception:
            self.restore(record)
            raise
        # Journal removal is the durable commit point. Interrupted recovery is repeatable.
        self.fence_checkpoint()
        remove(self.journal)
