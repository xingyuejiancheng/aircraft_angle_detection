"""Build a generic narrow-body apron fixture in metres, X forward from the tug."""

from math import pi
from pathlib import Path
from aircraft_asset import replace_airliner
from apron_detail import decorate, terminal
from tug_asset import replace_tug
from xml.etree import ElementTree as ET

WHITE, BLUE, GLASS = "0.88 0.92 0.96", "0.025 0.19 0.45", "0.025 0.07 0.11"
RUBBER, STEEL, GOLD = "0.025 0.029 0.035", "0.48 0.54 0.60", "1 0.56 0.025"
Y = pi / 2


def add(parent, tag, value=None, **attrs):
    node = ET.SubElement(parent, tag, **attrs)
    if value is not None:
        node.text = str(value)
    return node


def vec(items):
    return " ".join(map(str, items))


def model(name, pose):
    m = add(world, "model", name=name)
    add(m, "static", "true")
    add(m, "pose", vec(pose))
    return add(m, "link", name="structure")


def part(link, name, pos, size, color, rot=(0, 0, 0), kind="box"):
    v = add(link, "visual", name=name)
    add(v, "pose", vec(pos + rot))
    shape = add(add(v, "geometry"), kind)
    if kind == "cylinder":
        add(shape, "radius", size[0])
        add(shape, "length", size[1])
    else:
        add(shape, "size" if kind == "box" else "radii", vec(size))
    mat = add(v, "material")
    for tag in ("ambient", "diffuse"):
        add(mat, tag, color + " 1")
    return v


def wheel(link, name, x, y, r, width):
    part(link, name, (x, y, r), (r, width), RUBBER, (Y, 0, 0), "cylinder")
    part(
        link,
        name + "hub",
        (x, y, r),
        (r * 0.52, width + 0.012),
        STEEL,
        (Y, 0, 0),
        "cylinder",
    )


def camera(link, name, pose, width, height, fov, rate):
    sensor = add(link, "sensor", name=name, type="camera")
    for k, v in dict(
        pose=vec(pose),
        always_on="true",
        update_rate=rate,
        topic="/tug/gz/" + name,
        gz_frame_id=name,
    ).items():
        add(sensor, k, v)
    cam = add(sensor, "camera")
    add(cam, "horizontal_fov", fov)
    im = add(cam, "image")
    for k, v in dict(width=width, height=height, format="R8G8B8").items():
        add(im, k, v)
    clip = add(cam, "clip")
    add(clip, "near", 0.06)
    add(clip, "far", 160)


