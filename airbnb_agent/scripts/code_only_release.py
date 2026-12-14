"""Code-only controller for the existing MLADIS release and launcher entrypoints."""

import argparse
import io
import ipaddress
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess
import sys
import tarfile
import tempfile

from code_only_transaction import (
    AGENT_GUIDANCE_PATHS, AGENT_GUIDANCE_PROFILES, RATINGS_PROFILES, RATINGS_RUNTIME_PATHS,
    ratings_inputs, validate_ratings_profile,
    FRONTEND_PROFILES, LOGIN_PROFILES,
    ReleaseError, changeable, digest, encoded, validate_agent_guidance_profile, validate_login_profile,
)

TAG = r"(?:release|hotfix|rollback)/[A-Za-z0-9][A-Za-z0-9._-]*"
SHA = r"[0-9a-f]{40}"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])


def resolve_tag(root, tag):
    if not re.fullmatch(TAG, tag):
        raise ReleaseError("invalid release tag")
    ref = "refs/tags/" + tag
    tagged = git(root, "rev-parse", "--verify", ref).decode().strip()
    sha = git(root, "rev-parse", "--verify", ref + "^{commit}").decode().strip()
    remote = {name: value for value, name in
              map(str.split, git(root, "ls-remote", "--exit-code", "origin", ref, ref + "^{}").decode().splitlines())}
    if remote.get(ref) != tagged or remote.get(ref + "^{}", remote.get(ref)) != sha:
        raise ReleaseError("release tag on origin does not match the local tag object and commit")
    return sha


def manifest(root, release, tag, rollback_tag):
    names = git(root, "ls-tree", "-r", "--name-only", release, "docs/releases").decode().splitlines()
    matches = []
    for name in names:
        data = git(root, "show", f"{release}:{name}").decode().splitlines()
        if f"Release tag: `{tag}`" in data:
            matches.append(data)
    if len(matches) != 1:
        raise ReleaseError("exactly one committed release manifest must identify the deployment tag")
    lines = matches[0]
    required = {
        f"Rollback tag: `{rollback_tag}`", "Release mode: `code-only`",
    }
    if not required <= set(lines) or not {
        f"Deployment commit: `{tag}^{{commit}}`", f"Deployment commit: `{release}`",
    } & set(lines):
        raise ReleaseError("manifest does not attest this code-only release and rollback")
    found = [m[1] for line in lines if (m := re.fullmatch(r"Reviewed app commit: `(" + SHA + r")`", line))]
    if len(found) != 1:
        raise ReleaseError("manifest must identify exactly one reviewed application commit")
    return found[0]


def read_app(root, revision):
    files = {}
    raw = git(root, "-c", "tar.umask=0022", "archive", "--format=tar", revision, "airbnb_agent")
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as stream:
        for member in stream:
            if member.isdir():
                continue
            full_name = member.name
            if (not member.isfile() or not full_name.startswith("airbnb_agent/")
                    or ".." in Path(full_name).parts or full_name in files):
                raise ReleaseError("release archive contains an unsupported path")
            files[full_name] = (stream.extractfile(member).read(), stat.S_IMODE(member.mode))
    return files


