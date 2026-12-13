from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument, EmitEvent, ExecuteProcess, OpaqueFunction, RegisterEventHandler,
)
from launch.conditions import IfCondition
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def critical_exit(event, context):
    if context.is_shutdown:
        return []

    def fail(_):
        raise RuntimeError(f"Required Gazebo process {event.process_name} exited ({event.returncode})")

    return [OpaqueFunction(function=fail)]


def verification_exit(event, context):
    if context.is_shutdown:
        return []
    if event.returncode:
        def fail(_):
            raise RuntimeError(f"Gazebo verification exited with status {event.returncode}")
        return [OpaqueFunction(function=fail)]
    return [EmitEvent(event=Shutdown())]


def generate_launch_description():
    share = FindPackageShare("tug_perception")
    world = PathJoinSubstitution([share, "worlds", "tug.sdf"])
    config = PathJoinSubstitution([share, "config", "gazebo_bridge.yaml"])
    simulator = ExecuteProcess(cmd=["gz", "sim", "-s", "-r", "--headless-rendering", world],
                               output="screen")
    bridge = Node(package="ros_gz_bridge", executable="parameter_bridge", output="screen",
                  parameters=[{"config_file": config}])
    perception = Node(package="tug_perception", executable="wheel_perception", output="screen",
                      parameters=[{"use_sim_time": True, "ground_margin_m": 0.15}])
    check = Node(package="tug_perception", executable="gazebo_check", output="screen",
                 condition=IfCondition(LaunchConfiguration("verify")))
    return LaunchDescription([
        DeclareLaunchArgument("verify", default_value="false"),
        RegisterEventHandler(OnProcessExit(target_action=check, on_exit=verification_exit)),
        *(RegisterEventHandler(OnProcessExit(target_action=node, on_exit=critical_exit))
          for node in (simulator, bridge, perception)),
        simulator, bridge, perception, check,
    ])
