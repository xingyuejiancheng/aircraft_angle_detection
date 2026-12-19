# 机坪仿真与 Foxglove 演示

在项目根目录操作。发布镜像 0.2.0 和机坪演示镜像独立运行。首次安装或更新算法后执行 `make visual-build TUG_MIRROR=https://mirrors.tuna.tsinghua.edu.cn`。省略 TUG_MIRROR 使用上游软件源。

## 现场演示顺序

1. 执行 `make visual`。该命令启动 Gazebo、独立 ROS 2 域内的仿真与感知进程、Rosbridge，再对 WebSocket 实际消息做解码检查。
2. 在 Windows Foxglove 中选择 Open connection → Rosbridge → `ws://127.0.0.1:9090`。导入 [apron.json](apron.json) 为新布局。WSL 中用 `explorer.exe visualization` 定位。若布局版本不匹配，按下表选择面板和话题。两个 3D 面板均以 tug_lidar 为显示坐标系。
3. 先看机坪全景及三维模型，再看前视相机和点云。人员和车辆从视野中穿过时，观察相机能否确认双轮。无有效角时面板应留空或显示 NaN，不能把上一个有效数值当作当前测角。
4. 运行 `make demo-record` 录制 35 秒墙钟时间的 ROS 2 MCAP。可直接在 Foxglove 打开录制文件并导入同一布局。执行 `make demo-check BAG=reports/runs/demo-时间戳` 可离线解码并从原始点云与图像重算角度和确认状态。该文件包含图像、点云、模型、真值、估计与仿真时钟。独立执行 `make apron-audit` 进行另一次同步验收，打开其输出目录中的 index.html 看逐帧结果。这两次运行时间窗不同。
5. 用 `make visual-stop` 停止。切换 `VIS_MODE=cpu make visual` 运行旧 CPU 序列并导入 [foxglove.json](foxglove.json)。用 `VIS_MODE=gazebo make visual` 回到旧静态夹具。执行 `make visual` 恢复机坪模式。

| 面板 | 话题 | 来源 |
| --- | --- | --- |
| 三维全景 | /tug/sim/scene | 从实体几何和 Gazebo 实际位姿生成的 MarkerArray，仅展示 |
| 全景相机 | /tug/camera/overview | Gazebo 旁观相机，详细机坪为 1280×720 |
| 激光点云 | /tug/lidar/points | GPU LiDAR，801×24，10 Hz（机坪配置） |
| 识别图 | /tug/camera/recognition | 640×360 车载图像与双轮候选框。可与 /tug/camera/front 原图对照 |
| 雷达原始角 | /tug/perception/estimate.angle_deg | 点云几何拟合结果 |
| 角度、误差和实时数值 | /tug/audit/comparison.vector | x 为实测模型真值，y 为相机确认后的雷达角，z 为 y 减 x 并按 180° 周期归一化，单位为度 |
| 失效分析 | /tug/fusion/estimate 和 /tug/perception/health | 前者为逐帧门控结果，后者只反映雷达心跳 |

## 审查与复现

- [world.py](apron/world.py) 定义场景几何。飞机、牵引车和牵引杆静止，轮组运动与穿越干扰由 [motion.py](apron/motion.py) 独立驱动。默认转速指令上限 8°/s。示例 `SCENE_SEED=317 SLEW_DEG_S=12 make visual`。种子决定场景指令序列，渲染、传感器噪声与调度仍会变化。激光测距配置标准差 0.004 m，RGB 高斯噪声配置标准差 0.012。具体分布尚未与实机标定。
- [scenario.py](apron/scenario.py) 读取 Gazebo Pose_V 的前轮实际姿态，生成独立真值。人员和厢式车是几何遮挡物。worker、van_edge、van_center 是按实测横向位置定义的干扰窗口，不能当成检测类别或逐像素遮挡比例。窗口内的实体允许穿越牵引杆，属于传感器压力测试。
- [fusion.py](apron/fusion.py) 只订阅相机、雷达中心和雷达估计。通过同一源时间戳配对，按仿真相机 1.05 rad 水平视场、安装高度 0.88 m 和雷达高度 0.49 m 投影两个轮心。两框分类分数均大于 0.70 才保留原始角。processing_ms 只统计雷达处理时间。图像缺失或未确认时不提供融合有效角。
- [compare.py](apron/compare.py) 和 [audit.py](apron/audit.py) 独立配对真值，最大偏差 30 ms。所有输入就绪后记录 32 秒仿真时间，去掉两端各 1 秒。以点云为索引保留无效帧、缺失、时间差、两路状态、角度和误差。离线页面每 0.5 秒抽取原图和确认图，曲线包含全部审查帧。原始 MCAP 可另行回放。
- [内部判据](apron/gates.py) 要求至少 298 帧，正常窗口至少 100 帧且确认比例达到 85%，全场确认角最大误差不超过 1.5°。车辆中央窗口至少 4 帧，两路均应输出不可观测。另查时间配对、真值变化、人员干扰、来源一致性及重复帧。结果目录中的 SHA256SUMS 支持文件变更核对，无法证明采集者身份。
- [训练说明](../training/README.md) 记录训练输入、挑战样本及数据来源。人工建模的几何和仿真相机存在共同假设。未验证机型尺寸、轮胎磨损、天气、相机畸变、真实行人识别、碰撞动力学和装车精度。

Rosbridge 仅绑定本机，具备发布和调用服务的能力。请勿转发至公网或实车网络。

## 详细机坪场景

`make visual` 默认加载详细机坪。机身和机翼由构型截面生成连续曲面网格。全景相机为 1280×720，画面包含机位标线、服务车道、混凝土板缝、航站楼、登机桥和灯杆。飞机、牵引车和车辆造型为工程示意，尺寸未按真实机型或机场现场图纸标定。

近侧行人横穿视野并用双段腿和手臂摆动模拟行走。另一名行人在服务通道一侧巡走。步态采用运动学驱动，足底接触与身体受力未经验证。行人模型参与 Gazebo 渲染和传感器遮挡。

`make visual APRON_SCENE=fixture` 加载简化场景。训练采集仍使用简化场景。验收目录同时保存生成的 SDF 和 OBJ 网格，可将 `apron-portable.sdf` 与 `apron-meshes/` 一起移动。Foxglove 三维面板使用同一批机身、机翼网格，地面铺装和画面光照以全景相机为准。