def build_plan(root, base_tag, target_tag):
    if base_tag == target_tag:
        raise ReleaseError("release and rollback tags must differ")
    base, target = (resolve_tag(root, tag) for tag in (base_tag, target_tag))
    reviewed = manifest(root, target, target_tag, base_tag)
    if git(root, "rev-parse", "--verify", reviewed + "^{commit}").decode().strip() != reviewed:
        raise ReleaseError("reviewed application commit is not available")
    def inputs(left, right):
        names = git(root, "diff", "--name-only", "--no-renames", "-z", left, right).decode().split("\0")
        return sorted(name for name in names if name and not name.startswith("docs/"))

    unexpected = inputs(reviewed, target)
    if unexpected:
        raise ReleaseError(f"incompatible release input: {unexpected[0]}")
    changes = inputs(base, target)
    frontend = next((name for name, spec in FRONTEND_PROFILES.items() if spec[:2] == (base, reviewed)), None)
    login = next((name for name, spec in LOGIN_PROFILES.items() if spec[:2] == (base, reviewed)), None)
    agent = next((name for name, spec in AGENT_GUIDANCE_PROFILES.items() if spec[1] == reviewed), None)
    ratings = next((name for name, spec in RATINGS_PROFILES.items() if spec[0] == reviewed), None)
    profile = ratings or agent or login or frontend
    if ratings:
        manifest_delta = git(root, "diff", "--name-status", "--no-renames", "-z", reviewed, target).decode().split("\0")
        if (git(root, "rev-list", "--parents", "-n", "1", target).decode().split() != [target, reviewed]
                or len(manifest_delta) != 3 or manifest_delta[0] != "A"
                or not re.fullmatch(r"docs/releases/[A-Za-z0-9._-]+\.md", manifest_delta[1])
                or f"Release tag: `{target_tag}`" not in git(root, "show", f"{target}:{manifest_delta[1]}").decode().splitlines()
                or set(changes) != ratings_inputs(ratings)):
            raise ReleaseError("guest ratings requires the exact reviewed change and a manifest-only child")
    elif agent:
        expected_base, _, expected_tag, _ = AGENT_GUIDANCE_PROFILES[agent]
        agent_paths = sorted("airbnb_agent/" + name for name in AGENT_GUIDANCE_PATHS)
        if (base, base_tag) != (expected_base, expected_tag) or changes != agent_paths:
            raise ReleaseError("agent guidance release is not the exact reviewed change and rollback")
    elif login:
        login_paths = sorted("airbnb_agent/" + name for name in LOGIN_PROFILES[login][2]["base"])
        if changes != login_paths:
            raise ReleaseError("login release is not the exact reviewed change")
    elif frontend:
        _, _, source, bundle, _ = FRONTEND_PROFILES[frontend]
        if changes != sorted((source, "airbnb_agent/" + bundle)):
            raise ReleaseError("frontend release is not the exact reviewed change")
    else:
        for change in changes:
            if not (change.startswith("airbnb_agent/") and changeable(change[len("airbnb_agent/"):])):
                raise ReleaseError(f"incompatible release input: {change}")
    first, last = (read_app(root, revision) for revision in (base, target))
    if read_app(root, reviewed) != last:
        raise ReleaseError("packaged application differs from the reviewed commit")
    changed = sorted(name for name in first.keys() | last.keys() if first.get(name) != last.get(name))
    if ratings:
        if set(changed) != {"airbnb_agent/" + name for name in RATINGS_RUNTIME_PATHS}:
            raise ReleaseError("guest ratings release must replace exactly two Python files and both bundles")
    elif agent:
        if changed != agent_paths:
            raise ReleaseError("agent guidance release must replace only the two reviewed Python files")
    elif login:
        if changed != login_paths:
            raise ReleaseError("login release must replace only the reviewed template and contract test")
    elif frontend:
        if changed != ["airbnb_agent/" + bundle]:
            raise ReleaseError("frontend release must replace only the reviewed bundle")
    elif not changed or any(name not in last or not changeable(name[len("airbnb_agent/"):]) for name in changed):
        raise ReleaseError("release must add or replace reviewed booking Python files only")

    def snapshot(files):
        return {name[len("airbnb_agent/"):]: [digest(data), mode] for name, (data, mode) in files.items()}

    plan = {
        "base_sha": base, "target_sha": target, "reviewed_sha": reviewed,
        "base_tag": base_tag, "target_tag": target_tag,
        **({"profile": profile} if profile else {}),
        "base": snapshot(first), "target": snapshot(last),
        "delta": {n[len("airbnb_agent/"):]: [encoded(first[n][0]) if n in first else None, encoded(last[n][0])]
                  for n in changed},
    }
    if ratings:
        validate_ratings_profile(plan)
    elif agent:
        validate_agent_guidance_profile(plan)
    elif login:
        validate_login_profile(plan)
    return plan


