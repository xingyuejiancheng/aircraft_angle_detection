# 视觉候选确认

在项目根目录执行 `make train-wheel`。训练在 Docker 内使用 CPU、NumPy 和 PIL，不依赖 CUDA。脚本校验 19 张原始仿真 PNG，按固定随机种子重新训练，逐字节比对权重并测试退化图像。输出候选权重保存在 data/trained.json，线上权重位于 visualization/apron/wheel.json。

[采集脚本](../visualization/apron/sweep.py) 在专用容器中配合 COLLECT=1 关闭自动运动，按 −45° 到 45°、步长 5° 改变前轮角，等待相机稳定并检查 Gazebo 返回的角度。fixture 文件名为采集角，均来自同一机型、距离、机位和场景。按几何投影生成候选区域，非人工精标。训练的原始场景早于后续相机噪声配置修正。

[训练脚本](../visualization/apron/train.py) 以非整十的 10 个角度进行训练，另 9 个角度用来开发验证。输入为 12×16 灰度候选块和胎面亮度变化特征，模型为逻辑回归。增强、负例和硬负例合计 2356 条训练记录，另有 104 条验证记录。开发过程中参考了这些验证结果调整特征与阈值，不能将其作独立测试或计算整图检测 mAP。有效性仍需按机号、光照和采集日期分组的真实数据验证。

## 外部数据台账

- [Roboflow 的前起落架与机轮数据集](https://universe.roboflow.com/b737nosegeargazebo/landing-gear-and-landing-gear-wheel/dataset/2) 标示作者 b737nosegeargazebo、169 张、CC BY 4.0。导出需要 API 密钥，本次未下载、训练或再分发。
- [NASA 图像库](https://images.nasa.gov/) 的 nose landing gear 和 aircraft tire 检索由 [采集脚本](../tools/collect_gear.py) 执行。首次保存 28 张 JPEG 预览及各自源元数据到 data/nasa。包含航天飞机、远景及试验图片，尚未逐张筛选、标注和核对使用范围，不进入训练和对客展示。网络检索结果可能变化。
