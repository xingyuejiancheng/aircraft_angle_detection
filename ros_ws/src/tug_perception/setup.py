from glob import glob
from setuptools import setup

package = "tug_perception"
setup(
    name=package,
    version="0.2.0",
    packages=[package],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package]),
        ("share/" + package, ["package.xml"]),
        ("share/" + package + "/launch", glob("launch/*.launch.py")),
        ("share/" + package + "/config", glob("config/*.yaml")),
        ("share/" + package + "/worlds", glob("worlds/*.sdf")),
    ],
    install_requires=["setuptools"],
    maintainer="Project engineering",
    maintainer_email="engineering@example.invalid",
    description="3D aircraft tug LiDAR simulation and wheel-axis perception",
    license="UNLICENSED",
    entry_points={"console_scripts": [
        "wheel_perception = tug_perception.nodes:perception_main",
        "lidar_sim = tug_perception.nodes:simulation_main",
        "evaluate = tug_perception.evaluation:main",
        "gazebo_check = tug_perception.gazebo_check:main",
        "health_probe = tug_perception.health:main",
    ]},
)
