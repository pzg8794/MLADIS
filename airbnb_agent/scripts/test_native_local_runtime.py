"""Fixture suite; explicit --qualify SOURCE PACKAGES SCRATCH enables real copy."""

import ast
import argparse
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

from native_local_runtime import FrozenPythonRuntime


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
dyld = ctypes.CDLL(None)
dyld._dyld_image_count.restype = ctypes.c_uint32
dyld._dyld_get_image_name.argtypes = [ctypes.c_uint32]
dyld._dyld_get_image_name.restype = ctypes.c_char_p
images = [os.fsdecode(dyld._dyld_get_image_name(i))
          for i in range(dyld._dyld_image_count())]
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
