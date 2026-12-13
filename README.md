# 飞机牵引车感知工程

ROS 2 Jazzy 感知节点从三维点云估计前起落架轮轴法线角。当前发布版本为 0.2.0。以下操作在已配置 Docker 的本机 WSL 项目根目录执行。

## Foxglove 实时可视化

执行 `make visual`，在 Foxglove 使用 Rosbridge 连接 `ws://127.0.0.1:9090`。首次构建、导入布局及切换 Gazebo 见[可视化说明](visualization/README.md)。 机坪验收用 `make apron-audit`，录制回放用 `make demo-record`，训练复现用 `make train-wheel`。

评审时参见[机坪联合仿真审查记录](docs/apron-review.md)和[训练数据说明](training/README.md)。

## 从源码验收

```bash
cd /home/su/aircraft_detection
make review
```

命令按顺序运行单元测试、检查 Compose、构建独立的 review 镜像，再运行动态、边界和 Gazebo 三套验收。全部通过时退出码为 0。正在运行的服务和发布镜像保持原样。首次在其他主机使用请先看[安装手册](docs/operations.md)。

打开[最近一次仿真报告](reports/runs/latest/index.html)，可查看逐帧真值与估计、各场景误差和故障响应。WSL 下可用 `explorer.exe reports/runs/latest` 浏览结果目录。每次仿真保留 UTC 时间命名的独立目录。构建失败时 latest 仍指向上次完成的仿真，请核对终端打印的运行目录。

## 持续观察已发布版本

```bash
make up
make status
sudo -n docker compose logs -f gazebo
```

Ctrl+C 退出日志。需要停机时执行 `make down`。容器 healthy 表示心跳正常，另需查看 state 为 VALID 且 angle_deg 接近静态真值 20°。

## 审查路径

| 入口 | 内容 |
| --- | --- |
| [架构与验收](docs/review.md) | 从数据流定位源码、测试场景和判定条件 |
| [部署运维](docs/operations.md) · [部署计划](docs/deployment-plan.md) | 安装、发布、回退、接入真实雷达 |
| [一期计划](docs/一期可行性与实施计划.md) · 本机调研原件 `docs/references/` | 现场验证范围与候选方案 |
| [ROS 源码](ros_ws/src/) | 接口包和感知包，含启动文件、参数和 Gazebo 世界 |
| [测试](tests/) · [验收工具](tools/) | 单元测试、容器编排与离线报告 |
| [部署](deploy/) | 启动脚本、systemd 单元、离线制品与用户级安装工具 |
| [历史基线](reports/baseline/) · [早期实验](archive/phase1/) | 发布时的验证摘要和早期二维对照代码 |
## 接口

| 话题 | 类型 | 用途 |
| --- | --- | --- |
| `/tug/lidar/points` | `sensor_msgs/PointCloud2` | 仿真点云输入 |
| `/tug/sim/truth` | `tug_interfaces/SimulationTruth` | CPU 仿真姿态和故障真值，供独立评测 |
| `/tug/perception/estimate` | `tug_interfaces/WheelEstimate` | 带输入时间戳的角度、告警、拟合残差和处理时延 |
| `/tug/perception/health` | `tug_interfaces/WheelEstimate` | 40 Hz 心跳，包含等待、有效、不可观测、陈旧和错误状态 |

输出角以无向轴角 `[-90°, 90°)` 表示，无效状态用 NaN。真实雷达的安装、点云时间基准、轮距与尺寸由目标车和目标机型标定。默认实物配置关闭辅助告警阈值，仿真阈值仅用于验证。当前现场验证仍待接入 Mid-360S、ARM64 域控、独立真值及 CAN 提示终端。
