# 机坪 04 ｜国产双雷达 + 无杆牵引车

[下载单文件预览](preview.html)（GitHub 文件页 Download raw file，保存后浏览器打开）。不需要服务器，首帧是 20° 双雷达。点击「起落架」「点云叠加」，再切到「转弯」或「共同偏装」。每个预设取第一组种子，页面底部汇总全部种子。CSV 导出含 x,y,z 米、左右标识 +1/−1、扫描起始后的秒数和通道号。OBJ 导出零角、米制、Z 向上，两对象分别为 aircraft 和 tractor，不含着色材质。用 Blender 导入时选 Z Up，核对轴距，并以世界原点为旋转中心。

![整机](start.svg)
![近景](cloud.svg)

## 资料与几何

* [Airbus A320neo](https://www.aircraft.airbus.com/en/aircraft/a320-family/a320neo) 的长 37.57 m、翼展 35.80 m 和 [A320 AC 足印图](https://www.aircraft.airbus.com/sites/g/files/jlcbta126/files/2024-06/AC_A320_0624.pdf#page=357) 的 12.64 m 轴距、7.59 m 轮距作为比例参考。多段变截面机身、后掠翼、翼梢、尾翼、短舱、挂架、轮毂和支柱均自行构建。未锁定发动机选型和装载状态，不是特定机号的 CAD。
* [Goldhofer PHOENIX AST-2P/X 数据表第 1–2 页](https://www.goldhofer.com/fileadmin/downloads/BRO_AT/Data_Sheets/DS_PHOENIX_AST-2P-X_EN-met_A4.pdf) 列有 A320 系列，取无 GPU 长 7.850 m、宽 3.500 m 和前后轮距 2.865/3.095 m 为基准。驾驶室、车轴纵向位置、托盘、开口及举升量为估算。车轮和灯具局部突出。适配须厂家确认。
* 查到 [第三方前轮模型](https://sketchfab.com/3d-models/a320-nose-landing-gear-nlg-3d-model-fbx-72c4070f217e48f2a0941d8df1f425f2) 与 [牵引车打印模型](https://www.cgtrader.com/3d-print-models/hobby-diy/hobby-accessories/goldhofer-phoenix-towbarless-tractor)，无法确认整套工程精度及再分发授权，未使用其文件。
* 共 4,808 个三角面（不含障碍车）。外形与测距共用网格，射线另加地面并排除雷达本体，路标、阴影仅作显示。坐标原点为前轮转向轴地面投影，直牵 x 指向机尾，左正 y，z 向上。飞机整体绕 z 相对旋转，前轮未与机身解耦，不能评价夹具运动、机械净空或前轮超转。机轮门、斜撑、油管、压缩量、坡度及车体滚俯仍需实测。静态抱轮仅用于视线研究。

## 扫描实现与结果

[禾赛 PandarXT 手册](https://www.hesaitech.com/wp-content/uploads/2024/12/PandarXT_User_Manual_X01-en-240930-1.pdf) §1.4、附录 A、B.4。额定 32 通道、+15° 至 −16°，10 Hz、2000 列/圈、0.18°、单首回波。每列 50 μs，第 n 束延迟 1.512(n−1)+0.368 μs，每束更新水平角和运动姿态。左右扫描相位由种子决定。三角形树做最近相交。研究截距 32 m，距离噪声 σ=2 cm，常规独立丢点 5%，压力测试 65%。无序列号校正表、光束发散、入射角反射率、雨雾、多径、时间漂移或实际 UDP。与真实雷达相似的是采样几何及名义时间结构，未证明点云统计一致。Mid-360S 的非重复轨迹不能用本模型代替。

双雷达光心 (0.99, ±1.47, 1.34) m，零姿态，车架两侧托臂上方。模型坐标仅供打样。按 ±60° 间隔 20°、每角三相位，沿用 [上一阶段估计器](../rig3d/study.py) 的高度裁剪、连通分量、圆拟合、轮距与前轴约束，输入无材质标签。β 是车体相对机身的角度量，符号取机身纵轴相对车体逆时针为正。每帧以扫描中点作真值。1.5° 仅为研究门槛。

|工况|合格 / 超差 / 拒绝|最大输出误差|
|---|---|---|
|左单机|21 / 0 / 0|0.029°|
|双机|21 / 0 / 0|0.017°|
|双机丢点 65%|21 / 0 / 0|0.046°|
|双机转弯 12°/s|13 / 0 / 8|0.319°|
|固定障碍车|15 / 0 / 6|0.026°|
|两机共同偏航 +2°|0 / 5 / 16|1.883°|

[基准记录](results.csv) · [配对复验](paired.csv) · [相机投影](camera.csv)

* 配对复用同一批回波，障碍车中心 (6,1.8,1.18) m。左机 9、右机 12、合并 15 帧有效。0° 时仍两侧不足。双机增加覆盖，同时仍有盲区。
* 转弯 100 ms 内跨 1.2°，以 Rz(ω×(0.05−t)) 将点校至扫描中点。输入假设 10°/s 和理想 12°/s 都恢复至 21 帧，最大误差分别 0.0665°、0.0251°。理想值利用场景设定，仅为上限。未实现在线相对角速度测量。车体 IMU 单独不能给出飞机相对角速度。待用连续帧估计与独立双刚体真值对照。
* 双偏航仍有 5 次危险误有效。需保留独立车体系基准、安装复测、夹持状态及独立姿态核验。未集成到车辆控制。
* 相机按针孔模型每 5° 取样。光心 (0.99, ±1.47, 1.54) m，外侧第二台高 1.66 m，水平，朝各自外侧。取两根支柱轴线 z=1.90 m 点，入画且首交距参考点不超过 0.17 m 判为几何可见。双机 ±14° 覆盖 9/25（−20 至 +20°），四机 ±14°、±56° 共 23/25（−55 至 +55°），四机 ±18°、±54° 为 21/25。只检测参考点，非整目标覆盖或识别，未建镜头畸变、支架自遮挡或成像噪声。近画幅边缘必须留裕量。

## 中国品牌优先的台架询价单

列明候选型号，不保证所有芯片国产或已满足车载要求。先借双雷达与双相机，外侧相机按角域增加。所有接口需在采购前核实批次和固件。

|项目|建议品牌型号与数量|验证或配置|
|---|---|---|
|激光雷达|禾赛 PandarXT-32 ×2，含原厂接口盒与线束|10 Hz，首回波，读取角度表、校验时间同步、相位和序列号。备选 [览沃 Mid-360S](https://www.livoxtech.com/mid-360s/specs) ×2 仅租测，未淘汰|
|相机|[海康机器人 MV-CS016-10GM](https://www.hikrobotics.com/cn2/source/vision/document/2023/4/13/MV-CS016-10GMGC_20221010.pdf) ×2+选配2|黑白全局快门，1440×1080，3.45 μm，GigE，先 10 Hz 硬触发 Mono8|
|镜头|[海康 MVL-HF0628M-6MPE](https://www.hikrobotics.com/en/machinevision/productdetail/?id=4871) ×每相机1|6 mm、C 口、F2.8，理论水平视场约 45°。锁焦，实测畸变和低照度|
|采集工控机|[研祥 IPC-810E](https://www.evoc.cn/product/show77.html) 机箱 + [EC0-1825](https://www.evoc.cn/productshow94.html) 主板 ×1|台架候选 i7-12700、DDR4 32 GB、Intel I350-T4 网卡。核对散热、电源与 PCIe 通道，非全国产|
|存储|[致态 TiPlus7100](https://www.ymtc.com/cn/products/43.html?cat=41) 2 TB ×1|核对 M.2 或转接，先测持续写入与温度，消费级仅台架|
|交换机|[三旺 MES6400PHR-8GT4XS](https://www.3onedata.com/static/upload/file/20250224/1740395712484636.pdf) 系列 ×1|确认具体后缀、端口与 PTP profile。双雷达与相机分流，四相机原始载荷约 62 MB/s。先独立网口采相机|
|同步与触发|Intel I350-T4 硬件时钟 + linuxptp， [普源 DG1022Z](https://www.rigol.com/zh_CN/dam/jcr%3Ac28bff0b-94f6-4c5d-9dc5-9b8aea1c0346/DG1000Z_DataSheet.pdf) ×1|台架相机同源触发，核验电平和隔离。触发发生器不自动对齐 PTP，须回采边沿并测时差|
|姿态记录|[维特智能 HWT905](https://www.wit-motion.com/product) ×1|仅作车架姿态辅助，确认接口和时间精度，不能作真值|
|机械角度|[西威迪 SAS58 / SAM58](https://www.sividi.cn/607.html) CANopen 系列，按独立关节各1|轴径、联轴器、单多圈与精度待机构图确定。不得假设转台角等于轮角|
|总线|[致远 USBCANFD-200U](https://www.zlg.cn/data/upload/software/Can/USBCANFD-100U_200U_um_V.pdf) ×1|核实 Linux 驱动和监听模式，隔离台架，禁止向实车发送控制帧|
|电源|[普源 DP832A](https://download.rigol.com/en/Manual/DC%20Power%26Loads/DP800/DP800_DataSheet_EN.pdf) ×1 台架双雷达专用|两路分别供电，按铭牌校验启动电流和限流。相机用厂家匹配供电线，机柜另供。未选车载 DC/DC|
|几何真值|[中海达 HTS-820](https://www.hi-target.com.cn/product/optical) ×1 租借|停机测量基准点。单台不能同步测运动中的两个刚体，不作动态真值|

机壳、夹具、载荷监测、锁止和举升信号、车载保险和隔离电源、动态真值系统未定型。需要车架图、车电浪涌范围、接口定义、环境等级及受力上限。厂家批准前仅做台架。与原始车架独立基准复核，确保双雷达未共用可移动标定靶。

## 复现与实测

在本目录运行，Node 24、Python 3.12、NumPy 2.3.5、SciPy 1.17.0、G++ 14。下列编译用于加载上一阶段模块，实际射线计算由 model.js 完成。

```bash
set -eu
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy==2.3.5 scipy==1.17.0
export OPENBLAS_NUM_THREADS=1
g++ -O3 -shared -fPIC ../rig3d/trace.cpp -o trace.so
python benchmark.py
python compare.py
node camera.js > camera.csv
python build.py
```

benchmark.py 生成 assembly.obj 与 results.csv，compare.py 重建相同种子作对照，build.py 合成离线页面。PCAP 标定前在 5/10/13/16/20 m 布置金属支柱、黑色轮胎和斜面，采正视/斜视/部分遮挡、干湿、单机和双机同步原包。每位置至少先采 30 s，按通道和距离对比命中数、连续缺测长度、残差分位数、相位和时钟偏差。按采集日留出验证，锁定扫描参数后再复测动态角。加载真实 CAD 前先替换支柱、轮舱和遮挡外形，并验证单元比例、轴向、网格穿插、夹具轨迹与制动工况。当前结果仅支持样机借测。
