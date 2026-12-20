"""Mirror the SDF visual geometry into the lidar frame for Foxglove."""

from functools import lru_cache
from tug_asset import tug_preview_uri
from aircraft_asset import preview_uri
from pathlib import Path
from geometry_msgs.msg import Point
from math import sin, cos, atan2
from xml.etree import ElementTree as ET
from visualization_msgs.msg import Marker, MarkerArray

models = ET.parse("/tmp/apron.sdf").findall("world/model")


@lru_cache
def read_triangles(uri):
    vertices, points = [], []
    for line in Path(uri.removeprefix("file://")).read_text().splitlines():
        word, *args = line.split()
        if word == "v":
            vertices.append(Point(**dict(zip("xyz", map(float, args)))))
        elif word == "f":
            face = [vertices[int(i.split("/")[0]) - 1] for i in args]
            for i in range(1, len(face) - 1):
                points.extend((face[0], face[i], face[i + 1]))
    return points


def render(poses, header):
    out = MarkerArray()
    for model in models:
        name = model.get("name")
        p = poses.get(name)
        yaw = 2 * atan2(p.orientation.z, p.orientation.w) if p else 0
        initial = list(map(float, model.findtext("pose", "0 0 0 0 0 0").split()))
        tx, ty, tz = (p.position.x, p.position.y, p.position.z) if p else initial[:3]
        if p is None:
            yaw = initial[5]
        for v in model.findall("link/visual"):
            if v.get("name").startswith("panel_"):
                continue
            m = Marker(header=header, ns=name, id=len(out.markers))
            x, y, z, a, b, c = map(float, v.findtext("pose").split())
            m.pose.position.x = tx + x * cos(yaw) - y * sin(yaw)
            m.pose.position.y = ty + x * sin(yaw) + y * cos(yaw)
            m.pose.position.z = tz + z - 0.49
            ca, cb, cc = map(cos, (a / 2, b / 2, (c + yaw) / 2))
            sa, sb, sc = map(sin, (a / 2, b / 2, (c + yaw) / 2))
            q = m.pose.orientation
            q.x, q.y = sa * cb * cc - ca * sb * sc, ca * sb * cc + sa * cb * sc
            q.z, q.w = ca * cb * sc - sa * sb * cc, ca * cb * cc + sa * sb * sc
            if p is not None and "_" in name and name.startswith("worker"):
                q.x, q.y, q.z, q.w = (
                    p.orientation.x,
                    p.orientation.y,
                    p.orientation.z,
                    p.orientation.w,
                )
            g = v.find("geometry")[0]
            if g.tag == "mesh":
                m.type = Marker.TRIANGLE_LIST
                m.scale.x = m.scale.y = m.scale.z = 1.0
                m.points = read_triangles(
                    preview_uri(tug_preview_uri(g.findtext("uri")))
                )
            elif g.tag == "cylinder":
                m.type = Marker.CYLINDER
                m.scale.x = m.scale.y = 2 * float(g.findtext("radius"))
                m.scale.z = float(g.findtext("length"))
            else:
                m.type = Marker.CUBE if g.tag == "box" else Marker.SPHERE
                k = 1 if g.tag == "box" else 2
                m.scale.x, m.scale.y, m.scale.z = [
                    k * float(i) for i in g[0].text.split()
                ]
            m.color.r, m.color.g, m.color.b, m.color.a = map(
                float, v.findtext("material/diffuse").split()
            )
            out.markers.append(m)
    return out
