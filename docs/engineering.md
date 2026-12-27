# 牵引姿态感知工程导读

[仓库首页](../README.md) · [实施路线与验收条件](roadmap.md) · [试验记录模板](field-run.md)

本分支回答两个工程问题。第一，机轮或主起落架上哪些几何量足以确定方向？第二，当遮挡、标定漂移或时钟异常发生时，系统是否知道自己的角度不可信？当前证据来自仿真和 x86 回放。实车环境下的可用角区、精度、延迟和安全限值均待确认。

## 1　先确定所需角度

在水平投影中，原点取前起落架转向轴地面投影 N。车体固定的 +x 在直牵时指向机尾，面向 +x 的左侧为 +y，+z 向上。从上向下看逆时针为正，换向时不翻转坐标系。

| 量 | 几何意义 | 观测与限制 |
|---|---|---|
| β | 从车体参考轴到机身纵轴 | 左右主支柱定位，必须确认同一飞机和同名几何点 |
| γ | 从车体参考轴到轮架方向 | 当前研究用模拟编码器。真机须校验安装零位、传动比、夹持与打滑 |
| δ | 从机身纵轴到轮架方向 | δ = γ − β，统一方向后按机型实际机械范围处理跨界。任一输入未知，δ 无效 |

例如，β 为 +30°、γ 为 +5° 时，δ 为 −25°。这个算例只说明符号。角度阈值必须来自适用机型和作业程序。

**旧接口的区别。** [WheelEstimate](../ros_ws/src/tug_interfaces/msg/WheelEstimate.msg) 的 angle_deg 是前轮轮轴法线的无向角，范围为 [−90°, 90°)。双前轮可见时可辅助估计 γ。它不能直接表示机身 β，也不能未经解歧和机械标定就用来求 δ。旧接口的 VALID 与新研究中的 CHECKED 属于不同判定。

## 2　按车辆结构选择观测方法

- 无杆抱轮后，先确认夹具锁止以及轮径、举升高度和转向轴偏置。左右同名主支柱位置为 A、B，中点 M=(A+B)/2。对于对称且等纵向位置的构型，机身方向来自 N→M，β=atan2(Mᵧ−Nᵧ,Mₓ−Nₓ)。AB 的法向和机型轴距、轮距提供独立的几何一致性检查。传感器整体偏航仍可能保留这些关系。
- 有杆牵引时，N 不再固定在车体上。应结合牵引杆和连接头的关节角、间隙及几何约束，或只用双支柱法向并用机头侧解歧。当前连续模型面向无杆车。历史有杆结果只覆盖简化几何。
- 单前轮不提供轮心连线。可继续观测主支柱得到 β。γ 需可靠的机构传感器或足够完整的侧壁、轮毂方向特征。单侧主支柱若无法独立证明左右身份，保持拒绝。
- 多个轮架、可转向轮组与左右不对称构型需要独立模板。不得直接连接最近两个轮胎中心。未知机型和无法确认的身份应单独登记为不可用。

## 3　源码与数据流

| 步骤 | 实现 | 核查重点 |
|---|---|---|
| 外形与运动 | [mesh.js](../studies/edge/mesh.js)、[path.py](../studies/edge/path.py)、[generalize.py](../studies/edge/generalize.py) | 依赖同级 xt32 模型。1 ms 积分，后轴与主轮中点无侧滑。挑战轨迹改变轴距、轮距和支柱半径 |
| 合成输入 | [simulate.cpp](../studies/edge/simulate.cpp)、[geometry.hpp](../studies/edge/geometry.hpp) | 逐束最近交点、扫描时序、灰度渲染和故障注入。每帧参考时刻为扫描中点 |
| 估计 | [edge.cpp](../studies/edge/edge.cpp) | 径向与高度筛选、极角聚类、定半径拟合、候选配对、时序补偿和图像复核。估计器不读真值轨迹 |
| 基准 | [datum.hpp](../studies/edge/datum.hpp) | 每台雷达拟合车身不透明横面方向。依赖车体参考面能独立代表底盘方向 |
| 评分 | [score.py](../studies/edge/score.py)、[gated.py](../studies/edge/gated.py) | 用独立记录的仿真位姿计算误差，检查对照组输入是否一致。仿真几何与算法共享假设 |
| 回放 | [dashboard.py](../studies/edge/dashboard.py)、[finalview.py](../studies/edge/finalview.py) | 10 Hz 数据与 2 Hz 抽样图像、点云。无后级记录的场景标记“未单列” |

### 输入记录格式

[原生结构定义](../studies/edge/sensor.hpp) 是本机小端 LP64 二进制回放约定。每帧按 Header、count 个 Return、左右各一幅 1440×1080 Mono8 的顺序读取。即便设备失效，测试流仍保留帧头和图像槽。接入实物前必须另外处理完全无回调的情况。

| 字段 | 约定 |
|---|---|
| index、count | 帧序号、实际回波数。读取器接受 0 到 128000 点 |
| lidarMask、cameraMask | 位 0 表示左侧，位 1 表示右侧，3 表示两路都有 |
| ts、skew、encoder | 秒制源时间、同步偏差秒数、轮架编码器弧度。输出 CSV 的 encoder 已转为度 |
| locked、clockOK | 夹持锁止和同步状态输入。当前模拟没有从受力信号独立识别打滑 |
| x、y、z、t | 米制车体系坐标和相对扫描中点的秒数。去畸变时检查时间方向和是否已补偿 |
| ring、side、intensity | 1–32 通道、左 +1 / 右 −1、模拟强度 |

