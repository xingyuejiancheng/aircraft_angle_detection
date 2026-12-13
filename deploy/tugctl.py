"""Install and operate a verified local aircraft-tug release on Linux."""

import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import time

PROJECT = Path(__file__).resolve().parent.parent
ARTIFACTS = PROJECT / "deploy" / "artifacts"
DEFAULT_CONFIG = PROJECT / "ros_ws/src/tug_perception/config/perception.yaml"
VERSION = (PROJECT / "VERSION").read_text().strip()
ARCHITECTURES = {"x86_64": "amd64", "aarch64": "arm64"}
IMAGE_REPOSITORIES = {"runtime": "aircraft-tug-perception", "gazebo": "aircraft-tug-gazebo"}
IMAGE_NAMES = {role: f"{repository}-{ARCHITECTURES.get(platform.machine())}-{VERSION}.oci.tar"
               for role, repository in IMAGE_REPOSITORIES.items()}


def xdg(variable, fallback):
    return Path(os.environ.get(variable, Path.home() / fallback)) / "aircraft-tug"


def atomic_json(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as stream:
        json.dump(content, stream, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
        temporary = Path(stream.name)
    temporary.replace(path)


def read_json(path, default=None):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return default


def execute(command, **options):
    return subprocess.run([str(arg) for arg in command], check=True, **options)


def process_identity(pid):
    try:
        tail = (Path("/proc") / str(pid) / "stat").read_text().rsplit(") ", 1)[1].split()
    except (FileNotFoundError, ProcessLookupError):
        return None
    return None if tail[0] == "Z" else int(tail[19])


def read_checksums(path):
    checksums = {}
    for line in path.read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError(f"Invalid checksum in {path}")
        checksums[name.lstrip("*")] = digest
    return checksums


class Deployment:
    def __init__(self):
        self.data = xdg("XDG_DATA_HOME", ".local/share")
        self.state = xdg("XDG_STATE_HOME", ".local/state")
        self.config = xdg("XDG_CONFIG_HOME", ".config")
        self.releases = self.data / "releases"
        self.record = self.state / "service.json"
        run_base = Path(os.environ.get("XDG_RUNTIME_DIR", "/dev/shm"))
        instance = hashlib.sha256(os.fsencode(self.state)).hexdigest()[:12]
        self.health = run_base / f"aircraft-tug-{os.getuid()}-{instance}"
        self.log = self.state / "service.log"
        self.bwrap = shutil.which("bwrap")
        self.umoci = shutil.which("umoci") or self.data / "tools/usr/bin/umoci"

    @contextmanager
    def locked(self):
        self.state.mkdir(mode=0o700, parents=True, exist_ok=True)
        with (self.state / "operation.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def require_runner(self):
        if not self.bwrap:
            raise RuntimeError("bubblewrap is required (Ubuntu package: bubblewrap)")
        execute([self.bwrap, "--unshare-user", "--uid", "0", "--gid", "0",
                 "--unshare-net", "--ro-bind", "/", "/", "--proc", "/proc",
                 "--", "/usr/bin/true"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    def install_tools(self):
        self.require_runner()
        if Path(self.umoci).is_file():
            print(self.umoci)
            return
        self.data.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="tools-", dir=self.data) as work:
            execute(["apt-get", "download", "umoci"], cwd=work)
            (deb,) = Path(work).glob("umoci_*.deb")
            stage = Path(work) / "extracted"
            execute(["dpkg-deb", "-x", deb, stage])
            execute([stage / "usr/bin/umoci", "--version"], stdout=subprocess.DEVNULL)
            stage.rename(self.data / "tools")
        print(self.umoci)

    def catalog(self, profile):
        return self.data / f"{profile}.json"

    def resolve(self, profile):
        catalog = read_json(self.catalog(profile))
        if not catalog:
            raise RuntimeError(f"{profile} is not installed. Run ./tugctl install --profile {profile}.")
        release = self.releases / catalog["active"]
        if not (release / "bundle/rootfs/tug_entrypoint.sh").is_file():
            raise RuntimeError(f"Incomplete release: {release}")
        return release, read_json(release / "release.json")

    def install(self, profile, image, checksum_file):
        self.require_runner()
        if not Path(self.umoci).is_file():
            raise RuntimeError("umoci is required. Run ./tugctl install-tools.")
        if not image.is_file():
            raise RuntimeError(f"Missing release image: {image}")
        digest = read_checksums(checksum_file).get(image.name)
        with image.open("rb") as stream:
            if not digest or hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Image checksum mismatch: {image.name}")
        self.releases.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="install-", dir=self.releases) as work:
            stage = Path(work)
            layout = stage / "oci"
            layout.mkdir()
            with tarfile.open(image) as archive:
                # An OCI archive contains data files only. umoci applies the layers.
                for member in archive.getmembers():
                    if not member.isfile() or not re.fullmatch(
                        r"(?:index\.json|oci-layout|blobs/sha256/[0-9a-f]{64})", member.name
                    ):
                        raise ValueError(f"Unexpected archive member: {member.name}")
                archive.extractall(layout, filter="data")
            (manifest,) = read_json(layout / "index.json")["manifests"]
            tag = manifest["annotations"]["org.opencontainers.image.ref.name"]
            image_prefix = IMAGE_REPOSITORIES[profile] + ":"
            if not tag.startswith(image_prefix):
                raise ValueError(f"Image {tag} does not match the {profile} profile")
            expected = {"os": "linux", "architecture": ARCHITECTURES.get(platform.machine())}
            if manifest["platform"] != expected:
                raise ValueError(f"Image platform {manifest['platform']} does not match this host")
            revision = manifest["digest"].removeprefix("sha256:")
            if not re.fullmatch(r"[0-9a-f]{64}", revision):
                raise ValueError("Invalid OCI manifest digest")
            release = self.releases / revision
            if not release.is_dir():
                execute([self.umoci, "unpack", "--rootless", "--image", f"{layout}:{tag}",
                         stage / "bundle"])
                root = stage / "bundle/rootfs"
                if not (root / "tug_entrypoint.sh").is_file():
                    raise ValueError("Missing tug entrypoint")
                metadata = {"tag": tag, "image": manifest["digest"], "archive_sha256": digest,
                            "platform": expected, "profile": profile}
                atomic_json(stage / "release.json", metadata)
                target = stage / "ready"
                target.mkdir()
                for name in ("bundle", "release.json"):
                    (stage / name).rename(target / name)
                target.rename(release)
        current = read_json(self.catalog(profile), {})
        if current.get("active") != revision:
            atomic_json(self.catalog(profile), {"active": revision,
                                                "previous": current.get("active")})
        self.config.mkdir(mode=0o700, parents=True, exist_ok=True)
        if not (self.config / "perception.yaml").exists():
            shutil.copyfile(DEFAULT_CONFIG, self.config / "perception.yaml")
        print(json.dumps(read_json(release / "release.json"), ensure_ascii=False))

    def sandbox(self, root, args, *, mode="cpu", config=None, health=None):
        if not self.bwrap:
            raise RuntimeError("bubblewrap is required")
        command = [self.bwrap, "--unshare-user", "--uid", "0", "--gid", "0",
                   "--unshare-pid", "--unshare-uts", "--unshare-ipc", "--cap-drop", "ALL",
                   "--ro-bind", root, "/", "--dev", "/dev", "--proc", "/proc",
                   "--tmpfs", "/dev/shm", "--tmpfs", "/tmp", "--chdir", "/",
                   "--clearenv", "--setenv", "PATH", "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
                   "--setenv", "HOME", "/tmp", "--setenv", "ROS_LOG_DIR", "/tmp/ros-log",
                   "--setenv", "ROS_DOMAIN_ID", os.environ.get("ROS_DOMAIN_ID", "0"),
                   "--setenv", "PYTHONUNBUFFERED", "1"]
        if mode != "lidar":
            command += ["--unshare-net", "--setenv", "ROS_AUTOMATIC_DISCOVERY_RANGE", "LOCALHOST"]
        if mode == "lidar":
            command += ["--setenv", "FASTDDS_BUILTIN_TRANSPORTS", "UDPv4",
                        "--setenv", "ROS_AUTOMATIC_DISCOVERY_RANGE",
                        os.environ.get("TUG_ROS_DISCOVERY_RANGE", "LOCALHOST"),
                        "--setenv", "ROS_STATIC_PEERS",
                        os.environ.get("TUG_ROS_STATIC_PEERS", "")]
        if mode == "gazebo":
            command += ["--setenv", "LIBGL_ALWAYS_SOFTWARE", "1",
                        "--setenv", "EGL_PLATFORM", "surfaceless"]
        if config:
            command += ["--ro-bind", config, "/tmp/perception.yaml"]
        if health:
            command += ["--bind", health, "/tmp/tug-health"]
        return [str(arg) for arg in (*command, "--", "/tug_entrypoint.sh", *args)]

    def run_command(self, mode, config=None):
        profile = "gazebo" if mode == "gazebo" else "runtime"
        release, metadata = self.resolve(profile)
        root = release / "bundle/rootfs"
        if mode == "lidar":
            config = (config or self.config / "perception.yaml").resolve(strict=True)
        self.health.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.health.is_symlink() or self.health.stat().st_uid != os.getuid():
            raise RuntimeError(f"Unsafe health directory: {self.health}")
        (self.health / "status.json").unlink(missing_ok=True)
        args = ["ros2", "launch", "tug_perception", "managed.launch.py", f"mode:={mode}",
                "status_path:=/tmp/tug-health/status.json"]
        if config:
            args.append("config:=/tmp/perception.yaml")
        return self.sandbox(root, args, mode=mode, config=config, health=self.health), metadata

    def verify(self, suite):
        profile = "gazebo" if suite == "gazebo" else "runtime"
        release, _ = self.resolve(profile)
        if suite == "gazebo":
            args = ["ros2", "launch", "tug_perception", "gazebo.launch.py", "verify:=true"]
        else:
            args = ["ros2", "launch", "tug_perception", "simulation.launch.py", f"suite:={suite}"]
        execute(self.sandbox(release / "bundle/rootfs", args, mode=profile), timeout=70)

    def live_service(self):
        record = read_json(self.record)
        if record and record["start_time"] == process_identity(record["pid"]):
            return record
        return None

    def spawn(self, mode, config, **options):
        if self.live_service():
            raise RuntimeError("A service is already running. Use restart to change it.")
        command, metadata = self.run_command(mode, config)
        process = subprocess.Popen(command, start_new_session=True, **options)
        birth = process_identity(process.pid)
        if birth is None:
            raise RuntimeError(f"Service exited during startup. Check {self.log}.")
        atomic_json(self.record, {"pid": process.pid, "start_time": birth, "mode": mode,
                                  "image": metadata["image"]})
        return process

    def foreground(self, mode, config):
        with self.locked():
            process = self.spawn(mode, config)

        def forward(level, _):
            if process.poll() is None:
                try:
                    os.killpg(process.pid, level)
                except ProcessLookupError:
                    pass

        previous = {level: signal.signal(level, forward)
                    for level in (signal.SIGINT, signal.SIGTERM)}
        try:
            return process.wait()
        finally:
            for level, handler in previous.items():
                signal.signal(level, handler)
            with self.locked():
                record = read_json(self.record)
                if record and record["pid"] == process.pid:
                    self.record.unlink(missing_ok=True)
                    (self.health / "status.json").unlink(missing_ok=True)

    def start(self, mode, config):
        if self.log.exists() and self.log.stat().st_size > 4_000_000:
            self.log.replace(self.log.with_suffix(".previous.log"))
        with self.log.open("a") as log:
            process = self.spawn(mode, config, stdout=log, stderr=log)
        deadline = time.monotonic() + (45 if mode == "gazebo" else 12)
        while time.monotonic() < deadline and process.poll() is None:
            health = self.read_health()
            if health and (health["state"] == "VALID" or
                           mode == "lidar" and health["state"] == "WAITING"):
                self.status()
                return
            time.sleep(0.15)
        self.stop()
        raise RuntimeError(f"Service readiness timeout or launch failure. Check {self.log}.")

    def stop(self):
        record = self.live_service()
        if record:
            pid = record["pid"]
            for level, delay in ((signal.SIGINT, 5), (signal.SIGTERM, 2), (signal.SIGKILL, 2)):
                if process_identity(pid) != record["start_time"]:
                    break
                try:
                    os.killpg(pid, level)
                except ProcessLookupError:
                    break
                deadline = time.monotonic() + delay
                while time.monotonic() < deadline and process_identity(pid) == record["start_time"]:
                    time.sleep(0.1)
            if process_identity(pid) == record["start_time"]:
                raise RuntimeError(f"Could not stop process {pid}")
        self.record.unlink(missing_ok=True)
        (self.health / "status.json").unlink(missing_ok=True)

    def read_health(self):
        health_file = self.health / "status.json"
        health = read_json(health_file)
        if not health or time.time() - health.get("wall_time", 0) > 2:
            return None
        return health

    def status(self):
        record = self.live_service()
        health = self.read_health() if record else None
        print(json.dumps({"running": bool(record), "ready": bool(health and health["state"] == "VALID"),
                          "service": record, "health": health, "log": str(self.log)},
                         indent=2, ensure_ascii=False))
        return bool(record and health)

    def rollback(self, profile):
        record = self.live_service()
        if record and ("gazebo" if record["mode"] == "gazebo" else "runtime") == profile:
            raise RuntimeError("Stop the active service before rolling back.")
        path = self.catalog(profile)
        current = read_json(path)
        if not current or not current.get("previous"):
            raise RuntimeError(f"No previous {profile} release is installed.")
        atomic_json(path, {"active": current["previous"], "previous": current["active"]})
        print(json.dumps(self.resolve(profile)[1]))

    def doctor(self):
        self.require_runner()
        releases = {}
        for name in IMAGE_NAMES:
            if self.catalog(name).is_file():
                releases[name] = self.resolve(name)[1]
        print(json.dumps({"host": platform.platform(), "runner": self.bwrap,
                          "umoci": str(self.umoci) if Path(self.umoci).is_file() else None,
                          "releases": releases, "config_dir": str(self.config),
                          "state_dir": str(self.state)}, indent=2, ensure_ascii=False))


def parse():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("install-tools", "doctor", "status", "stop", "logs"):
        sub.add_parser(name)
    install = sub.add_parser("install")
    install.add_argument("--profile", choices=IMAGE_NAMES, default="runtime")
    install.add_argument("--image", type=Path)
    install.add_argument("--checksums", type=Path)
    verify = sub.add_parser("verify")
    verify.add_argument("--suite", choices=("dynamic", "stress", "gazebo"), default="dynamic")
    rollback = sub.add_parser("rollback")
    rollback.add_argument("--profile", choices=IMAGE_NAMES, default="runtime")
    for name in ("run", "start", "restart"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--mode", choices=("cpu", "gazebo", "lidar"), default="cpu")
        cmd.add_argument("--config", type=Path)
    return parser.parse_args()


def main():
    args = parse()
    deployment = Deployment()
    try:
        if args.command == "doctor":
            deployment.doctor()
        elif args.command == "status":
            return 0 if deployment.status() else 1
        elif args.command == "logs":
            execute(["tail", "-n", "100", "-f", deployment.log])
        elif args.command == "verify":
            deployment.verify(args.suite)
        elif args.command == "run":
            return deployment.foreground(args.mode, args.config)
        else:
            with deployment.locked():
                if args.command == "install":
                    image = args.image or ARTIFACTS / IMAGE_NAMES[args.profile]
                    checksums = args.checksums or image.parent / "SHA256SUMS"
                    deployment.install(args.profile, image, checksums)
                elif args.command == "install-tools":
                    deployment.install_tools()
                elif args.command == "stop":
                    deployment.stop()
                elif args.command == "rollback":
                    deployment.rollback(args.profile)
                else:
                    if args.command == "restart":
                        deployment.stop()
                    deployment.start(args.mode, args.config)
        return 0
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        detail = getattr(error, "stderr", None)
        if isinstance(detail, bytes):
            detail = detail.decode(errors="replace")
        print(f"tugctl: {error}" + (f"\n{detail.strip()}" if detail else ""), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
