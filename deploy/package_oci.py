"""Export a verified and single-platform OCI layout as an offline release archive."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile


def export(layout, reference, image_name, archive):
    index = json.loads((layout / "index.json").read_text())
    (descriptor,) = (item for item in index["manifests"]
                     if item.get("annotations", {}).get(
                         "org.opencontainers.image.ref.name") == reference)

    def verified_blob(item):
        algorithm, digest = item["digest"].split(":", 1)
        if algorithm != "sha256":
            raise ValueError(f"Unsupported digest algorithm {algorithm}")
        path = layout / "blobs" / algorithm / digest
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, algorithm).hexdigest()
        if path.stat().st_size != item["size"] or actual != digest:
            raise ValueError(f"OCI file failed verification: {path}")
        return path

    manifest = json.loads(verified_blob(descriptor).read_text())
    for item in [manifest["config"], *manifest["layers"]]:
        verified_blob(item)
    config = json.loads(verified_blob(manifest["config"]).read_text())
    descriptor["annotations"]["org.opencontainers.image.ref.name"] = image_name
    descriptor["annotations"]["io.containerd.image.name"] = f"docker.io/library/{image_name}"
    descriptor["platform"] = {"os": config["os"], "architecture": config["architecture"]}
    index_bytes = json.dumps({"schemaVersion": 2, "manifests": [descriptor]}).encode()

    archive.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(prefix="archive-", dir=archive.parent, delete=False) as f:
        temporary = Path(f.name)
    try:
        with tarfile.open(temporary, "w") as output:
            index_info = tarfile.TarInfo("index.json")
            index_info.size = len(index_bytes)
            index_info.mode = 0o644
            output.addfile(index_info, io.BytesIO(index_bytes))
            output.add(layout / "oci-layout", arcname="oci-layout")
            for item in [descriptor, manifest["config"], *manifest["layers"]]:
                path = verified_blob(item)
                output.add(path, arcname=str(path.relative_to(layout)))
        temporary.chmod(0o644)
        temporary.replace(archive)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"{image_name} {descriptor['digest']} {archive.stat().st_size} bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("layout", type=Path)
    parser.add_argument("reference")
    parser.add_argument("image_name")
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    export(args.layout, args.reference, args.image_name, args.archive)


if __name__ == "__main__":
    main()
