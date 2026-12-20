# 三维模型来源

有杆牵引车基于 [tevy Aircraft Pushback Tug v1](https://tevy.dev/models/pushback-tug)，上游标注 CC0 1.0。Gazebo 使用转换后的 LOD0，Foxglove 使用 LOD2。机身与车辆采用分材质颜色，转换时未带入原 GLB 的照片级纹理。牵引车去掉 GLB 中的固有牵引杆，保留仿真中的独立牵引杆、摄像头和雷达安装。网格按 X／Y／Z 方向分别缩放至 0.72、0.81、0.78，并沿 X 后移 2.62 m 以对齐本项目的传感器位置。转换脚本为 export-tug.mjs。可在临时 npm 工作目录安装 @gltf-transform/core、@gltf-transform/extensions 和 meshoptimizer，复制脚本后依次输入 GLB、目标目录和 high 或 low。

| 固定源文件 | SHA-256 |
| --- | --- |
| [v1/lod0.glb](https://tevy.dev/models/pushback-tug/v1/lod0.glb) | ca034992e2af9fdf42e79cc40c11f4796b338cb52b8b53337ce0ecc17ea28d09 |
| [v1/lod2.glb](https://tevy.dev/models/pushback-tug/v1/lod2.glb) | d247a5a3271cc3ac59bf925b3ae2f2850e36e72efdd4420f792aa5b1c575876e |

通用窄体客机的转换、校验和与模型尺寸见 [客机资产说明](airliner/README.md)。无杆车仍采用按前轮夹持位置设计的示意几何，机制参考 [Goldhofer PHOENIX AST-2 P/X](https://www.goldhofer.com/en/towbarless-tractors/phoenix-p/x) 和 [美国交通部无杆牵引实拍报告](https://rosap.ntl.bts.gov/view/dot/90251/dot_90251_DS1.pdf)。资产用于模拟传感器可见性，实际设备尺寸和夹具运动机构仍需标定。