不能把 PCAP 直接送入 edge。生产接口还需协议版本、字节序、长度、标定标识、时间映射和有效性校验。建议为机身姿态单独定义 ROS 消息，分别携带 β、γ、δ、各自有效位、时间戳、坐标系、来源和拒绝原因。此消息尚未实现。

### 输出如何判断

1. raw 是未做运动补偿的 β 对照值。estimate 是使用历史角速度补偿后的 β 候选。二者可用于诊断。
2. state=CHECKED 表示通过当前联合检查，checked 为对应 β，delta 用本帧编码器角减 checked。两个支柱特征可能由同一相机覆盖，匹配数不代表独立传感器数量。
3. guard 对车身基准另外判断。PASS 表示两侧可拟合且偏航未超试验门槛，DRIFT 表示偏移，NO_REF 表示至少一侧缺少可信参考。仅当 checked 有限且 guard 为 PASS 时，guarded 才有值。
4. **delta 列在基准检查前生成。** 当 guarded 无效或 γ 缺少可信证据时，禁止把有限的 delta 当作最终轮架角。当前程序没有单列通过全部检查后的 δ。即便 guarded 有值，仍要关注基准共同移动的负例。

| 状态 | 首先检查 |
|---|---|
| UNLOCKED、UNSYNCED、FROZEN | 锁止位、时钟质量、绝对时差是否超过 5 ms、源时间是否推进 |
| NO_LIDAR、ONE_LIDAR、NO_CAMERA | 驱动心跳、设备掩码、包序号、曝光触发及网络拥塞 |
| NO_PAIR | 先看 pts 和 legs，再看机型、遮挡、初始朝向及点云时基 |
| UNVERIFIED | 检查 visible、matched、边缘位置、眩光和对比度 |
| DISAGREE | 比对 residual、图像与雷达外参和时间偏差。这里的 residual 是图像角偏差量，区别于旧接口的 residual_m |
| CHECKED | 继续检查 calL、calR、guard、guarded 和独立真值。状态只记录代码首先命中的分支 |

## 4　复现与排障

在有仓库权限的环境使用独立检出目录。完整运行会重写若干 CSV，并保留体积较大的中间文件。先保存提交号和未修改的评分表。

```bash
git clone --branch study/main-gear-heading --single-branch https://github.com/xingyuejiancheng/aircraft_angle_detection.git
cd aircraft_angle_detection
git rev-parse HEAD
git status --short
```

- 首次接手按 [edge 复现步骤](../studies/edge/README.md) 跑十帧。使用仓库内 expected.csv 。board.sh 比对 frame、pts、state、guard 及 estimate 的差值，未覆盖全部字段。上板时保持同一份 demo.bin 与代码版本。
- 完整试验从 studies/edge 运行 bash all.sh。成功后本地打开 replay.html。完整脚本故意包含失败场景，退出码 0 表示脚本完成和预设断言通过。核对 scores.csv 及 guard_scores.csv 的具体行后才可判断性能。
- 若遇到模型缺失，确认同级 [xt32](../studies/xt32/README.md) 存在。若场景帧数断言失败，先检查 RAW 所在磁盘、上游 sim 和 edge 的退出码。不要把不同提交产生的帧记录拼在一起。
- [主机计时](../studies/edge/host.txt) 是 x86_64 的内存缓存回放。ms 是感知核心时长，vision_guard_ms 含视觉、状态和基准环节。皆未覆盖全部 SDK 和传输。RK3588 实测要求见[任务 B1](roadmap.md)。

## 5　如何审查结果

[评分表](../studies/edge/scores.csv) 的每一列按 raw、estimate、checked 区分层次。[后级复验](../studies/edge/guard_scores.csv) 才统计 guarded。n 指该层输出帧数，bad 是其中绝对误差大于 1.5° 的数量，p95 与 max 只统计有输出的帧，gap_s 是最长连续无输出时间。空误差列表示没有样本。1.5° 仅为研究评分门槛。

| 建议顺序 | 要比较的记录 | 结论边界 |
|---|---|---|
| 运动补偿 | normal 的 raw 与 estimate | 283/300 到 300/300，补偿后的 P95 为 0.0656°。这是同一组回波 |
| 相机配置 | normal、wide、revised 的 checked | 201、272、300 帧通过。镜头、安装角和画面余量一起变化，不能单独归因于焦距 |
| 遮挡 | stress、wideStress、holdout | 同一轨迹的光学对照。holdout 仍有 0.9 秒连续拒绝，名称不等于独立实车留出集 |
| 换轨迹 | challenge、extra | 231/300 到 277/300。后者参考前者选镜头，须重新留出数据验证 |
| 共偏与环境 | alt_shared、alt_wet、alt_night、ref_moved | 基准能拦住部分共偏也会导致不可用。基准一起移动时仍会放行错误角度 |

同一场景相邻帧、相同点云的重放和调参对照都存在相关性。禁止把各表帧数直接相加推断现场事故率。每个异常事件按[现场模板](field-run.md)附上版本、原始输入、首次错误、拒绝及恢复时刻。
