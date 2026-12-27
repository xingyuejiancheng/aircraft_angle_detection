# 飞机牵引车感知工程

本项目研究飞机牵引时的角度测量。接近前轮时，可以从双轮点云估计滚动方向。无杆车抱轮后前轮可能被夹具挡住，此时从左右主起落架估计机身方向，再结合轮架传感器推算转向角。

**当前阶段为离线仿真与台架准备。** 研究分支 `study/main-gear-heading` 保留 ROS 2 发布基线并提供独立的双雷达、双相机实验。尚未完成 RK3588 整链实测、实际飞机验证或安全功能批准。请勿将研究输出直接用于车辆转向、制动或前起落架超转保护。

## 从哪里开始

| 目的 | 建议入口 |
|---|---|
| 了解角度定义、算法、数据字段和故障定位 | [工程导读](docs/engineering.md) |
| 安排下一阶段研发、采购和验收 | [实施路线与任务清单](docs/roadmap.md) · [试验记录模板](docs/field-run.md) |
| 查看三维模型和点云 | 打开 [XT-32 单文件预览](studies/xt32/preview.html)，在 GitHub 下载原文件，用桌面浏览器打开 |
| 重现连续牵引与故障回放 | 按 [edge 说明](studies/edge/README.md) 跑十帧快速检查或完整重建，生成本地 replay.html |
| 复核测试证据 | [分层评分](studies/edge/scores.csv) · [车体基准复验](studies/edge/guard_scores.csv) · [网络压力](studies/edge/network.csv) · [主机计时](studies/edge/host.txt) |
| 运行 ROS 2 前轮检测与 Gazebo 验收 | [源码审查](docs/review.md) · [安装与运维](docs/operations.md) · 下文的 make 命令 |

## 哪个量能用来回答问题

| 问题 | 观测量 | 必要条件 |
|---|---|---|
| 前轮相对牵引车朝向哪里 | ROS 2 的 WheelEstimate.angle_deg | 双前轮有足够可见点。结果是无向轴角 |
| 飞机相对牵引车偏转多少 | β，机身纵轴相对车体参考轴 | 主起落架身份正确、几何模板与坐标标定有效 |
| 前轮相对飞机转了多少 | δ = γ − β，γ 为已校准的轮架相对车体角 | 必须确认轮架方向、锁止、零位、时间同步和夹具滑移状态 |

缺少 γ 时不能用 β 代替 δ。离线程序中的 `checked` 和 `delta` 在车体基准检查前生成。评审必须继续检查 `guard`、`guarded` 与独立真值。

## 研究进展与当前风险

1. [二维主起落架研究](docs/main-gear-study.md) 验证轮距配对、前轴位置约束和错误目标。单侧身份不明确时拒绝输出。
2. [三维方案对比](studies/rig3d/README.md) 研究采样密度、安装位置和遮挡。[XT-32 研究](studies/xt32/README.md) 给出模型来源、硬件候选、名义扫描时序和相机投影。
3. [连续牵引试验](studies/edge/README.md) 加入车辆运动学、历史角速度补偿、双路灰度图、锁止与同步异常和独立车身参考。模型借用 A320 与 PHOENIX 量级参数，实际尺寸和适配范围仍需厂家确认。

4 mm 双相机方案在正常工况下有 300/300 帧通过图像复核，换轨迹和起落架几何后为 231/300，最长连续拒绝 4 秒。低照度工况 0/100 帧通过。基准随传感器一起偏移的试验中，仍有 40/45 帧错误放行。这些结果来自不同试验条件，不能用正常工况的精度推断现场可靠性。

**下一步先完成**一车一机型适用范围确认、独立真值与基准设计、RK3588 只读采集和断流测试。随后用真实同步点云、原图及机构信号校准仿真。[路线图](docs/roadmap.md)列出各项输入、依赖、交付和停止条件。

## ROS 2 前轮检测基线

当前 [VERSION](VERSION) 为 0.2.0，使用 ROS 2 Jazzy。以下命令在配置好 Docker 的项目根目录执行。它们验收 ROS 工程，连续牵引研究另用 `studies/edge/all.sh`。

### Foxglove 实时可视化

执行 `make visual`，在 Foxglove 使用 Rosbridge 连接 `ws://127.0.0.1:9090`。首次构建、导入布局及切换 Gazebo 见[可视化说明](visualization/README.md)。 机坪验收用 `make apron-audit`，录制回放用 `make demo-record`，训练复现用 `make train-wheel`。

评审时参见[机坪联合仿真审查记录](docs/apron-review.md)和[训练数据说明](training/README.md)。

### 从源码验收

```bash
make review
```

命令按顺序运行单元测试、检查 Compose、构建独立的 review 镜像，再运行动态、边界和 Gazebo 三套验收。全部通过时退出码为 0。正在运行的服务和发布镜像保持原样。首次在其他主机使用请先看[安装手册](docs/operations.md)。

打开本机生成的 `reports/runs/latest/index.html`，可查看逐帧真值与估计、各场景误差和故障响应。WSL 下可用 `explorer.exe reports/runs/latest` 浏览结果目录。每次仿真保留 UTC 时间命名的独立目录。构建失败时 latest 仍指向上次完成的仿真，请核对终端打印的运行目录。

### 持续观察已发布版本

```bash
make up
make status
sudo -n docker compose logs -f gazebo
```

Ctrl+C 退出日志。需要停机时执行 `make down`。容器 healthy 表示心跳正常，另需查看 state 为 VALID 且 angle_deg 接近静态真值 20°。

### 审查路径

| 入口 | 内容 |
| --- | --- |
| [架构与验收](docs/review.md) | 从数据流定位源码、测试场景和判定条件 |
| [部署运维](docs/operations.md) · [部署计划](docs/deployment-plan.md) | 安装、发布、回退、接入真实雷达 |
| [一期计划](docs/一期可行性与实施计划.md) · 本机调研原件 `docs/references/` | 现场验证范围与候选方案 |
| [ROS 源码](ros_ws/src/) | 接口包和感知包，含启动文件、参数和 Gazebo 世界 |
| [测试](tests/) · [验收工具](tools/) | 单元测试、容器编排与离线报告 |
| [部署](deploy/) | 启动脚本、systemd 单元、离线制品与用户级安装工具 |
| [历史基线](reports/baseline/) · [早期实验](archive/phase1/) | 发布时的验证摘要和早期二维对照代码 |

### 接口

| 话题 | 类型 | 用途 |
| --- | --- | --- |
| `/tug/lidar/points` | `sensor_msgs/PointCloud2` | 仿真点云输入 |
| `/tug/sim/truth` | `tug_interfaces/SimulationTruth` | CPU 仿真姿态和故障真值，供独立评测 |
| `/tug/perception/estimate` | `tug_interfaces/WheelEstimate` | 带输入时间戳的角度、告警、拟合残差和处理时延 |
| `/tug/perception/health` | `tug_interfaces/WheelEstimate` | 40 Hz 心跳，包含等待、有效、不可观测、陈旧和错误状态 |

输出角以无向轴角 `[-90°, 90°)` 表示，无效状态用 NaN。真实雷达的安装、点云时间基准、轮距与尺寸由目标车和目标机型标定。默认实物配置关闭辅助告警阈值，仿真阈值仅用于验证。该基线原计划接入 Mid-360S、ARM64 域控、独立真值及 CAN 提示终端。主起落架研究另以双 PandarXT-32 为候选，二者的扫描模型不能互换。
