"""Frozen runtime preparation, not a privileged controller or execution API.

prepare() returns a JSON-serializable receipt. Retain its digest in protected
controller state; verify(receipt) requires that trusted receipt, never a receipt
read from the snapshot itself. No application, credentials or data are staged.
Source trees must be quiescent and controller-validated before preparation.
"""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess


class FrozenPythonRuntime:
    """Copy an installed framework and packages without changing their bytes.

    Loader overrides are a candidate binding only. Actual loaded-library native
    qualification remains mandatory, especially for hardened-runtime binaries.
    No methods execute the frozen interpreter or accept arbitrary root commands.
    """

    _MAGIC = {bytes.fromhex(s) for s in (
        "feedface", "cefaedfe", "feedfacf", "cffaedfe", "cafebabe",
        "bebafeca", "cafebabf", "bfbafeca")}

    def __init__(self, source_python, site_packages, target):
        self.source_python = Path(source_python).resolve(strict=True)
        self.packages = Path(site_packages)
        self.target = Path(target)
        if not self.target.is_absolute() or self.target.parent.resolve() != self.target.parent:
            raise ValueError("target must have a physical absolute parent")
        if self.packages.resolve(strict=True) != self.packages or not self.packages.is_dir():
            raise ValueError("packages must be a physical directory")
        self._layout()
        for source in (self.framework, self.packages):
            if self._inside(self.target, source) or self._inside(source, self.target):
                raise ValueError("source/target overlap")

    def _layout(self):
        frameworks = [p for p in self.source_python.parents if p.name == "Python.framework"]
        if len(frameworks) != 1:
            raise ValueError("interpreter is not in a physical Python.framework")
        self.framework = frameworks[0]
        rel = self.source_python.relative_to(self.framework)
        if rel.parts[:2] != ("Versions", "3.13") or not self.source_python.is_file():
            raise ValueError("requires installed Python 3.13 framework")
        self.python_relative = Path("Python.framework") / rel
        self.runtime_folder = Path("Python.framework")

    @staticmethod
    def _inside(path, root):
        return path == root or root in path.parents

    @staticmethod
    def _hash(path):
        h = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(block)
        return h.hexdigest()

    def _inventory(self, root):
        records = {}
        def visit(path):
            info = path.lstat()
            mode = stat.S_IMODE(info.st_mode)
            # Symlink permission bits do not grant access to their referent.
            # Validate confinement first; real entries still require safe modes.
            if not stat.S_ISLNK(info.st_mode) and mode & 0o7022:
                raise ValueError("unsafe special or writable source mode: " + str(path))
            key = str(path.relative_to(root))
            if stat.S_ISLNK(info.st_mode):
                link = os.readlink(str(path))
                resolved = path.resolve(strict=True)
                if os.path.isabs(link) or not self._inside(resolved, root):
                    raise ValueError("external or absolute alias: " + str(path))
                records[key] = {"kind": "link", "link": link}
            elif stat.S_ISREG(info.st_mode):
                if path.name == ".env" or path.name.startswith(".env.") or path.suffix in (".db", ".sqlite", ".sqlite3"):
                    raise ValueError("configuration/data is not runtime material: " + str(path))
                if info.st_nlink != 1:
                    raise ValueError("hard-linked source: " + str(path))
                records[key] = {"kind": "file", "mode": mode,
                                "sha256": self._hash(path), "bytes": info.st_size}
            elif stat.S_ISDIR(info.st_mode):
                records[key] = {"kind": "directory", "mode": mode}
                for child in sorted(path.iterdir()):
                    visit(child)
            else:
                raise ValueError("unsupported source entry: " + str(path))
        visit(root)
        return records

    @staticmethod
    def _otool(option, path):
        return subprocess.run(["/usr/bin/otool", option, str(path)],
                              env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                              check=True, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, timeout=30).stdout

    def _macho(self, path):
        with path.open("rb") as stream:
            return stream.read(4) in self._MAGIC

    def _dependencies(self, path):
        output = self._otool("-L", path)
        dependencies = []
        for line in output.splitlines():
            if not line.startswith((" ", "\t")):
                continue
            match = re.fullmatch(r"\s+(.+) \(compatibility version .+\)", line)
            if not match:
                raise ValueError("unsupported otool dependency output")
            dependencies.append(match.group(1))
        loads = self._otool("-l", path).splitlines()
        rpaths = []
        identities = set()
        for index, line in enumerate(loads):
            if line.strip() == "cmd LC_ID_DYLIB":
                if index + 2 >= len(loads):
                    raise ValueError("malformed LC_ID_DYLIB")
                match = re.fullmatch(r"\s*name (.+) \(offset \d+\)", loads[index + 2])
                if not match:
                    raise ValueError("malformed LC_ID_DYLIB name")
                identities.add(match.group(1))
            if line.strip() == "cmd LC_RPATH":
                if index + 2 >= len(loads):
                    raise ValueError("malformed LC_RPATH")
                match = re.fullmatch(r"\s*path (.+) \(offset \d+\)", loads[index + 2])
                if not match:
                    raise ValueError("malformed LC_RPATH path")
                rpaths.append(match.group(1))
        # -L includes a dylib's install identity, not just its load commands.
        return [name for name in dependencies if name not in identities], rpaths

    def _resolve(self, name, owner, rpaths, executable=None):
        def expand(value):
            for token, base in (("@loader_path", owner.parent),
                                ("@executable_path", (executable or self.source_python).parent)):
                if value == token:
                    return base
                if value.startswith(token + "/"):
                    return base / value[len(token) + 1:]
            if value.startswith("/"):
                return Path(value)
            raise ValueError("unsupported loader reference: " + value)
        if name.startswith("@rpath/"):
            candidates = {expand(p).joinpath(name[7:]).resolve(strict=True)
                          for p in rpaths if expand(p).joinpath(name[7:]).exists()}
            if len(candidates) != 1:
                raise ValueError("unresolved or ambiguous rpath: " + name)
            return candidates.pop()
        return expand(name).resolve(strict=True)

    @staticmethod
    def _system(name):
        return name.startswith(("/usr/lib/", "/System/Library/")) and ".." not in Path(name).parts

    def _check_input(self, relative, records):
        pass  # The framework profile pins its inventory in the resulting receipt.

    def _check_rpaths(self, relative, rpaths):
        pass  # Framework relocation uses overrides, unlike the standalone profile.

    def _check_link(self, relative, name, rpaths, frozen):
        pass  # Framework dependencies can be copied from outside the two roots.

    def prepare(self):
        """Return pinned entries, source provenance, dependency edges and launch spec.

        Failure removes only the target this invocation exclusively created.
        No copy is native-authority evidence. No executable probe is run here.
        """
        self.target.mkdir(mode=0o700)  # Exclusive: existing targets always fail.
        try:
            origins = {}
            queue = []
            for source, relative in ((self.framework, self.runtime_folder),
                                     (self.packages, Path("site-packages"))):
                before = self._inventory(source)
                self._check_input(relative, before)
                destination = self.target / relative
                shutil.copytree(str(source), str(destination), symlinks=True)
                if before != self._inventory(source) or before != self._inventory(destination):
                    raise ValueError("source changed during copy")
                for key, record in before.items():
                    origins[str(relative / key)] = str(source / key)
                    if record["kind"] == "file" and self._macho(source / key):
                        queue.append((source / key, relative / key))
            (self.target / "lib").mkdir(mode=0o700)
            mapped = {str(Path(value).resolve()): Path(key) for key, value in origins.items()}
            basenames = {}
            edges = []
            visited = set()
            while queue:
                source, relative = queue.pop()
                if source in visited:
                    continue
                visited.add(source)
                dependencies, rpaths = self._dependencies(source)
                self._check_rpaths(relative, rpaths)
                for name in dependencies:
                    if self._system(name):
                        edges.append([str(relative), name, "system"])
                        continue
                    resolved = self._resolve(name, source, rpaths)
                    if name.startswith("@rpath/") and not any(
                            self._inside(source, root) for root in (self.framework, self.packages)):
                        raise ValueError("external rpath chain relocation is unsupported")
                    digest = self._hash(resolved)
                    install_basename = Path(name).name
                    for basename in {resolved.name, install_basename}:
                        if basename in basenames and basenames[basename] != digest:
                            raise ValueError("colliding library basename: " + basename)
                        basenames[basename] = digest
                    frozen = mapped.get(str(resolved))
                    self._check_link(relative, name, rpaths, frozen)
                    if frozen is None:
                        if name.startswith("@"):
                            raise ValueError("external relative linkage cannot be relocated safely")
                        if not self._macho(resolved):
                            raise ValueError("non Mach-O dependency")
                        # Validate a single external real file, not its containing tree.
                        info = resolved.stat()
                        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) & 0o7022:
                            raise ValueError("unsafe external library")
                        # dyld searches the requested install-name basename, not
                        # necessarily the versioned physical file's basename.
                        frozen = Path("lib") / install_basename
                        destination = self.target / frozen
                        if destination.exists() and self._hash(destination) != self._hash(resolved):
                            raise ValueError("colliding library basename: " + resolved.name)
                        shutil.copy2(str(resolved), str(destination))
                        if self._hash(destination) != self._hash(resolved):
                            raise ValueError("library changed during copy")
                        mapped[str(resolved)] = frozen
                        origins[str(frozen)] = str(resolved)
                        queue.append((resolved, frozen))
                    elif frozen.parent == Path("lib") and frozen.name != install_basename:
                        raise ValueError("multiple external install basenames are unsupported")
                    elif name.startswith("@loader_path/"):
                        actual = (self.target / relative).parent / name[len("@loader_path/"):]
                        if actual.resolve() != (self.target / frozen).resolve():
                            raise ValueError("relocation changes loader_path")
                    elif name.startswith("@executable_path/"):
                        actual = (self.target / self.python_relative).parent / name[len("@executable_path/"):]
                        if actual.resolve() != (self.target / frozen).resolve():
                            raise ValueError("relocation changes executable_path")
                    edges.append([str(relative), name, str(frozen)])
            receipt = {"entries": self._inventory(self.target), "origins": origins,
                       "dependencies": edges, "launch": self.description(),
                       "native_authority": False, "loaded_libraries_qualified": False}
            self.verify(receipt)
            return receipt
        except BaseException:
            shutil.rmtree(str(self.target))
            raise

    def description(self):
        """Fresh env, never merged with os.environ; -S disables .pth execution.

        Caller supplies reviewed application bootstrap separately. This does not
        process site-packages .pth files and does not promise their compatibility.
        """
        return {"argv": [str(self.target / self.python_relative), "-B", "-s", "-S"],
                "env": {"PATH": "/usr/bin:/bin", "LC_ALL": "C",
                        "PYTHONHOME": str(self.target / "Python.framework/Versions/3.13"),
                        "PYTHONPATH": str(self.target / "site-packages"),
                        "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1",
                        "DYLD_FRAMEWORK_PATH": str(self.target),
                        "DYLD_LIBRARY_PATH": str(self.target / "lib")}}

    def verify(self, receipt):
        """Check exact contents/modes/links against a controller-trusted receipt."""
        if self._inventory(self.target) != receipt["entries"]:
            raise ValueError("snapshot tampered")
        if self.description() != receipt["launch"]:
            raise ValueError("snapshot launch mismatch")
        return True