def build(source, target, angle=20, detailed=False, tow_config="towbar"):
    global world
    tree = ET.parse(source)
    world = tree.find("world")
    world.find(".//lidar/scan/horizontal/samples").text = "801"
    world.find(".//lidar/scan/vertical/samples").text = "24"
    add(
        world,
        "plugin",
        filename="gz-sim-user-commands-system",
        name="gz::sim::systems::UserCommands",
    )
    scene = add(world, "scene")
    add(scene, "ambient", "0.66 0.68 0.72 1")
    add(scene, "background", "0.48 0.70 0.91 1")
    ground = world.find("model[@name='apron']/link")
    for size in ground.findall(".//size"):
        size.text = "150 120 0.1"
    ground.remove(ground.find("visual"))
    part(ground, "concrete", (0, 0, 0), (150, 120, 0.1), "0.43 0.46 0.48")
    if detailed:
        decorate(ground, part)
        terminal(model, part)
    for i in range(-5, 9):
        part(ground, "joint" + str(i), (i * 6, 0, 0.051), (0.025, 90, 0.002), STEEL)
    for i in (-1, 1):
        part(ground, "lane" + str(i), (4, 3 * i, 0.054), (55, 0.14, 0.006), GOLD)
    for i in range(-5, 12):
        part(ground, "guide" + str(i), (3 * i, 0, 0.055), (1.6, 0.1, 0.005), GOLD)
    tug = world.find("model[@name='tug']/link[@name='body']")
    for node in list(tug):
        tug.remove(node)
    part(tug, "chassis", (-2.55, 0, 0.64), (4.9, 2.55, 0.85), GOLD)
    part(tug, "bumper", (-0.16, 0, 0.28), (0.24, 2.64, 0.26), RUBBER)
    part(tug, "cab", (-3.35, 0, 1.54), (1.86, 2.28, 1.02), GLASS)
    part(tug, "roof", (-3.35, 0, 2.1), (2, 2.45, 0.13), WHITE)
    for s in (-1, 1):
        for x in (-4.23, -2.47):
            part(tug, f"pillar{x}{s}", (x, s * 1.12, 1.55), (0.1, 0.1, 1.1), WHITE)
        for x in (-4, -1.1):
            wheel(tug, f"wheel{x}{s}", x, s * 1.26, 0.56, 0.38)
        part(tug, f"lamp{s}", (-0.085, s * 0.96, 0.83), (0.05, 0.38, 0.16), WHITE)
        part(
            tug,
            f"beacon{s}",
            (-3.3, s * 0.95, 2.25),
            (0.1, 0.18),
            "1 0.19 0",
            (0, 0, 0),
            "cylinder",
        )
    part(
        tug,
        "lidar_case",
        (-0.055, 0, 0.49),
        (0.048, 0.14),
        GLASS,
        (0, 0, 0),
        "cylinder",
    )
    part(tug, "camera_case", (-0.05, 0, 0.88), (0.09, 0.22, 0.13), BLUE)
    camera(tug, "front", (0, 0, 0.88, 0, 0, 0), 640, 360, 1.05, 10)
    camera(
        ground,
        "overview",
        (-14, -27, 13, 0, 0.29, 0.78),
        1280 if detailed else 960,
        720 if detailed else 540,
        1.26,
        2,
    )
    gear = world.find("model[@name='nose_gear']")
    lifted = tow_config == "towbarless"
    gear.find("pose").text = vec(
        (1.66, 0, 0.13, 0, 0, 0) if lifted else (5, 0, 0, 0, 0, angle * pi / 180)
    )
    link = gear.find("link")
    for node in list(link):
        link.remove(node)
    for s in (-1, 1):
        wheel(link, "tyre" + str(s), 0, s * 0.425, 0.33, 0.22)
    part(link, "strut", (0, 0, 1.42), (0.06, 2.18), STEEL, (0, 0, 0), "cylinder")
    part(link, "oleo", (0, 0, 1.9), (0.12, 1.1), WHITE, (0, 0, 0), "cylinder")
    part(link, "axle", (0, 0, 0.33), (0.055, 0.78), STEEL, (Y, 0, 0), "cylinder")
    if lifted:
        # Capture pocket surrounds the tyres. The forward camera and low lidar
        # look into the rear wall of the lift instead of through the wheel face.
        part(tug, "lift_bulkhead", (0.70, 0, 0.49), (0.17, 1.66, 0.98), GOLD)
        part(tug, "lift_deck", (1.53, 0, 0.094), (1.53, 1.78, 0.072), STEEL)
        for side in (-1, 1):
            part(
                tug,
                f"capture_arm_{side}",
                (1.5, side * 0.88, 0.37),
                (1.6, 0.18, 0.60),
                GOLD,
            )
            part(
                tug,
                f"retaining_roller_{side}",
                (1.13, side * 0.43, 0.24),
                (0.14, 0.47),
                STEEL,
                (Y, 0, 0),
                "cylinder",
            )
    else:
        part(tug, "drawbar", (2.45, 0, 0.26), (5, 0.08, 0.09), GOLD, (0, -0.025, 0))
    jet = model("airliner", (0, 0, 0, 0, 0, 0))
    part(jet, "fuselage", (17, 0, 4.1), (2.03, 25), WHITE, (0, Y, 0), "cylinder")
    part(jet, "nose", (4.5, 0, 4.1), (4.4, 2.03, 2.03), WHITE, kind="ellipsoid")
    part(jet, "tail", (29.5, 0, 4.1), (6.6, 2.03, 2.03), WHITE, kind="ellipsoid")
    part(jet, "flightdeck", (1.7, 0, 4.86), (1.16, 1.55, 0.54), GLASS, kind="ellipsoid")
    part(jet, "fin", (32, 0, 7.55), (4, 0.32, 7.2), BLUE, (0, 0.41, 0))
    for s in (-1, 1):
        for i in range(37):
            part(
                jet,
                f"pax{s}_{i}",
                (5 + i * 0.66, s * 2.012, 4.44),
                (0.21, 0.055, 0.31),
                GLASS,
            )
        part(jet, f"stripe{s}", (17, s * 2.02, 4), (25, 0.04, 0.18), BLUE)
        part(
            jet,
            f"wing{s}",
            (18, s * 8.6, 3),
            (4.2, 18, 0.34),
            WHITE,
            (s * 0.065, 0, -s * 0.39),
        )
        part(jet, f"tip{s}", (21.4, s * 16.88, 4.3), (2, 0.16, 1.7), BLUE)
        part(
            jet,
            f"stab{s}",
            (32, s * 3.5, 5.1),
            (2.4, 8, 0.18),
            WHITE,
            (0, 0, -s * 0.32),
        )
        part(jet, f"pylon{s}", (14, s * 5.4, 2.8), (2, 0.4, 1.3), STEEL)
        for name, x, r, l, c in [
            ("engine", 13.1, 1.17, 3.6, BLUE),
            ("rim", 11.3, 1.18, 0.22, STEEL),
            ("fan", 11.17, 1.03, 0.05, GLASS),
            ("spinner", 11.1, 0.25, 0.24, WHITE),
        ]:
            part(
                jet, name + str(s), (x, s * 5.4, 1.72), (r, l), c, (0, Y, 0), "cylinder"
            )
        part(
            jet,
            f"main{s}",
            (17, s * 3.65, 1.65),
            (0.14, 2.2),
            STEEL,
            (0, 0, 0),
            "cylinder",
        )
        for d in (-1, 1):
            wheel(jet, f"main{s}_{d}", 17, s * 3.65 + d * 0.32, 0.59, 0.4)
    if lifted:
        world.find("model[@name='airliner']/pose").text = vec((-3.34, 0, 0, 0, 0, 0))
    if detailed:
        replace_airliner(jet, Path(target).parent / "apron-meshes")
    if detailed and not lifted:
        replace_tug(tug, Path(target).parent / "apron-meshes", part, add)
    traffic(detailed)
    noise = add(cam_node(world), "noise")
    add(noise, "type", "gaussian")
    add(noise, "mean", 0)
    add(noise, "stddev", 0.012)
    ET.indent(tree)
    tree.write(target, encoding="unicode")


