from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, LogInfo, OpaqueFunction, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def evaluation_exit(event, _context):
    if event.returncode:
        def fail(_):
            raise RuntimeError(f"Simulation evaluation exited with status {event.returncode}")
        return [OpaqueFunction(function=fail)]
    return [LogInfo(msg="Simulation evaluation passed."), EmitEvent(event=Shutdown())]


def generate_launch_description():
    suite = LaunchConfiguration("suite")
    evaluator = Node(package="tug_perception", executable="evaluate", output="screen",
                     parameters=[{"suite": suite}])
    perception = Node(package="tug_perception", executable="wheel_perception", output="screen",
                      parameters=[{"warning_deg": 25.0, "limit_deg": 45.0}])
    simulator = Node(package="tug_perception", executable="lidar_sim", output="screen",
                     parameters=[{"wait_for_truth_subscriber": True, "suite": suite}])
    return LaunchDescription([
        DeclareLaunchArgument("suite", default_value="dynamic", choices=["dynamic", "stress"]),
        RegisterEventHandler(OnProcessExit(target_action=evaluator, on_exit=evaluation_exit)),
        evaluator, perception, simulator,
    ])
