"""ROS 2 publisher, LiDAR consumer and steady-clock health monitor."""

import math
import signal
from time import perf_counter, monotonic_ns

import rclpy
from rclpy.clock import Clock, ClockType
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from geometry_msgs.msg import PointStamped
from sensor_msgs.msg import PointCloud2
from std_msgs.msg import Header
from tug_interfaces.msg import SimulationTruth, WheelEstimate

from .cloud import decode, encode
from .estimator import Config, estimate
from .geometry import WheelShape, wrap_angle
from .scene import LidarScene, scenario_sequence, stress_sequence


def stamp_ns(header):
    return header.stamp.sec * 1_000_000_000 + header.stamp.nanosec


def spin(node_type, args):
    # Let rclpy shut down the context on SIGINT without Python interrupting cleanup.
    signal.signal(signal.SIGINT, lambda *_: None)
    rclpy.init(args=args)
    node = None
    try:
        node = node_type()
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if node is not None:
            node.destroy_node()
        rclpy.try_shutdown()


class WheelPerception(Node):
    def __init__(self):
        super().__init__("wheel_perception")
        param = lambda name, default: self.declare_parameter(name, default).value
        self.config = Config(
            shape=WheelShape(param("wheel_track_m", 0.85), param("wheel_radius_m", 0.33),
                             param("wheel_width_m", 0.22) / 2),
            lidar_height=param("lidar_height_m", 0.49),
            lidar_pitch_deg=param("lidar_pitch_deg", 0.0),
            lidar_yaw_deg=param("lidar_yaw_deg", 0.0),
            min_range=param("min_range_m", 0.60),
            max_range=param("max_range_m", 10.65),
            half_fov_deg=param("half_fov_deg", 75.0),
            axle_exclusion_m=param("axle_exclusion_m", 0.0),
            min_height=param("ground_margin_m", 0.11),
            cluster_radius=param("cluster_radius_m", 0.145),
            residual_limit=param("fit_residual_limit_m", 0.025),
        )
        self.expected_frame = param("lidar_frame", "tug_lidar")
        self.max_points = param("max_points", 40000)
        self.timeout_ns = param("source_timeout_ms", 300) * 1_000_000
        self.source_max_age_ns = param("source_max_age_ms", 500) * 1_000_000
        self.future_tolerance_ns = param("future_tolerance_ms", 30) * 1_000_000
        self.warning = param("warning_deg", 0.0)
        self.limit = param("limit_deg", 0.0)
        if ((self.warning, self.limit) != (0.0, 0.0)
                and not 0.0 < self.warning < self.limit < 90.0):
            raise ValueError("Alarm requires 0 < warning_deg < limit_deg < 90")
        if (not 0 < self.config.min_range < self.config.max_range
                or not 0 < self.config.half_fov_deg <= 180
                or min(self.config.lidar_height, self.config.cluster_radius,
                       self.config.residual_limit, self.max_points, self.timeout_ns,
                       self.source_max_age_ns) <= 0 or self.future_tolerance_ns < 0):
            raise ValueError("Invalid perception configuration")
        self.source_stamp = None
        self.fresh_at = None
        self.latest = WheelEstimate(state=WheelEstimate.WAITING, angle_deg=math.nan,
                                    residual_m=math.nan)
        self.center = self.create_publisher(PointStamped, "/tug/perception/center", 10)
        self.output = self.create_publisher(WheelEstimate, "/tug/perception/estimate", 30)
        self.health = self.create_publisher(WheelEstimate, "/tug/perception/health", 30)
        self.create_subscription(PointCloud2, param("input_topic", "/tug/lidar/points"),
                                 self.on_cloud, 10 if param("reliable_cloud", False) else qos_profile_sensor_data)
        self.create_timer(0.025, self.on_health, clock=Clock(clock_type=ClockType.STEADY_TIME))

    def on_cloud(self, cloud):
        start = perf_counter()
        source_stamp = stamp_ns(cloud.header)
        age = self.get_clock().now().nanoseconds - source_stamp
        if (source_stamp <= 0 or not -self.future_tolerance_ns <= age <= self.source_max_age_ns
                or age >= self.timeout_ns
                or (self.source_stamp is not None and source_stamp <= self.source_stamp)):
            return
        self.source_stamp = source_stamp
        self.fresh_at = monotonic_ns() - max(age, 0)
        report = WheelEstimate(header=cloud.header, angle_deg=math.nan, residual_m=math.nan)
        try:
            if self.expected_frame and cloud.header.frame_id != self.expected_frame:
                raise ValueError("Cloud frame does not match the configured LiDAR frame")
            report.input_points = min(cloud.height * cloud.width, 2**32 - 1)
            result = estimate(decode(cloud, self.max_points), self.config)
            report.wheel_candidates = result.clusters
            report.residual_m = result.residual
            report.state = report.UNOBSERVABLE
            if result.angle is not None:
                report.state = report.VALID
                report.angle_deg = result.angle
                if not self.config.lidar_pitch_deg and not self.config.lidar_yaw_deg:
                    point = PointStamped(header=cloud.header)
                    point.point.x, point.point.y = result.center
                    point.point.z = self.config.shape.radius - self.config.lidar_height
                    self.center.publish(point)
                if self.limit:
                    absolute = abs(result.angle)
                    report.alarm = (report.ALARM_LIMIT if absolute >= self.limit else
                                    report.ALARM_WARNING if absolute >= self.warning else
                                    report.ALARM_CLEAR)
        except ValueError as error:
            self.get_logger().warning(str(error), throttle_duration_sec=2.0)
            report.state = report.BAD_INPUT
        report.processing_ms = (perf_counter() - start) * 1000
        self.latest = report
        self.output.publish(report)

    def on_health(self):
        if self.fresh_at is None or monotonic_ns() - self.fresh_at < self.timeout_ns:
            self.health.publish(self.latest)
        else:
            self.health.publish(WheelEstimate(
                header=self.latest.header, state=WheelEstimate.STALE,
                angle_deg=math.nan, residual_m=math.nan,
            ))


