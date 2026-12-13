"""ROS PointCloud2 XYZ conversion supporting organized/padded input."""

from array import array
import struct

from sensor_msgs.msg import PointCloud2, PointField


def encode(points, header):
    packer = struct.Struct("<fff")
    data = bytearray(packer.size * len(points))
    for index, point in enumerate(points):
        packer.pack_into(data, index * packer.size, *point)
    return PointCloud2(
        header=header, height=1, width=len(points),
        fields=[PointField(name=name, offset=index * 4, datatype=PointField.FLOAT32,
                           count=1) for index, name in enumerate("xyz")],
        is_bigendian=False, point_step=packer.size, row_step=len(data),
        data=array("B", data), is_dense=True,
    )


def decode(message, max_points):
    if message.width * message.height > max_points:
        raise ValueError("PointCloud2 exceeds maximum point count")
    if not message.width or not message.height:
        return
    if (message.point_step < 12 or message.row_step < message.point_step * message.width
            or len(message.data) < message.row_step * message.height):
        raise ValueError("Malformed PointCloud2 row layout")
    fields = {field.name: field for field in message.fields}
    offsets = []
    endian = ">" if message.is_bigendian else "<"
    for name in "xyz":
        field = fields.get(name)
        if (field is None or field.datatype != PointField.FLOAT32 or field.count != 1
                or field.offset + 4 > message.point_step):
            raise ValueError("PointCloud2 requires scalar float32 XYZ fields")
        offsets.append(field.offset)
    ordered = sorted(offsets)
    if ordered[1] < ordered[0] + 4 or ordered[2] < ordered[1] + 4:
        raise ValueError("Overlapping PointCloud2 fields")

    data = memoryview(message.data)
    packed_xyz = struct.Struct(endian + "fff")
    scalar = struct.Struct(endian + "f")
    for row in range(message.height):
        beginning = row * message.row_step
        for col in range(message.width):
            start = beginning + col * message.point_step
            if offsets == [0, 4, 8]:
                yield packed_xyz.unpack_from(data, start)
            else:
                yield tuple(scalar.unpack_from(data, start + offset)[0] for offset in offsets)
