# 通用双发窄体客机外观

上游为 [tevy Twin-Jet Airliner v1](https://tevy.dev/models/narrowbody-airliner)，页面列明 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。外形长约 38.17 m、翼展 35.27 m、高 11.75 m。此网格用于展示和模拟遮挡，不能作为特定机型的尺寸、适航或标定依据。

| 原始文件 | 目标用途 | 输出三角形数（含背面） |
| --- | --- | ---: |
| [LOD0](https://tevy.dev/models/narrowbody-airliner/v1/lod0.glb) | Gazebo 传感器渲染 | 92,214 |
| [LOD2](https://tevy.dev/models/narrowbody-airliner/v1/lod2.glb) | Foxglove 场景几何 | 7,555 |

原 GLB 的前轮胎中心在 Z 约 12.05 m 处。转换依照世界变换将 glTF 顶点映射为仿真坐标 `(17.05 - Z, -X, Y)`，机头朝向 −X，前轮中心落在 X=5 m 处。转换时排除整个 `gear_nose_mesh`，保留主起落架和前轮舱门。独立的 `nose_gear` 模型继续提供仿真双轮、姿态及转动，尺寸取项目仿真参数。网格未包含飞机动力学、部件运动或物理碰撞模型。

为避免 Gazebo 背面剔除造成发动机和主轮透明，对原双面材质及短舱补充反向三角面。转换脚本按材质合并，保留三角面与变换后的法线，简化为两档共享的 19 种颜色并加深驾驶舱玻璃。Foxglove 显示低面数模型，在发动机、舱窗等位置会与传感器图像有差异。两档均为离线 gzip 压缩 OBJ。原始 GLB 及解压后各 OBJ 的 SHA-256 见 [清单](manifest.json)。启动时校验解压后的 OBJ。

## 复现

在本目录执行以下命令。需安装 Node.js 和 npm。仅重新转换时需要联网。

```bash
asset_dir="$PWD"
work=$(mktemp -d)
cd "$work"
npm install --ignore-scripts @gltf-transform/core@4.5.1 @gltf-transform/extensions@4.5.1 meshoptimizer@1.3.0
for lod in lod0 lod2; do
  curl -fSL "https://tevy.dev/models/narrowbody-airliner/v1/$lod.glb" -o "$lod.glb"
done
mkdir output
node --input-type=module - "$PWD" "$PWD/output" < "$asset_dir/convert.mjs"
diff -u "$asset_dir/manifest.json" output/manifest.json
```

脚本先核对 GLB 哈希，再执行转换。比较清单可以排除 gzip 封装差异造成的影响。
