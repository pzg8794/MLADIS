"""Fixture suite; explicit --qualify SOURCE PACKAGES SCRATCH enables real copy."""

import ast
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path
import tempfile
import traceback
import unittest
from unittest.mock import patch

from native_local_runtime import FrozenPythonRuntime, RelocatablePythonRuntime


_ABI = r'''
import platform, sqlite3, ssl, sys, sysconfig
def build_info():
    keys = ('SOABI', 'EXT_SUFFIX', 'Py_DEBUG', 'Py_GIL_DISABLED', 'SIZEOF_VOID_P',
            'WITH_PYMALLOC', 'ABIFLAGS')
    return dict(implementation=sys.implementation.name, machine=platform.machine(),
                minor=list(sys.version_info[:2]), patch=sys.version_info.micro,
                abi=dict(zip(keys, sysconfig.get_config_vars(*keys))),
                framework=sysconfig.get_config_var('PYTHONFRAMEWORK'),
                build=sys.version, ssl=ssl.OPENSSL_VERSION, sqlite=sqlite3.sqlite_version)
'''


_IMAGES = r'''
import ctypes, os
dyld = ctypes.CDLL(None)
dyld._dyld_image_count.restype = ctypes.c_uint32
dyld._dyld_get_image_name.argtypes = [ctypes.c_uint32]
dyld._dyld_get_image_name.restype = ctypes.c_char_p
images = [os.fsdecode(dyld._dyld_get_image_name(i))
          for i in range(dyld._dyld_image_count())]
'''


_PROBE = r'''
import sys, os
root = os.path.realpath(sys.argv[1])
def audit(event, args):
    if event in ('socket.connect', 'socket.bind', 'socket.getaddrinfo', 'sqlite3.connect',
                 'subprocess.Popen', 'os.system'):
        raise RuntimeError('probe prohibited operation: ' + event)
    if event == 'open' and isinstance(args[0], (str, bytes)):
        path = os.fsdecode(args[0])
        name = os.path.basename(path)
        if name == '.env' or name.startswith('.env.') or path.endswith(('.db', '.sqlite', '.sqlite3')):
            raise RuntimeError('probe prohibited data/config read')
sys.addaudithook(audit)
import importlib, json, ctypes
names = ('django', 'django.core.management', 'django.db.migrations',
         'gunicorn', 'gunicorn.app.wsgiapp', 'dj_database_url', 'allauth',
         'storages', 'google.cloud.storage', 'openai', 'psycopg', 'psycopg_binary',
         'dotenv', 'requests', 'stripe', 'whitenoise', 'ssl', 'sqlite3',
         'zlib', 'bz2', 'lzma', '_ctypes', '_decimal', 'readline',
         'cryptography.hazmat.bindings._rust', 'pydantic_core', 'jiter',
         'google_crc32c', '_cffi_backend')
imports = {}
for name in names:
    module = importlib.import_module(name)
    imports[name] = getattr(module, '__file__', None)
# No application modules, settings setup, database opens, clients or requests.
''' + _IMAGES + r'''
def confined(path):
    path = os.path.realpath(path)
    return path == root or path.startswith(root + os.sep)
outside = [p for p in images if not p.startswith(('/usr/lib/', '/System/Library/'))
           and not confined(p)]
module_outside = [getattr(m, '__file__') for m in tuple(sys.modules.values())
                  if getattr(m, '__file__', None) and not confined(m.__file__)]
report = {'version': sys.version, 'executable': sys.executable,
          'imports': imports, 'images': images, 'outside_images': outside,
          'outside_modules': module_outside, 'sys_path': sys.path,
          'native_authority': False}
print(json.dumps(report, sort_keys=True))
if sys.version_info[:2] != (3, 13) or outside or module_outside:
    raise RuntimeError('runtime confinement qualification failed')
'''


def diagnose(runtime):
    """Read-only source/linkage evidence; never treats rejected inputs as safe."""
    aliases = []
    queue = []
    for root in (runtime.framework, runtime.packages):
        for directory, directories, files in os.walk(str(root), followlinks=False):
            for name in directories + files:
                path = Path(directory) / name
                if path.is_symlink():
                    resolved = path.resolve(strict=False)
                    if os.path.isabs(os.readlink(str(path))) or not runtime._inside(resolved, root):
                        aliases.append({"path": str(path), "link": os.readlink(str(path)),
                                        "resolved": str(resolved)})
                elif path.is_file() and name != ".env" and not name.startswith(".env.") and path.suffix not in (".db", ".sqlite", ".sqlite3"):
                    if runtime._macho(path):
                        queue.append(path)
    visited = set()
    external = []
    errors = []
    basenames = {}
    collisions = []
    while queue:
        path = queue.pop()
        if path in visited:
            continue
        visited.add(path)
        try:
            dependencies, rpaths = runtime._dependencies(path)
            for name in dependencies:
                if runtime._system(name):
                    continue
                try:
                    resolved = runtime._resolve(name, path, rpaths)
                    digest = runtime._hash(resolved)
                    for basename in {resolved.name, Path(name).name}:
                        previous = basenames.get(basename)
                        if previous and previous[1] != digest:
                            collisions.append({"basename": basename,
                                               "first": previous[0], "second": str(resolved)})
                        basenames[basename] = (str(resolved), digest)
                    inside = any(runtime._inside(resolved, root)
                                 for root in (runtime.framework, runtime.packages))
                    if not inside:
                        external.append({"owner": str(path), "install_name": name,
                                         "resolved": str(resolved), "rpaths": rpaths})
                        if runtime._macho(resolved):
                            queue.append(resolved)
                except Exception as error:
                    errors.append({"owner": str(path), "install_name": name, "error": str(error)})
        except Exception as error:
            errors.append({"owner": str(path), "error": str(error)})
    return {"rejected_aliases": aliases, "external_dependency_edges": external,
            "linkage_errors": errors, "basename_collisions": collisions,
            "macho_files_examined": len(visited),
            "qualification": False, "native_authority": False}


