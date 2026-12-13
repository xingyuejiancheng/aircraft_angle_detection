"""Mirror the SDF visual geometry into the lidar frame for Foxglove."""

from math import sin, cos, atan2
from xml.etree import ElementTree as ET
from visualization_msgs.msg import Marker, MarkerArray

models = ET.parse("/tmp/apron.sdf").findall("world/model")


def render(poses, header):
    out = MarkerArray()
    for model in models:
        name = model.get("name")
        p = poses.get(name)
        yaw = 2 * atan2(p.orientation.z, p.orientation.w) if p else 0
        tx, ty = (p.position.x, p.position.y) if p else (0.0, 0.0)
        for v in model.findall("link/visual"):
            m = Marker(header=header, ns=name, id=len(out.markers))
            x, y, z, a, b, c = map(float, v.findtext("pose").split())
            m.pose.position.x = tx + x * cos(yaw) - y * sin(yaw)
            m.pose.position.y = ty + x * sin(yaw) + y * cos(yaw)
            m.pose.position.z = z - 0.49 - (0.05 if name == "apron" else 0)
            ca, cb, cc = map(cos, (a / 2, b / 2, (c + yaw) / 2))
            sa, sb, sc = map(sin, (a / 2, b / 2, (c + yaw) / 2))
            q = m.pose.orientation
            q.x, q.y = sa * cb * cc - ca * sb * sc, ca * sb * cc + sa * cb * sc
            q.z, q.w = ca * cb * sc - sa * sb * cc, ca * cb * cc + sa * sb * sc
            g = v.find("geometry")[0]
            if g.tag == "cylinder":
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