def require_checkout(target):
    if git(ROOT, "status", "--porcelain", "--untracked-files=all"):
        raise ReleaseError("release tooling checkout is not clean")
    # The tooling and application are separate revisions; neither is inferred from a branch name.
    expected = os.environ.get("MLADIS_CODE_ONLY_TOOLING_SHA", "")
    if not re.fullmatch(SHA, expected) or git(ROOT, "rev-parse", "HEAD").decode().strip() != expected:
        raise ReleaseError("exact reviewed tooling HEAD is required")
    if os.environ.get("MLADIS_CODE_ONLY_RELEASE_SHA") != target:
        raise ReleaseError("exact approved release commit is required")


def vm_destination(known_hosts):
    mode = os.environ.get("MLADIS_CODE_ONLY_VM_DESTINATION", "gcloud")
    if mode == "pinned-ssh":
        address = str(ipaddress.IPv4Address(os.environ.get("MLADIS_CODE_ONLY_VM_IPV4", "")))
        fingerprint = os.environ.get("MLADIS_CODE_ONLY_VM_HOST_FINGERPRINT", "")
        if not re.fullmatch(r"SHA256:[A-Za-z0-9+/]{43}", fingerprint):
            raise ReleaseError("explicit reviewed SSH host fingerprint is required")
        result = subprocess.check_output(
            ["/usr/bin/ssh-keygen", "-F", address, "-f", str(known_hosts)], text=True,
        )
        rows = [line for line in result.splitlines() if line and not line.startswith("#")]
        if len(rows) != 1 or rows[0].startswith("@"):
            raise ReleaseError("pinned SSH requires exactly one direct host key in the trusted file")
        readback = subprocess.check_output(
            ["/usr/bin/ssh-keygen", "-l", "-E", "sha256", "-f", "-"], input=rows[0] + "\n", text=True,
        ).split()
        if len(readback) < 2 or readback[1] != fingerprint:
            raise ReleaseError("existing SSH host key does not match the reviewed fingerprint")
        return address
    if mode != "gcloud" or any(os.environ.get(name) for name in (
        "MLADIS_CODE_ONLY_VM_IPV4", "MLADIS_CODE_ONLY_VM_HOST_FINGERPRINT",
    )):
        raise ReleaseError("select gcloud or explicit pinned-ssh; no implicit fallback")
    # Read-only cloud lookup; gcloud compute ssh/scp may provision keys.
    address = subprocess.check_output([
        "gcloud", "compute", "instances", "describe", os.getenv("MLADIS_GCE_INSTANCE", "mladis-test-1"),
        "--project", os.getenv("MLADIS_GCP_PROJECT_ID", "mledis"),
        "--zone", os.getenv("MLADIS_GCE_ZONE", "us-central1-a"),
        "--format=value(networkInterfaces[0].accessConfigs[0].natIP)", "--quiet",
    ], text=True).strip()
    return str(ipaddress.IPv4Address(address))


