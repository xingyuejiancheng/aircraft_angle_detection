# 01 ｜选型依据和试验前约定

本阶段的决策是能否进入一车一机型的仪器化台架，不采购整批设备，不向车辆写控制指令。先验证无杆抱轮已锁止条件下车体对机身的有向水平夹角 β。直牵时车体系 x 从前轮转向轴地面投影指向机尾，y 为面对 +x 的左方，z 向上。δ = wrap(γ−β) 还需要独立观测轮架朝向 γ。不能由 β 代替。所有尺寸单位 m，角度 °。

## 依据与约束

* [Airbus A320 AC 2024-06，起落架足印图 p.357](https://www.aircraft.airbus.com/sites/g/files/jlcbta126/files/2024-06/AC_A320_0624.pdf#page=357) 提供 A320-200 量级轴距 12.640、轮距 7.590。只采用这两项。装载状态、支柱参考点、具体改型与允许角度必须查对应受控资料。机场规划手册不能授权牵引。
* [Goldhofer PHOENIX 系列](https://www.goldhofer.com/fileadmin/downloads/BRO_AT/EN/BRO_PHOENIX-Family_EN.pdf) 用作无杆车结构调研入口。没有指定车辆 CAD，因此下述车身、托盘、举升、支架均为设计包络，不能用于钻孔。
* [SAE ARP4853D](https://saemobilus.sae.org/standards/arp4853d-design-specification-towbarless-tow-vehicles) 与 [ARP5283B](https://saemobilus.sae.org/standards/arp5283b-nose-gear-towbarless-tow-vehicle-basic-test-requirements) 分别为无杆车设计和基础试验依据。本次只核对公开范围。项目启动时由适航与运营负责人取得现行全文、适用地区要求、机型 AMM ATA 09 和车辆厂家允许组合，逐条建符合性矩阵。不得外推到有杆车或其他组合。
* [Livox Mid-360S 规格](https://www.livoxtech.com/mid-360s/specs) 360×59，垂直 −7 至 52，20 万点/s，典型 10 Hz，10 m 处精度指标 ≤2 cm (1σ)，100 BASE-TX、PTPv2、9–27 V、6.5 W、IP67、−20 至 55°C。优点是接口简单且项目已有接入计划。按均匀角密度估算，13 m 处 0.26×1 m 目标每帧约 5 点/台。不能用标称量程推断识别率。
* [Ouster OS1](https://ouster.com/products/hardware/os1) 及 [Rev7 手册](https://static.ouster.dev/sensor-docs/hw_user_manual_OS1/hw_common_sections_OS1/os1-overview.html) 作为高密度对照，询价锁定 128 线、45° 垂直均匀版本及 2048×10 模式。点密度更高，网络、成本和装车负担增加。使用均匀栅格代理，真实束角和采样相位必须读取序列号对应 metadata。两档仿真均不代表厂商实测。
* [Basler a2A1920-51gmPRO](https://www.baslerweb.com/en-us/shop/a2a1920-51gmpro/) IMX392、2.3 MP、GigE、最高 51 fps。用于记录独立机身特征，不能假设夜雨仍然可用。单目仅见一段无纹理圆柱时方向不唯一，禁止输出独立确认。毫米波备选用于存在性检测，未验证散射中心偏移前不用来定位支柱。编码器只能观测机械关节，单独不能观测机身。
* 方法可追溯到 [距离邻域连通分量](https://pointclouds.org/documentation/tutorials/cluster_extraction.html)、[几何最小二乘](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html) 和有向刚体变换。目标识别不使用类别真值。仿真几何与检测模板共享先验，须另测错模板。

## 先定试验，再看结果

1. 变量为传感器采样密度及安装位置。低位、中位、高位三组，左右对称，两台水平安装。全车不动，飞机绕前轮参考点相对旋转，−75 到 75 每 15°，每角 3 个种子作筛选。±75 仅为压力测试。每档按输出内误差大于 1.5° 的数量升序、正确输出数降序、P95 升序选位。高密度档进入留出验证，低密度档保留对照。
2. 留出验证使用新种子、交错角度，覆盖单前轮、不同轮组、干扰、遮挡、错模板、稀疏、共同标定偏移、单机掉线、完全断流和有杆模式。单独做时间变化序列。禁止按测试真值纠正输出。
3. 工程筛选目标为清晰场景输出率 ≥95%，输出绝对误差 P95 ≤1.5°，所有工况零次误差 >1.5° 的输出，断流必须拒绝。未输出帧保留在分母。每个条件单列，任一失败禁止据此进入控制。数值仅为研究门槛，不能替代整车风险分析。小样本不能证明低失效率。
4. 先交付离线首回波和几何估计，再以实测点云替换输入，随后接 ROS 2、硬件在环和封闭试验。未覆盖的动态、气象和机械风险在交接清单登记。