def _trace_images(output):
    images = []
    for line in output.splitlines():
        if not line.startswith("dyld["):
            continue
        match = re.fullmatch(r"dyld\[\d+\]:\s+(?:<[^>]+>\s+)?(/.+)", line)
        if match:
            images.append(match.group(1))
    return images


def _root_override_evidence(output, root, expected_library):
    images = _trace_images(output)
    outside = [p for p in images if not FrozenPythonRuntime._system(p)
               and not FrozenPythonRuntime._inside(Path(p).resolve(), root)]
    # An empty trace or simply finding the copied executable is not proof.
    return {"images": images, "outside_images": outside,
            "root_override_worked": str(expected_library) in images and not outside}


def root_override_probe(source, packages, scratch):
    """One startup-only negative litmus; never a runtime qualification PASS.

    No packages/stdlib are copied or imported. -V exits before Python setup.
    DYLD_ROOT_PATH must relocate the first framework dependency to proceed.
    The production runtime remains unchanged until that prerequisite is proven.
    """
    scratch = Path(scratch)
    scratch.mkdir(mode=0o700)
    root = scratch / "mirror"
    root.mkdir(mode=0o700)
    result = {"status": "HOLD", "native_authority": False,
              "imports_executed": False, "root_override_worked": False,
              "scope": "startup-only root-override litmus"}
    try:
        runtime = FrozenPythonRuntime(source, packages, root)
        library = runtime.framework / "Versions/3.13/Python"
        dependencies, unused_rpaths = runtime._dependencies(runtime.source_python)
        if str(library) not in dependencies:
            raise ValueError("executable does not load the expected framework library")
        records = []
        for path in (runtime.source_python, library):
            before = path.stat()
            if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or stat.S_IMODE(before.st_mode) & 0o7022:
                raise ValueError("unsafe litmus source file")
            digest = runtime._hash(path)
            destination = root / path.relative_to("/")
            destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            shutil.copy2(str(path), str(destination))
            after = path.stat()
            if before != after or runtime._hash(path) != digest or runtime._hash(destination) != digest:
                raise ValueError("litmus source/copy drift")
            if stat.S_IMODE(destination.stat().st_mode) != stat.S_IMODE(before.st_mode):
                raise ValueError("litmus copy mode drift")
            records.append({"source": str(path), "copy": str(destination), "sha256": digest,
                            "mode": stat.S_IMODE(before.st_mode), "device": before.st_dev,
                            "inode": before.st_ino, "bytes": before.st_size})
        argv = [str(root / runtime.source_python.relative_to("/")), "-B", "-s", "-S", "-P", "-V"]
        env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C",
               "DYLD_ROOT_PATH": str(root), "DYLD_PRINT_LIBRARIES": "1",
               "DYLD_PRINT_ENV": "1", "PYTHONNOUSERSITE": "1",
               "PYTHONDONTWRITEBYTECODE": "1"}
        result.update(argv=argv, env=env, copies=records)
        process = subprocess.run(argv, env=env, cwd=str(scratch), text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        (scratch / "stdout.log").write_text(process.stdout)
        (scratch / "dyld.stderr.log").write_text(process.stderr)
        result.update(_root_override_evidence(process.stderr, root, root / library.relative_to("/")))
        result["returncode"] = process.returncode
        result["source_and_copy_unchanged_after_execution"] = all(
            runtime._hash(Path(r["source"])) == r["sha256"] and
            runtime._hash(Path(r["copy"])) == r["sha256"] for r in records)
        # Retain the exact installed vendor documentation, not a cached rendering.
        manual = Path("/usr/share/man/man1/dyld.1")
        (scratch / "installed-dyld.1").write_bytes(manual.read_bytes())
        result["manual_sha256"] = runtime._hash(manual)
        result["manual_documents_root_path"] = "DYLD_ROOT_PATH" in manual.read_text()
    except Exception as error:
        result["error"] = str(error)
        (scratch / "failure.log").write_text(traceback.format_exc())
    finally:
        shutil.rmtree(str(root))
        result["mirror_removed"] = not root.exists()
        (scratch / "result.json").write_text(json.dumps(result, indent=2, sort_keys=True))
    print(json.dumps(result, indent=2, sort_keys=True))
    return 1  # This prerequisite-only experiment never emits qualification GO.


def qualify(source, packages, scratch):
    """Explicit same-UID experiment; retain logs, always remove owned snapshot."""
    scratch = Path(scratch)
    scratch.mkdir(mode=0o700)
    target = scratch / "snapshot"
    result = {"native_authority": False, "qualified": False,
              "imports_executed": False, "dyld_qualified": False,
              "source_python": source, "site_packages": packages,
              "implementation_sha256": FrozenPythonRuntime._hash(
                  Path(__file__).with_name("native_local_runtime.py")),
              "test_sha256": FrozenPythonRuntime._hash(Path(__file__))}
    try:
        runtime = FrozenPythonRuntime(source, packages, target)
        receipt = runtime.prepare()
        (scratch / "receipt.json").write_text(json.dumps(receipt, sort_keys=True))
        description = runtime.description()
        env = dict(description["env"], DYLD_PRINT_LIBRARIES="1")
        process = subprocess.run(description["argv"] + ["-c", _PROBE, str(target)],
                                 cwd=str(scratch), env=env, text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 timeout=120)
        result["imports_executed"] = True
        (scratch / "probe.stdout.json").write_text(process.stdout)
        (scratch / "probe.dyld.stderr.log").write_text(process.stderr)
        result["probe_returncode"] = process.returncode
        if process.returncode:
            raise RuntimeError("actual import probe failed; see probe logs")
        probe = json.loads(process.stdout)
        trace_paths = []
        for line in process.stderr.splitlines():
            if line.startswith("dyld["):
                match = re.fullmatch(r"dyld\[\d+\]:\s+(?:<[^>]+>\s+)?(/.+)", line)
                if not match:
                    raise ValueError("unrecognized dyld trace: " + line)
                trace_paths.append(match.group(1))
        if not trace_paths:
            raise ValueError("DYLD_PRINT_LIBRARIES produced no image evidence")
        outside = [p for p in trace_paths if not runtime._system(p)
                   and not runtime._inside(Path(p).resolve(), target)]
        if outside:
            raise ValueError("dyld loaded outside snapshot: " + repr(outside))
        if not set(probe["images"]).issubset(set(trace_paths)):
            raise ValueError("dyld trace does not cover in-process loaded images")
        runtime.verify(receipt)
        result.update(qualified=True, dyld_qualified=True,
                      entry_count=len(receipt["entries"]),
                      bytes=sum(r.get("bytes", 0) for r in receipt["entries"].values()),
                      dependency_edges=len(receipt["dependencies"]),
                      image_count=len(probe["images"]), trace_count=len(trace_paths),
                      receipt_sha256=runtime._hash(scratch / "receipt.json"))
    except Exception as error:
        result["error"] = str(error)
        (scratch / "failure.log").write_text(traceback.format_exc())
    finally:
        if target.exists():
            shutil.rmtree(str(target))
        result["snapshot_removed"] = not target.exists()
        (scratch / "result.json").write_text(json.dumps(result, indent=2, sort_keys=True))
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["qualified"] else 1


_PINS = dict(distribution_sha256="c146eb25e1d98fb82a6f289fab185aaaf4056e04f2dbfceb79a6568334fd5877",
             packages_sha256="3b01d367111741d1205be158011d7e1b0c81c8d48628fd11b529cb233d9ff083")


def _check_abi(before, after):
    if (before["implementation"] != "cpython" or before["machine"] != "arm64"
            or before["minor"] != [3, 13] or before["patch"] != 3 or after["patch"] != 16
            or any(before[key] != after[key] for key in ("implementation", "machine", "minor", "abi"))
            or not before["abi"]["SOABI"] or not before["abi"]["EXT_SUFFIX"]):
        raise ValueError("canonical and frozen ABI mismatch")


def _check_images(trace, runtime, receipt):
    paths = []
    seen = set()
    for line in trace.splitlines():
        if not line.startswith("dyld["):
            continue
        image = re.fullmatch(r"dyld\[(\d+)\]:\s+(?:<[^>]+>\s+)?(/.+)", line)
        if image:
            paths.append(image[2])
            seen.add((image[1], Path(image[2]).name))
            continue
        # macOS also logs moves of already enumerated images, by leaf name.
        moved = re.fullmatch(r"dyld\[(\d+)\]: move (?:loaded to delayed|delayed to loaded): ([^/]+)", line)
        if not moved or moved.groups() not in seen:
            raise ValueError("unrecognized standalone trace record: " + line)
    executable = str(runtime.target / runtime.python_relative)
    if executable not in paths or "/usr/lib/libSystem.B.dylib" not in paths:
        raise ValueError("missing or malformed standalone executable trace")
    for name in paths:
        if runtime._system(name):
            continue
        path = Path(name).resolve(strict=True)
        if not runtime._inside(path, runtime.target):
            raise ValueError("external image: " + name)
        record = receipt["entries"].get(str(path.relative_to(runtime.target)), {})
        if record.get("kind") != "file" or record["sha256"] != runtime._hash(path):
            raise ValueError("unbound runtime image")
    return paths


def _check_imports(probe, runtime, images, app=None):
    exe = str(runtime.target / runtime.python_relative)
    paths = probe["sys_path"]
    if (probe["executable"] != exe or exe not in probe["images"]
            or not set(probe["images"]).issubset(images)
            or probe["outside_images"] or probe["outside_modules"]
            or str(runtime.target / "site-packages") not in paths
            or any(not Path(p).is_absolute() or not (runtime._inside(Path(p).resolve(), runtime.target)
                                                     or app is not None and Path(p) == app)
                   for p in paths)):
        raise ValueError("unconfined executable, images, module or import path")


_CALENDAR_SMOKE = r'''
import django, json
django.setup()
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import transaction
from django.test import Client
from bookings.models import AvailabilityBlock, BookableItem, DailyPriceOverride

with transaction.atomic():
    user = get_user_model().objects.get(username="fixture-staff")
    assert not user.is_superuser
    client = Client(HTTP_HOST="localhost", HTTP_DNT="1", HTTP_SEC_GPC="1")
    client.force_login(user)
    stay = BookableItem.objects.get(slug="fixture-stay")
    assert client.get("/ops/calendar/").status_code == 200
    def snapshot():
        response = client.get("/api/ops/calendar/", {"item": stay.pk, "date": "2038-06-10"})
        assert response.status_code == 200 and response.json()["selected_item_id"] == stay.pk
        return response.json()["permissions"]
    assert not any(snapshot().values())
    checks = {}
    for suffix, model, extra in (("blocks", AvailabilityBlock, {"reason": "Synthetic block"}),
                                 ("prices", DailyPriceOverride, {"nightly_price": "150.00"})):
        url = "/api/ops/calendar/" + suffix + "/"
        data = dict(extra, item=stay.pk, start_date="2038-06-10", end_date="2038-06-11")
        def create():
            return client.post(url, data=json.dumps(data), content_type="application/json")
        denied = create()
        assert denied.status_code == 403 and not model.objects.filter(item=stay).exists()
        user.user_permissions.add(*Permission.objects.filter(
            content_type__app_label="bookings", codename__in=["add_" + model._meta.model_name,
                                                              "delete_" + model._meta.model_name]))
        created = create()
        assert created.status_code == 201
        key = created.json()["id"]
        assert model.objects.filter(pk=key, item=stay).exists()
        deleted = client.delete(url, data=json.dumps({"id": key}), content_type="application/json")
        assert deleted.status_code == 200 and not model.objects.filter(pk=key).exists()
        checks[suffix] = [denied.status_code, created.status_code, deleted.status_code]
    permissions = snapshot()
    assert not permissions["create_reservation"] and sum(permissions.values()) == 4
    transaction.set_rollback(True)
print(json.dumps(checks))
'''


_STAGE_EVIDENCE = _IMAGES + r'''
import sys, json
print("FROZEN_EVIDENCE=" + json.dumps({
    "images": images, "executable": sys.executable, "sys_path": sys.path,
    "origins": sorted({os.path.realpath(m.__file__) for m in tuple(sys.modules.values())
                       if getattr(m, "__file__", None)}),
}))
'''


def _check_stage(report, runtime, images, receipt, app, staged):
    if not report["origins"]:
        raise ValueError("missing stage imports")
    for name in report["origins"]:
        path = Path(name)
        if runtime._inside(path, runtime.target):
            expected = receipt["entries"][str(path.relative_to(runtime.target))]["sha256"]
        elif runtime._inside(path, app):
            expected = staged[str(path.relative_to(app.parent))]
        else:
            raise ValueError("external module in Django stage")
        if path.resolve(strict=True) != path or runtime._hash(path) != expected:
            raise ValueError("unverified module origin")
    _check_imports(dict(report, outside_images=[], outside_modules=[]), runtime, images, app)


def _check_newer(after, newer):
    for name, original in after.items():
        observed = {row[0]: row for row in newer[name]}
        if any(observed.get(row[0]) != row for row in original):
            raise ValueError("existing row changed after migration: " + name)
    old = {row[0] for row in after["bookinginquiry"]}
    added = [row for row in newer["bookinginquiry"] if row[0] not in old]
    if len(added) != 1:
        raise ValueError("missing post-migration row")
    quote = json.loads(added[0][-1])
    if not quote.get("revision") or quote.get("stay_cents") != 17825 or quote.get("note") != "Synthetic reviewed terms":
        raise ValueError("unexpected post-migration quote")


def _calendar_probe(runtime, receipt, scratch):
    """Exercise the existing reviewed scripts with fresh isolated processes."""
    from code_only_release import git, read_app
    from code_only_runtime import STATIC_DIR
    from local_booking_migration import READINESS, CALENDAR_TARGET
    from migration_rehearsal_runtime import DJANGO_STAGE
    from migration_release import NEW, SQLiteMigrationState
    from test_local_booking_migration import BASE_SOURCE, ROOT
    from test_migration_release import SYNTHETIC_RECORDS, records

    launch = runtime.description()
    report = {"baseline": BASE_SOURCE, "calendar": CALENDAR_TARGET, "steps": []}
    with tempfile.TemporaryDirectory(dir=scratch, prefix="isolated-") as case:
        app = Path(case) / "airbnb_agent"
        database = app / "db.sqlite3"
        env = dict(launch["env"], HOME=case, TMPDIR=case, DJANGO_SETTINGS_MODULE="config.settings",
                   EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                   SECRET_KEY="isolated-fixture-only", ALLOWED_HOSTS="localhost", DEBUG="False",
                   MLADIS_DATASTORE_LIVE_SYNC_DRIVE="False", DYLD_PRINT_LIBRARIES="1")

        staged = {}
        def stage(revision):
            files = read_app(ROOT, revision)
            for obsolete in staged.keys() - files.keys():
                (Path(case) / obsolete).unlink()
            staged.clear()
            staged.update({name: hashlib.sha256(data).hexdigest() for name, (data, _) in files.items()})
            report[revision] = git(ROOT, "rev-parse", revision + ":airbnb_agent").decode().strip()
            for name, (data, mode) in files.items():
                destination = Path(case) / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(data)
                destination.chmod(mode)
            if (app / ".env").exists() or any((Path(case) / name).read_bytes() != data
                                              for name, (data, _) in files.items()):
                raise ValueError("fixture source mismatch")

        def run(step, code=DJANGO_STAGE, *, operation=None):
            args = [str(database)] if code == READINESS else [operation or step, str(database), STATIC_DIR]
            bootstrap = launch["bootstrap"] + "sys.path.insert(0, %r)\n" % str(app)
            result = subprocess.run(launch["argv"] + ["-c", bootstrap + code + "\n" + _STAGE_EVIDENCE, *args],
                                    env=env, cwd=app, capture_output=True, text=True, timeout=90)
            (scratch / (step + ".log")).write_text(result.stderr)
            result.check_returncode()
            images = _check_images(result.stderr, runtime, receipt)
            output, sep, raw = result.stdout.rpartition("FROZEN_EVIDENCE=")
            if not sep:
                raise ValueError("missing process evidence")
            evidence = json.loads(raw)
            _check_stage(evidence, runtime, images, receipt, app, staged)
            (scratch / (step + ".json")).write_text(raw)
            report["steps"].append({"operation": step, "trace": len(images), "images": len(evidence["images"]),
                                    "origins": len(evidence["origins"])})
            return output.strip()

        stage(BASE_SOURCE)
        run("seed")
        run("seed-records", SYNTHETIC_RECORDS)
        state = SQLiteMigrationState(database)
        identity = state.database_id()
        before = records(database)
        if state.schema(identity) != "0033" or not all(before.values()):
            raise ValueError("expected populated synthetic 0033")
        stage(CALENDAR_TARGET)
        report["migration_sha256"] = runtime._hash(app / ("bookings/migrations/" + NEW + ".py"))
        report["plan"] = json.loads(run("plan"))
        if report["plan"] != [["bookings", NEW, False]]:
            raise ValueError("unexpected migration plan")
        run("migrate")
        after = records(database)
        report["remaining"] = json.loads(run("plan-after", operation="plan"))
        if state.schema(identity) != "0034" or report["remaining"] != []:
            raise ValueError("unexpected post-migration state")
        for table, rows in before.items():
            current = after[table]
            if table == "bookinginquiry":
                if any(json.loads(row[-1]) != {} for row in current):
                    raise ValueError("reviewed_quote default differs")
                current = [row[:-1] for row in current]
            if rows != current:
                raise ValueError("synthetic row drift: " + table)
        report["preserved_rows"] = {name: len(rows) for name, rows in before.items()}
        run("prepare")
        if records(database) != after:
            raise ValueError("preparation changed migrated records")
        for ext in ("css", "js"):
            asset = STATIC_DIR + "/app." + ext
            report[ext] = runtime._hash(app / "staticfiles" / asset)
            if report[ext] != runtime._hash(app / "bookings/static" / asset):
                raise ValueError("collected calendar bundle differs")
        run("post-migration-records", SYNTHETIC_RECORDS)
        newer = records(database)
        _check_newer(after, newer)
        report["staff_api"] = json.loads(run("calendar", _CALENDAR_SMOKE))
        if records(database) != newer:
            raise ValueError("calendar smoke changed booking graph")
        stable = runtime._hash(database)
        if (run("readiness", READINESS) != "READONLY_DJANGO_READY"
                or runtime._hash(database) != stable or records(database) != newer):
            raise ValueError("readiness or preservation failure")
        report.update(schema="0034", integrity="ok", foreign_keys="ok", database="synthetic",
                      newer_preserved=True, sqlite_mode_ro_write_rejected=True, worker_restart=False)
    return report


def standalone(source, packages, reference, scratch):
    """One opt-in, non-root Darwin fixture. Never select a live interpreter."""
    from rehearse_code_only_release import verify_sandbox
    scratch = Path(scratch)
    if not __debug__ or os.geteuid() == 0 or sys.platform != "darwin" or scratch.resolve() != scratch:
        raise ValueError("unprivileged Darwin scratch required")
    scratch.mkdir(mode=0o700)
    result = dict(qualified=False, native_authority=False, serving_change=False, pins=_PINS,
                  implementation_sha256=FrozenPythonRuntime._hash(Path(__file__).with_name("native_local_runtime.py")),
                  test_sha256=FrozenPythonRuntime._hash(Path(__file__)))
    try:
        verify_sandbox(scratch, Path(__file__).resolve().parents[2])
        reference = str(Path(reference).resolve(strict=True))
        if FrozenPythonRuntime._hash(Path(reference)) != "b466cd87f0ecc035de0bb2d6d0addd867ff69508668f84e95b019d40850a73b8":
            raise ValueError("unexpected reference interpreter")
        with tempfile.TemporaryDirectory(dir=scratch) as frozen:
            runtime = RelocatablePythonRuntime(source, packages, Path(frozen) / "snapshot", **_PINS)
            receipt = runtime.prepare()
            launch = runtime.description()
            result.update(source=str(runtime.source_python), executable_sha256=runtime._hash(runtime.source_python),
                          reference=reference,
                          reference_sha256=runtime._hash(Path(reference)), packages=str(runtime.packages),
                          entries=len(receipt["entries"]), edges=len(receipt["dependencies"]),
                          binaries={p: record["sha256"] for p, record in receipt["entries"].items()
                                    if record["kind"] == "file" and runtime._macho(runtime.target / p)})
            abi = _ABI + "\nimport json;print(json.dumps(build_info()))"
            result["reference_build"] = json.loads(subprocess.check_output(
                [reference, "-I", "-S", "-B", "-c", abi], cwd=scratch, env=launch["env"], text=True, timeout=30))
            env = dict(launch["env"], DYLD_PRINT_LIBRARIES="1")
            def execute(label, code, *args):
                process = subprocess.run(launch["argv"] + ["-c", launch["bootstrap"] + code, *args],
                                         cwd=scratch, env=env, text=True, capture_output=True, timeout=90)
                (scratch / (label + ".log")).write_text(process.stderr)
                process.check_returncode()
                return json.loads(process.stdout), _check_images(process.stderr, runtime, receipt)
            result["frozen_build"], _ = execute("abi", abi)
            _check_abi(result["reference_build"], result["frozen_build"])
            probe, images = execute("imports", _PROBE, str(runtime.target))
            _check_imports(probe, runtime, images)
            (scratch / "imports.json").write_text(json.dumps(probe, sort_keys=True))
            result.update(imports=len(probe["imports"]), images=len(probe["images"]), trace=len(images))
            runtime.verify(receipt)
            result["calendar"] = _calendar_probe(runtime, receipt, scratch)
            runtime.verify(receipt)
            for relative, root in (("runtime", runtime.framework), ("site-packages", runtime.packages)):
                runtime._check_input(relative, runtime._inventory(root))
        result["qualified"] = True
    except Exception as error:
        result["error"] = str(error)
        (scratch / "failure.log").write_text(traceback.format_exc())
    finally:
        (scratch / "result.json").write_text(json.dumps(result, sort_keys=True, indent=2))
    print(json.dumps({k: v for k, v in result.items() if k not in {"binaries", "error"}}, sort_keys=True))
    return 0 if result["qualified"] else 1


class StandaloneTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.exe = self.root / "distribution/bin/python3.13"
        self.exe.parent.mkdir(parents=True)
        self.exe.write_bytes(bytes.fromhex("cffaedfe") + b"fixture")
        self.exe.chmod(0o755)
        stdlib = self.root / "distribution/lib/python3.13"
        stdlib.mkdir(parents=True)
        (stdlib / "os.py").touch()
        self.packages = self.root / "packages"
        self.packages.mkdir()
        self.module = self.packages / "example.py"
        self.module.write_text("value = 1\n")
        self.target = self.root / "frozen"
        self.runtime = RelocatablePythonRuntime(self.exe, self.packages, self.target, **_PINS)
        for name, source in (("runtime", self.exe.parents[1]), ("site-packages", self.packages)):
            records = json.dumps(self.runtime._inventory(source), sort_keys=True, separators=(",", ":"))
            self.runtime.pins[name] = hashlib.sha256(records.encode()).hexdigest()

    def prepare(self, deps=(), paths=()):
        with patch.object(self.runtime, "_dependencies", return_value=(deps, paths)):
            return self.runtime.prepare()

    def test_explicit_no_override_launch(self):
        with self.assertRaisesRegex(ValueError, "Python.framework"):
            FrozenPythonRuntime(self.exe, self.packages, self.target)
        result = self.prepare()
        launch = result["launch"]
        self.assertEqual(launch["argv"], [str(self.target / "runtime/bin/python3.13"), "-I", "-S", "-B"])
        self.assertEqual(set(launch["env"]), {"PATH", "LC_ALL"})
        self.assertFalse(result["native_authority"] or result["loaded_libraries_qualified"])
        (self.target / "site-packages/example.py").write_text("drift")
        with self.assertRaisesRegex(ValueError, "tampered"):
            self.runtime.verify(result)

    def test_reject_drift_in_either_tree_before_copy(self):
        self.module.write_text("drift")
        with self.assertRaisesRegex(ValueError, "site-packages"):
            self.prepare()
        self.exe.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "runtime"):
            self.prepare()
        self.assertFalse(self.target.exists())

    def test_reject_external_alias(self):
        (self.packages / "global").symlink_to("../distribution")
        with self.assertRaisesRegex(ValueError, "alias"):
            self.prepare()
        self.assertFalse(self.target.exists())

    def test_reject_hardlink(self):
        os.link(self.module, self.root / "elsewhere")
        with self.assertRaisesRegex(ValueError, "hard-linked"):
            self.prepare()

    def test_reject_unbound_rpath_and_absolute_dependency(self):
        with self.assertRaisesRegex(ValueError, "unbound"):
            self.prepare(paths=["/opt/untrusted"])
        with self.assertRaisesRegex(ValueError, "outside"):
            self.prepare([str(self.exe)])
        self.assertFalse(self.target.exists())

    def test_missing_external_or_tampered_loaded_image(self):
        receipt = self.prepare()
        path = self.target / "runtime/bin/python3.13"
        system = "/usr/lib/libSystem.B.dylib"
        executable = "dyld[55]: <ID> " + str(path)
        trace = executable + "\ndyld[55]: " + system
        self.assertEqual(_check_images(trace, self.runtime, receipt), [str(path), system])
        for invalid in ("", executable, trace + "\ndyld[55]: /unparsed line\n", trace + "\ndyld[55]: " + str(self.exe)):
            with self.assertRaises((ValueError, OSError)):
                _check_images(invalid, self.runtime, receipt)
        path.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "unbound"):
            _check_images(trace, self.runtime, receipt)

    def test_wrong_executable_or_external_python_path(self):
        exe = str(self.target / "runtime/bin/python3.13")
        probe = dict(executable=exe, images=[exe], sys_path=[str(self.target / "site-packages")],
                     outside_images=[], outside_modules=[])
        _check_imports(probe, self.runtime, [exe])
        for change in (dict(executable=str(self.exe)), dict(sys_path=probe["sys_path"] + [""]),
                       dict(sys_path=probe["sys_path"] + [str(self.packages)]), dict(images=[]),
                       dict(outside_modules=["external"])):
            with self.assertRaisesRegex(ValueError, "unconfined"):
                _check_imports({**probe, **change}, self.runtime, [exe])

    def test_delayed_image_must_match_prior_process_and_image(self):
        result = self.prepare()
        exe = str(self.target / "runtime/bin/python3.13")
        system = "/usr/lib/libSystem.B.dylib"
        trace = "dyld[8]: <ID> %s\ndyld[8]: %s\n" % (exe, system)
        delayed = "dyld[8]: move loaded to delayed: libSystem.B.dylib"
        self.assertEqual(_check_images(trace + delayed, self.runtime, result), [exe, system])
        for wrong in (delayed.replace("[8]", "[9]"), delayed.replace("libSystem", "missing"), "dyld[8]: unknown"):
            with self.assertRaisesRegex(ValueError, "unrecognized"):
                _check_images(trace + wrong, self.runtime, result)

    def test_partial_stage_evidence_or_external_origin_fails(self):
        receipt = self.prepare()
        exe = str(self.target / "runtime/bin/python3.13")
        probe = dict(executable=exe, images=[exe, "/usr/lib/libSystem.B.dylib"],
                     sys_path=[str(self.target / "site-packages")],
                     origins=[str(self.target / "site-packages/example.py")])
        _check_stage(probe, self.runtime, probe["images"], receipt, self.root / "app", {})
        with self.assertRaisesRegex(ValueError, "unconfined"):
            _check_stage(probe, self.runtime, [exe], receipt, self.root / "app", {})
        with self.assertRaisesRegex(ValueError, "external module"):
            _check_stage(dict(probe, origins=[str(self.module)]), self.runtime, probe["images"],
                         receipt, self.root / "app", {})

    def test_newer_quote_does_not_hide_data_loss(self):
        after = {"bookinginquiry": [(1, "{}")], "invoice": [(1, 100)]}
        quote = dict(revision="fixture", stay_cents=17825, note="Synthetic reviewed terms")
        newer = dict(after, bookinginquiry=[(1, "{}"), (2, json.dumps(quote))])
        _check_newer(after, newer)
        for drift in (dict(invoice=[(1, 101)]), dict(bookinginquiry=[(1, "{}"), (2, "{}")])):
            with self.assertRaises(ValueError):
                _check_newer(after, {**newer, **drift})

    def test_mismatched_build_or_architecture(self):
        before = dict(implementation="cpython", machine="arm64", minor=[3, 13], patch=3,
                      abi=dict(SOABI="cpython-313-darwin", EXT_SUFFIX=".cpython-313-darwin.so"))
        after = dict(before, patch=16)
        _check_abi(before, after)
        for change in (dict(machine="x86_64"), dict(patch=3), dict(abi=dict(before["abi"], Py_DEBUG=1))):
            with self.assertRaisesRegex(ValueError, "ABI mismatch"):
                _check_abi(before, {**after, **change})


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mladis-frozen-runtime-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.framework = self.root / "Python.framework"
        self.python = self.framework / "Versions/3.13/Resources/Python.app/Contents/MacOS/Python"
        self.python.parent.mkdir(parents=True)
        self.python.write_bytes(bytes.fromhex("cffaedfe") + b"fixture")
        self.python.chmod(0o755)
        (self.framework / "Versions/Current").symlink_to("3.13")
        self.packages = self.root / "packages"
        self.packages.mkdir()
        (self.packages / "example.py").write_text("value = 1\n")
        self.target = self.root / "frozen"
        self.runtime = FrozenPythonRuntime(self.python, self.packages, self.target)

    def prepare(self, dependencies=""):
        def otool(option, path):
            if option == "-l":
                return ""
            return str(path) + ":\n" + dependencies
        with patch.object(FrozenPythonRuntime, "_otool", side_effect=otool):
            return self.runtime.prepare()

    def test_snapshot_and_tamper(self):
        receipt = self.prepare()
        self.assertTrue(self.runtime.verify(receipt))
        self.assertFalse(receipt["native_authority"])
        self.assertEqual(os.readlink(self.target / "Python.framework/Versions/Current"), "3.13")
        (self.target / "site-packages/example.py").write_text("tampered")
        with self.assertRaises(ValueError):
            self.runtime.verify(receipt)

    def test_target_exists_preserved(self):
        self.target.mkdir()
        with self.assertRaises(FileExistsError):
            self.prepare()
        self.assertTrue(self.target.is_dir())

    def test_alias_escape(self):
        (self.packages / "escape").symlink_to(self.python)
        with self.assertRaisesRegex(ValueError, "alias"):
            self.prepare()
        self.assertFalse(self.target.exists())

    def test_internal_symlink_0777_is_allowed(self):
        link = self.framework / "Versions/Current"
        real_lstat = Path.lstat
        def lstat(path, *args, **kwargs):
            result = real_lstat(path, *args, **kwargs)
            if stat.S_ISLNK(result.st_mode):
                fields = list(result)
                fields[0] = stat.S_IFLNK | 0o777
                return os.stat_result(fields)
            return result
        with patch.object(Path, "lstat", lstat):
            self.assertEqual(stat.S_IMODE(link.lstat().st_mode), 0o777)
            receipt = self.prepare()
            self.assertTrue(self.runtime.verify(receipt))

    def test_0777_symlink_escape_still_rejected(self):
        (self.packages / "escape").symlink_to("../Python.framework")
        real_lstat = Path.lstat
        def lstat(path, *args, **kwargs):
            result = real_lstat(path, *args, **kwargs)
            if stat.S_ISLNK(result.st_mode):
                fields = list(result)
                fields[0] = stat.S_IFLNK | 0o777
                return os.stat_result(fields)
            return result
        with patch.object(Path, "lstat", lstat):
            with self.assertRaisesRegex(ValueError, "alias"):
                self.prepare()
        self.assertFalse(self.target.exists())

    def test_internal_link_does_not_hide_unsafe_referent(self):
        entry = self.framework / "Versions/3.13/unsafe"
        entry.write_bytes(b"fixture")
        entry.chmod(0o666)
        (entry.parent / "alias").symlink_to("unsafe")
        with self.assertRaisesRegex(ValueError, "mode"):
            self.prepare()
        self.assertFalse(self.target.exists())

    def test_unsafe_mode(self):
        (self.packages / "example.py").chmod(0o666)
        with self.assertRaisesRegex(ValueError, "mode"):
            self.prepare()
        self.assertFalse(self.target.exists())

    def test_collision(self):
        libraries = []
        for name, contents in (("a", b"one"), ("b", b"two")):
            directory = self.root / name
            directory.mkdir()
            library = directory / "same.dylib"
            library.write_bytes(bytes.fromhex("cffaedfe") + contents)
            libraries.append(library)
        deps = "".join("\t%s (compatibility version 1.0.0, current version 1.0.0)\n" % p for p in libraries)
        with self.assertRaisesRegex(ValueError, "colliding"):
            self.prepare(deps)
        self.assertFalse(self.target.exists())

    def test_external_library_closure(self):
        library = self.root / "external.dylib"
        library.write_bytes(bytes.fromhex("cffaedfe") + b"library")
        receipt = self.prepare("\t%s (compatibility version 1.0.0, current version 1.0.0)\n" % library)
        self.assertEqual((self.target / "lib/external.dylib").read_bytes(), library.read_bytes())
        self.assertTrue(self.runtime.verify(receipt))

    def test_external_versioned_library_uses_install_basename(self):
        library = self.root / "libexample.1.2.dylib"
        library.write_bytes(bytes.fromhex("cffaedfe") + b"library")
        alias = self.root / "libexample.1.dylib"
        alias.symlink_to(library.name)
        receipt = self.prepare("\t%s (compatibility version 1.0.0, current version 1.0.0)\n" % alias)
        self.assertEqual((self.target / "lib/libexample.1.dylib").read_bytes(), library.read_bytes())
        self.assertTrue(self.runtime.verify(receipt))

    def test_environment_is_not_inherited(self):
        with patch.dict(os.environ, {"STRIPE_SECRET_KEY": "not-real", "DYLD_INSERT_LIBRARIES": "/bad", "PYTHONSTARTUP": "/bad"}):
            env = self.runtime.description()["env"]
        self.assertNotIn("STRIPE_SECRET_KEY", env)
        self.assertNotIn("DYLD_INSERT_LIBRARIES", env)
        self.assertNotIn("PYTHONSTARTUP", env)
        self.assertEqual(env["PYTHONNOUSERSITE"], "1")

    def test_rpath_resolution_and_failure(self):
        library = self.python.parent / "internal.dylib"
        library.write_bytes(b"fixture")
        self.assertEqual(self.runtime._resolve("@rpath/internal.dylib", self.python, ["@loader_path"]), library)
        with self.assertRaises(ValueError):
            self.runtime._resolve("@rpath/missing.dylib", self.python, [])

    def test_no_configuration_read_or_copy(self):
        (self.packages / ".env").write_text("fixture only")
        with self.assertRaisesRegex(ValueError, "configuration/data"):
            self.prepare()
        self.assertFalse(self.target.exists())

    def test_mode_and_extra_entry_tamper(self):
        receipt = self.prepare()
        entry = self.target / "site-packages/example.py"
        entry.chmod(0o600)
        with self.assertRaises(ValueError):
            self.runtime.verify(receipt)

    def test_otool_rpath_parser(self):
        with patch.object(FrozenPythonRuntime, "_otool", side_effect=[
                "fixture:\n\t/usr/lib/libSystem.B.dylib (compatibility version 1.0.0, current version 1.0.0)\n",
                "Load command 1\n          cmd LC_RPATH\n      cmdsize 32\n         path @loader_path (offset 12)\n"]):
            deps, paths = self.runtime._dependencies(self.python)
        self.assertEqual(paths, ["@loader_path"])
        self.assertEqual(deps, ["/usr/lib/libSystem.B.dylib"])

    def test_install_identity_is_not_a_dependency(self):
        with patch.object(FrozenPythonRuntime, "_otool", side_effect=[
                "fixture:\n\t/DLC/nonexistent/libexample.dylib (compatibility version 1.0.0, current version 1.0.0)\n\t/usr/lib/libSystem.B.dylib (compatibility version 1.0.0, current version 1.0.0)\n",
                "Load command 1\n          cmd LC_ID_DYLIB\n      cmdsize 80\n         name /DLC/nonexistent/libexample.dylib (offset 24)\n"]):
            deps, paths = self.runtime._dependencies(self.python)
        self.assertEqual(deps, ["/usr/lib/libSystem.B.dylib"])
        self.assertEqual(paths, [])

    def test_python39_syntax(self):
        for name in ("native_local_runtime.py", "test_native_local_runtime.py"):
            ast.parse(Path(__file__).with_name(name).read_text(), feature_version=(3, 9))

    def test_root_override_requires_library_not_just_executable(self):
        copied_library = self.target / "opt/vendor/Python"
        output = "dyld[42]: <UUID> %s\n" % (self.target / "bin/python")
        self.assertFalse(_root_override_evidence(output, self.target, copied_library)["root_override_worked"])
        self.assertFalse(_root_override_evidence("", self.target, copied_library)["root_override_worked"])

    def test_root_override_rejects_original_dependency(self):
        copied_library = self.target / "opt/vendor/Python"
        output = "dyld[42]: <UUID> %s\ndyld[42]: <UUID> /opt/vendor/Python\n" % copied_library
        evidence = _root_override_evidence(output, self.target, copied_library)
        self.assertFalse(evidence["root_override_worked"])
        self.assertEqual(evidence["outside_images"], ["/opt/vendor/Python"])

    def test_root_override_requires_confined_library_trace(self):
        copied_library = self.target / "opt/vendor/Python"
        output = "dyld[42]: <UUID> %s\ndyld[42]: <UUID> /usr/lib/libSystem.B.dylib\n" % copied_library
        self.assertTrue(_root_override_evidence(output, self.target, copied_library)["root_override_worked"])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--standalone":
        parser = argparse.ArgumentParser()
        parser.add_argument("--standalone", nargs=4, metavar=("SOURCE", "PACKAGES", "REFERENCE", "SCRATCH"))
        sys.exit(standalone(*parser.parse_args().standalone))
    if len(sys.argv) > 1 and sys.argv[1] == "--root-override-probe":
        parser = argparse.ArgumentParser()
        parser.add_argument("--root-override-probe", nargs=3, metavar=("SOURCE", "PACKAGES", "SCRATCH"))
        args = parser.parse_args()
        sys.exit(root_override_probe(*args.root_override_probe))
    if len(sys.argv) > 1 and sys.argv[1] == "--qualify":
        parser = argparse.ArgumentParser()
        parser.add_argument("--qualify", nargs=3, metavar=("SOURCE", "PACKAGES", "SCRATCH"))
        args = parser.parse_args()
        sys.exit(qualify(*args.qualify))
    unittest.main()