def traffic(detailed=False):
    for side in (-1, 1):
        p = model("worker" + str(side), (-2, side * 4, 0, 0, 0, 0))
        for s in (() if detailed else (-1, 1)):
            part(p, "leg" + str(s), (0, 0.11 * s, 0.45), (0.17, 0.15, 0.84), BLUE)
            part(
                p,
                "arm" + str(s),
                (0, 0.27 * s, 1.15),
                (0.13, 0.13, 0.57),
                GOLD,
                (0.17 * s, 0, 0),
            )
        part(p, "vest", (0, 0, 1.13), (0.33, 0.45, 0.62), "1 .33 .02")
        part(p, "stripe", (0, 0, 1.05), (0.34, 0.46, 0.09), WHITE)
        part(
            p, "head", (0, 0, 1.58), (0.13, 0.14, 0.17), ".63 .4 .23", kind="ellipsoid"
        )
        part(p, "helmet", (0, 0, 1.73), (0.17, 0.11), GOLD, kind="cylinder")
    if detailed:
        for worker in ("worker1", "worker-1"):
            for side in (-1, 1):
                for limb, size, color in (
                    ("leg", (0.087, 0.454), BLUE),
                    ("shin", (0.073, 0.454), BLUE),
                    ("arm", (0.065, 0.29), GOLD),
                    ("forearm", (0.054, 0.26), ".62 .40 .27"),
                ):
                    link = model(f"{worker}_{limb}_{side}", (0, 0, -5, 0, 0, 0))
                    part(link, "skin", (0, 0, 0), size, color, kind="cylinder")
                boot = model(f"{worker}_boot_{side}", (0, 0, -5, 0, 0, 0))
                part(boot, "boot", (0, 0, 0), (0.25, 0.13, 0.086), RUBBER)
    car = model("van", (-6, -8, 0, 0, 0, 0))
    part(car, "body", (0, 0, 0.76), (3.9, 1.7, 0.86), WHITE)
    part(car, "windows", (-0.25, 0, 1.37), (2.9, 1.63, 0.59), GLASS)
    part(car, "roof", (-0.25, 0, 1.71), (3.05, 1.7, 0.1), WHITE)
    part(car, "band", (0, 0, 0.9), (3.95, 1.72, 0.16), BLUE)
    if detailed:
        part(car, "hood", (1.65, 0, 1.0), (1.0, 1.64, 0.28), WHITE, (0, 0.19, 0))
        part(
            car, "windscreen", (1.27, 0, 1.40), (0.05, 1.46, 0.53), GLASS, (0, -0.48, 0)
        )
        for side in (-1, 1):
            part(
                car,
                f"headlamp{side}",
                (2.025, side * 0.61, 0.91),
                (0.06, 0.29, 0.14),
                ".91 .92 .76",
            )
            part(
                car,
                f"taillamp{side}",
                (-1.975, side * 0.72, 0.97),
                (0.05, 0.17, 0.24),
                ".74 .05 .035",
            )
    for s in (-1, 1):
        for x in (-1.22, 1.22):
            wheel(car, f"wheel{x}{s}", x, 0.84 * s, 0.36, 0.24)


def cam_node(root):
    return root.find(".//sensor[@name='front']/camera")