class RelocatablePythonRuntime(FrozenPythonRuntime):
    """Opt-in only: a pinned standalone distribution and unchanged venv packages.

    No framework fallback, external library copies, site hooks or loader overrides.
    The pins come from the reviewed inventory, not from the runtime under test.
    """

    def __init__(self, source_python, site_packages, target, *, distribution_sha256, packages_sha256):
        self.pins = {"runtime": distribution_sha256, "site-packages": packages_sha256}
        if any(not isinstance(v, str) or not re.fullmatch("[a-f0-9]{64}", v) for v in self.pins.values()):
            raise ValueError("both reviewed tree digests are required")
        super().__init__(source_python, site_packages, target)
        if Path(source_python) != self.source_python:
            raise ValueError("standalone launcher must be physical")

    def _layout(self):
        self.framework = self.source_python.parents[1]
        self.runtime_folder = Path("runtime")
        self.python_relative = self.runtime_folder / "bin/python3.13"
        if (self.source_python != self.framework / "bin/python3.13"
                or not self._macho(self.source_python) or not os.access(self.source_python, os.X_OK)
                or not (self.framework / "lib/python3.13/os.py").is_file()
                or self._inside(self.packages, self.framework) or self._inside(self.framework, self.packages)):
            raise ValueError("independent standalone CPython 3.13 distribution required")

    def _check_input(self, relative, records):
        encoded = json.dumps(records, sort_keys=True, separators=(",", ":")).encode()
        if hashlib.sha256(encoded).hexdigest() != self.pins[str(relative)]:
            raise ValueError("unreviewed runtime input: " + str(relative))

    def _check_rpaths(self, relative, rpaths):
        for path in rpaths:
            if not path.startswith(("@loader_path/", "@executable_path/")):
                raise ValueError("unbound standalone rpath")
            relocated = self._resolve(path, self.target / relative, [], self.target / self.python_relative)
            if not self._inside(relocated, self.target) or not relocated.is_dir():
                raise ValueError("unbound standalone rpath")

    def _check_link(self, relative, name, rpaths, frozen):
        if frozen is None or not name.startswith(("@rpath/", "@loader_path/", "@executable_path/")):
            raise ValueError("standalone dependency outside frozen layout: " + name)
        relocated = self._resolve(name, self.target / relative, rpaths, self.target / self.python_relative)
        if relocated != self.target / frozen or not self._macho(relocated):
            raise ValueError("standalone dependency relocation mismatch")

    def description(self):
        # Isolated mode omits CWD and ignores inherited Python configuration.
        bootstrap = "import sys; sys.path.append(%r)\n" % str(self.target / "site-packages")
        return {"argv": [str(self.target / self.python_relative), "-I", "-S", "-B"],
                "bootstrap": bootstrap, "env": {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}}
