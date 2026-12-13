# 源码审查与仿真验收

在仓库根目录运行 `make review`。本机使用免密 sudo，已有 Docker 权限的账户可用 `make review LOCAL_DOCKER=docker`。构建会优先使用本机缓存的 Gazebo 基础镜像。测试容器禁用外部网络，按镜像 ID 运行，单套超时 120 秒。每次运行的日志、镜像 ID 和逐帧 JSON 保存在 [reports/runs/latest](../reports/runs/latest/) 指向的目录内。

## 沿数据流审查

1. 先看[消息定义](../ros_ws/src/tug_interfaces/msg/)。CPU 路径由 [scene.py](../ros_ws/src/tug_perception/tug_perception/scene.py) 生成几何场景和三维首回波。[nodes.py](../ros_ws/src/tug_perception/tug_perception/nodes.py) 发布点云和独立真值话题。算法只接收点云，仿真与拟合共享部分几何假设。
2. Gazebo 路径由 [tug.sdf](../ros_ws/src/tug_perception/worlds/tug.sdf) 定义固定场景，经 [桥接配置](../ros_ws/src/tug_perception/config/gazebo_bridge.yaml) 将激光数据送入 ROS。两条路径的启动编排都在 [launch](../ros_ws/src/tug_perception/launch/)。
3. [cloud.py](../ros_ws/src/tug_perception/tug_perception/cloud.py) 处理点云格式。[estimator.py](../ros_ws/src/tug_perception/tug_perception/estimator.py) 从 estimate 进入候选筛选和双轮拟合。核对[参数](../ros_ws/src/tug_perception/config/perception.yaml)和 nodes.py 的失效状态、角度及告警输出。
4. [evaluation.py](../ros_ws/src/tug_perception/tug_perception/evaluation.py) 按输入时间戳配对，[gazebo_check.py](../ros_ws/src/tug_perception/tug_perception/gazebo_check.py) 对照固定角。[review.py](../tools/review.py) 复核容器退出码、摘要、帧数及时间戳唯一性。[render.py](../tools/render.py) 生成离线图表。

## 判定规则

| 套件 | 通过条件 |
| --- | --- |
| 动态 | 12 个场景各 12 帧。8 个可见场景各至少 11 帧有效，无漏报消息，P95 角误差 ≤ 1.5°、P95 处理耗时 ≤ 100 ms，受检告警无错。遮挡和空场景必须返回无效结果。冻结和断流后，距最后源时间 275 至 400 ms 内进入 STALE 且角度为 NaN。 |
| 边界 | 距离 1.5、5、10 m 与方位 −60°、0°、60° 组合，每组测试五种轮角，各重复三次。135 帧至少 115 帧有效，每组有有效值且有效角最大误差 ≤ 1.5°，不允许丢失或重复估计消息。 |
| Gazebo | 45 秒内采集 10 个不同时间戳的有效结果，针对静态 20° 夹具，最大误差 ≤ 1.5°。该项不统计无效帧比例。 |

动态告警检查跳过距 25° 或 45° 阈值不超过 1.5° 的帧。图中灰条包含主动拒绝及预设故障，结合场景和 missing 字段判断。冻结与断流期间查看 faults 的心跳响应。JSON 的 stamp_ns 为纳秒时间戳，state 编码见 WheelEstimate.msg，null 表示没有对应值。

## 2026-12-13 边界结果

本机复测 120/135 帧有效。15 帧无有效角中，12 帧来自方位 0°、距离 1.5 m 或 10 m、轮角 ±80°。其余 3 帧来自 10 m 斜视，方位 −60° 配轮角 +45° 有 2 帧，方位 +60° 配轮角 −45° 有 1 帧。最大角误差仅统计有效输出。现场覆盖范围需用真实安装位置和独立真值复测。

## 失败定位

先查看终端中最早的失败命令。若已进入仿真，打开同次运行的 index.html，展开判定明细，按场景对照对应 JSON 和日志。检查 trace_ok、exit_code 和 checks。若未生成摘要，先查对应日志中的 ROS 启动错误和超时。修复后重跑 make review。仅检查既有发布镜像时可执行 `make DOCKER="sudo -n docker" verify`，该入口只输出终端日志。
