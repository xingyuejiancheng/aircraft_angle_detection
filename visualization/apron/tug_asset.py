"""Install CC0 tug mesh parts and supply the publisher with the matching LOD."""

from pathlib import Path
import gzip

PALETTE = {
    "body": ".78 .46 .045",
    "tyre": ".034 .037 .041",
    "glass": ".064 .145 .177",
    "chrome": ".50 .54 .57",
    "beacon": ".91 .28 .024",
    "red": ".62 .040 .025",
    "lamp": ".87 .87 .72",
    "screen": ".021 .03 .034",
    "mirror": ".36 .43 .48",
    "rim": ".40 .43 .46",
    "bolt": ".23 .25 .27",
}


def replace_tug(link, directory, part, add):
    assets = Path(__file__).with_name("assets")
    directory.mkdir(exist_ok=True)
    for node in list(link.findall("visual")):
        if node.get("name") not in {"drawbar", "lidar_case", "camera_case"}:
            link.remove(node)
    for source in sorted(assets.glob("tug-*.obj.gz")):
        mesh = directory / source.stem
        mesh.write_bytes(gzip.decompress(source.read_bytes()))
        if not source.name.startswith("tug-high-"):
            continue
        material = mesh.stem.removeprefix("tug-high-")
        visual = part(link, mesh.stem, (0, 0, 0), (1, 1, 1), PALETTE[material])
        geometry = visual.find("geometry")
        geometry.clear()
        add(add(geometry, "mesh"), "uri", mesh.as_uri())


def tug_preview_uri(uri):
    candidate = uri.replace("/tug-high-", "/tug-low-")
    if Path(candidate.removeprefix("file://")).is_file():
        return candidate
    return uri