def invoke_vm(action, plan):
    app = os.getenv("MLADIS_REMOTE_APP_DIR", "/home/pitergarcia/airbnb_agent")
    service = os.getenv("MLADIS_REMOTE_SERVICE", "mladis")
    user = os.getenv("MLADIS_CODE_ONLY_SSH_USER", "")
    key = Path(os.environ.get("MLADIS_CODE_ONLY_SSH_KEY", ""))
    known_hosts = Path(os.environ.get("MLADIS_CODE_ONLY_KNOWN_HOSTS", ""))
    if (not re.fullmatch(r"[a-z_][a-z0-9_-]*", user) or not key.is_absolute() or not key.is_file()
            or not known_hosts.is_absolute() or not known_hosts.is_file()
            or not re.fullmatch(r"/[A-Za-z0-9_./-]+/airbnb_agent", app) or ".." in Path(app).parts
            or not re.fullmatch(r"[A-Za-z0-9_-]+", service)):
        raise ReleaseError("existing SSH identity, trusted host file and runtime scope are required")
    external_ip = vm_destination(known_hosts)
    # Do not accept other entries in the original known_hosts file in pinned mode.
    if os.environ.get("MLADIS_CODE_ONLY_VM_DESTINATION") == "pinned-ssh":
        pin = os.environ["MLADIS_CODE_ONLY_VM_HOST_FINGERPRINT"]
        rows = subprocess.check_output(
            ["/usr/bin/ssh-keygen", "-F", external_ip, "-f", str(known_hosts)], text=True,
        )
        pinned = [row for row in rows.splitlines() if row and not row.startswith("#")]
        if len(pinned) != 1:
            raise ReleaseError("trusted host file changed before connection")
        with tempfile.TemporaryDirectory(prefix="mladis-pinned-host-") as directory:
            snapshot = Path(directory) / "known_hosts"
            snapshot.write_text(pinned[0] + "\n")
            snapshot.chmod(0o600)
            if vm_destination(snapshot) != external_ip or pin != os.environ["MLADIS_CODE_ONLY_VM_HOST_FINGERPRINT"]:
                raise ReleaseError("trusted host identity changed before connection")
            return run_vm_ssh(action, plan, app, service, user, key, snapshot, external_ip)
    return run_vm_ssh(action, plan, app, service, user, key, known_hosts, external_ip)


def run_vm_ssh(action, plan, app, service, user, key, known_hosts, external_ip):
    # Send audited source plus the plan over stdin, without a remote tooling install.
    request = {"action": action, "plan": plan, "app": app, "service": service,
               "health": os.getenv("MLADIS_CODE_ONLY_VM_HEALTH", ""),
               "backup_receipt": os.environ.get("MLADIS_CODE_ONLY_BACKUP_RECEIPT", "")}
    modules = {name: (HERE / (name + ".py")).read_text() for name in
               ("code_only_transaction", "code_only_runtime")}
    bootstrap = (
        "import sys, types\n"
        + "sources = " + repr(modules) + "\n"
        + "for name, source in sources.items():\n"
          "    module = types.ModuleType(name)\n"
          "    sys.modules[name] = module\n"
          "    exec(compile(source, name, 'exec'), module.__dict__)\n"
        + "module.vm_request(" + repr(request) + ")\n"
    )
    python = shlex.quote(app + "/.venv/bin/python")
    subprocess.run([
        "/usr/bin/ssh", "-F", "/dev/null", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
        "-o", "UpdateHostKeys=no", "-o", "GlobalKnownHostsFile=/dev/null", "-o", "ClearAllForwardings=yes",
        "-o", f"UserKnownHostsFile={known_hosts}", "-o", "IdentitiesOnly=yes", "-i", str(key),
        f"{user}@{external_ip}", f"{python} -IB -",
    ], input=bootstrap, text=True, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("vm", "local"))
    parser.add_argument("action", choices=("forward", "rollback", "recover"))
    args = parser.parse_args()
    if os.environ.get("MLADIS_CODE_ONLY_AUTHORIZED") != "1":
        raise ReleaseError("explicit authorization is required; no runtime was contacted")
    for setting in ("MLADIS_DEPLOY_PRUNE", "MLADIS_RELOAD_CADDY", "MLADIS_FORCE_INSTALL",
                    "MLADIS_FORCE_NPM_INSTALL", "MLADIS_COLLECTSTATIC"):
        if os.environ.get(setting, "0") not in {"", "0"}:
            raise ReleaseError(f"{setting} is incompatible with a code-only release")
    plan = build_plan(ROOT, os.environ.get("MLADIS_ROLLBACK_TAG", ""), os.environ.get("MLADIS_RELEASE_TAG", ""))
    require_checkout(plan["target_sha"])
    if args.role == "vm":
        invoke_vm(args.action, plan)
    else:
        from code_only_runtime import local_request
        local_request(args.action, plan)


if __name__ == "__main__":
    try:
        main()
    except (ReleaseError, OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(f"Code-only release stopped: {error}")