class Simulation(Node):
    def __init__(self):
        super().__init__("lidar_sim")
        self.repeat = self.declare_parameter("repeat", False).value
        self.frame = self.declare_parameter("lidar_frame", "tug_lidar").value
        self.wait_for_truth = self.declare_parameter("wait_for_truth_subscriber", False).value
        suite = self.declare_parameter("suite", "dynamic").value
        self.make_scenes = {"dynamic": scenario_sequence, "stress": stress_sequence}[suite]
        self.world = LidarScene()
        self.scenes = self.make_scenes()
        self.previous = None
        self.finished = False
        self.cloud = self.create_publisher(PointCloud2, "/tug/lidar/points", qos_profile_sensor_data)
        self.truth = self.create_publisher(SimulationTruth, "/tug/sim/truth", 50)
        self.create_timer(0.1, self.tick)

    def tick(self):
        if self.finished or not self.cloud.get_subscription_count():
            return
        if self.wait_for_truth and not self.truth.get_subscription_count():
            return
        stamp = self.get_clock().now().to_msg()
        header = Header(stamp=stamp, frame_id=self.frame)
        scene = next(self.scenes, None)
        if scene is None:
            if self.repeat:
                self.scenes = self.make_scenes()
                scene = next(self.scenes)
            else:
                self.truth.publish(SimulationTruth(header=header, terminal=True))
                self.finished = True
                return
        expectation = {
            "occluded": SimulationTruth.OCCLUDED, "empty": SimulationTruth.NO_TARGET,
            "frozen": SimulationTruth.FROZEN, "dropout": SimulationTruth.DROPOUT,
        }.get(scene.name, SimulationTruth.VISIBLE)
        if not scene.fault:
            self.previous = encode(self.world.scan(scene), header)
            self.cloud.publish(self.previous)
        elif scene.fault == "frozen" and self.previous is not None:
            self.cloud.publish(self.previous)
        self.truth.publish(SimulationTruth(
            header=header, scenario=scene.name, expectation=expectation,
            wheel_angle_deg=wrap_angle(scene.yaw),
        ))


def perception_main(args=None):
    spin(WheelPerception, args)


def simulation_main(args=None):
    spin(Simulation, args)
