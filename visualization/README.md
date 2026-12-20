# 机坪仿真与 Foxglove 演示

在项目根目录操作。发布镜像 0.2.0 和机坪演示镜像独立运行。首次安装或更新算法后执行 `make visual-build TUG_MIRROR=https://mirrors.tuna.tsinghua.edu.cn`。省略 TUG_MIRROR 使用上游软件源。

## 现场演示顺序

1. 执行 `make visual`。该命令启动 Gazebo、独立 ROS 2 域内的仿真与感知进程、Rosbridge，再对 WebSocket 实际消息做解码检查。
2. 在 Windows Foxglove 中选择 Open connection → Rosbridge → `ws://127.0.0.1:9090`。导入 [apron.json](apron.json) 为新布局。WSL 中用 `explorer.exe visualization` 定位。若布局版本不匹配，按下表选择面板和话题。两个 3D 面板均以 tug_lidar 为显示坐标系。
3. 先看机坪全景及三维模型，再看前视相机和点云。观察外围人员、车辆与作业区域的相对位置。切到无杆夹持构型后检查视线被遮挡时的输出。无有效角时面板应留空或显示 NaN，不能把上一个有效数值当作当前测角。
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
- [scenario.py](apron/scenario.py) 读取 Gazebo Pose_V 的前轮实际姿态，生成独立真值。人员和厢式车沿机位外围移动。历史报告中的 worker、van_edge、van_center 是旧版压力测试窗口。当前正常机坪报告仅使用 clear 和 capture_bay，并检查外围对象的位姿与道路边界。
- [fusion.py](apron/fusion.py) 只订阅相机、雷达中心和雷达估计。通过同一源时间戳配对，按仿真相机 1.05 rad 水平视场、安装高度 0.88 m 和雷达高度 0.49 m 投影两个轮心。两框分类分数均大于 0.70 才保留原始角。processing_ms 只统计雷达处理时间。图像缺失或未确认时不提供融合有效角。
- [compare.py](apron/compare.py) 和 [audit.py](apron/audit.py) 独立配对真值，最大偏差 30 ms。所有输入就绪后记录 32 秒仿真时间，去掉两端各 1 秒。以点云为索引保留无效帧、缺失、时间差、两路状态、角度和误差。离线页面每 0.5 秒抽取原图和确认图，曲线包含全部审查帧。原始 MCAP 可另行回放。
- [内部判据](apron/gates.py) 要求至少 298 帧，正常窗口至少 100 帧且确认比例达到 85%，全场确认角最大误差不超过 1.5°。无杆夹持构型要求每帧两路均输出不可观测，同时校验隔板区域的实际点云回波。另查时间配对、真值变化、人员干扰、来源一致性及重复帧。结果目录中的 SHA256SUMS 支持文件变更核对，无法证明采集者身份。
- [训练说明](../training/README.md) 记录训练输入、挑战样本及数据来源。人工建模的几何和仿真相机存在共同假设。未验证机型尺寸、轮胎磨损、天气、相机畸变、真实行人识别、碰撞动力学和装车精度。

Rosbridge 仅绑定本机，具备发布和调用服务的能力。请勿转发至公网或实车网络。

## 详细机坪场景

`make visual` 默认加载详细机坪。机身和机翼由构型截面生成连续曲面网格。全景相机为 1280×720，画面包含机位标线、服务车道、混凝土板缝、航站楼、登机桥和灯杆。飞机、牵引车和车辆造型为工程示意，尺寸未按真实机型或机场现场图纸标定。

近侧行人横穿视野并用双段腿和手臂摆动模拟行走。另一名行人在服务通道一侧巡走。步态采用运动学驱动，足底接触与身体受力未经验证。行人模型参与 Gazebo 渲染和传感器遮挡。

`make visual APRON_SCENE=fixture` 加载简化场景。训练采集仍使用简化场景。验收目录同时保存生成的 SDF 和 OBJ 网格，可将 `apron-portable.sdf` 与 `apron-meshes/` 一起移动。Foxglove 三维面板使用同一批机身、机翼网格，地面铺装和画面光照以全景相机为准。

## 有杆与无杆构型

- `make visual TOW_CONFIG=towbar` 启动有杆测角。有杆车和客机使用可溯源网格。车辆走机位旁的双向服务道路，经远离机位的回转区循环。两名工作人员各自在作业区外按不同的相位和速度移动。用 `SCENE_SEED=317` 可复现实例化的另一组路线与轮角变化。
- `make visual TOW_CONFIG=towbarless` 启动前轮已被夹持并抬起的静态工况。夹持舱遮挡当前传感器位置。前轮真值固定为 0°，验收项为有效角拒绝及隔板激光回波。该模式显示的是对接后的几何状态，尚未验证夹持动作、车辆牵引运动和测量位置重新标定后的精度。
- 机位布局参考机位边界、服务道路与保障设备的关系。现场规则参见[阿布扎比机场机坪驾驶手册](https://adairports.ae/english/media/AUH%20Airside%20Driving%20Regulations_tcm8-41091.pdf#page=28)和[ICAO 机场规划手册示例](https://www.bazl.admin.ch/dam/de/sd-web/54hjzEF8T3Js/9184_p1_cons_en.pdf#page=120)。本场景采用通用机位几何。
- 详细资产、尺寸变换与许可证见[资产台账](apron/assets/README.md)。行人使用关节分段模型与两段腿反解，脚掌在支撑相保持固定高度。鞋底与身体动画仍待实拍步态标定。试验性的蒙皮人物导入存在失真，当前 Gazebo 演示保留可验证的关节模型。

### 看相机识别效果

图像识别采用 NumPy 实现的二分类逻辑回归。训练权重是 [wheel.json](apron/wheel.json)，用于判断激光雷达投影到图像上的两个机轮候选区域。候选区来自激光雷达拟合的轮心和轮角。输入是 12×16 灰度图和胎面亮度特征。两个分数均须高于 0.70，融合节点才发布有效角。尚未集成深度学习检测器或行人检测器。

Foxglove 的图像面板查看 `/tug/camera/front` 和 `/tug/camera/recognition`。后者叠加候选框、分数和确认状态。同步看 `/tug/perception/estimate` 和 `/tug/fusion/estimate` 可区分雷达候选缺失与相机未确认。离线审查页也可在原图和识别叠加图之间切换。
