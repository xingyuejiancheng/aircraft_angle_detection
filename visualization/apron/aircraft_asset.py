"""Install the CC0 tevy twin-jet meshes without the source's fixed nose gear."""
import gzip
import hashlib
import json
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement

ASSETS = Path(__file__).resolve().parent / "assets" / "airliner"
PREFIX = "tevy-airliner-"


def preview_uri(uri):
    """Use the matched low-poly mesh on Rosbridge, retaining other SDF assets."""
    directory, sep, filename = uri.rpartition("/")
    if filename.startswith(PREFIX + "lod0-"):
        return directory + sep + filename.replace("lod0-", "lod2-", 1)
    return uri


def replace_airliner(jet, directory):
    """Replace only the airliner's visual elements. All vertices are in metres."""
    directory = Path(directory).resolve()
    directory.mkdir(exist_ok=True, parents=True)
    manifest = json.loads((ASSETS / "manifest.json").read_text())
    visuals = []
    for group, color in sorted(manifest["colors"].items()):
        for level in ("lod2", "lod0"):
            filename = f"{level}-{group}.obj"
            data = gzip.decompress((ASSETS / (filename + ".gz")).read_bytes())
            if hashlib.sha256(data).hexdigest() != manifest["meshes"][level][group]["sha256"]:
                raise ValueError(f"Airliner mesh integrity check failed for {filename}")
            path = directory / (PREFIX + filename)
            path.write_bytes(data)
        visual = Element("visual", name=PREFIX + group)
        SubElement(visual, "pose").text = "0 0 0 0 0 0"
        mesh = SubElement(SubElement(visual, "geometry"), "mesh")
        SubElement(mesh, "uri").text = path.as_uri()
        material = SubElement(visual, "material")
        SubElement(material, "double_sided").text = "true"
        for key in ("ambient", "diffuse"):
            SubElement(material, key).text = " ".join(map(str, color)) + " 1"
        visuals.append(visual)
    for old in jet.findall("visual"):
        jet.remove(old)
    jet.extend(visuals)
