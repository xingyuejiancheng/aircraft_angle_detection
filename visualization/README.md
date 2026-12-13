# Foxglove 实时查看

在工程根目录执行。已有可视化镜像时直接执行第二行。

```bash
TUG_MIRROR=https://mirrors.tuna.tsinghua.edu.cn make visual-build
make visual
```

1. 在 Windows Foxglove 选择 Open connection → Rosbridge → `ws://127.0.0.1:9090`，或使用[桌面连接链接](https://app.foxglove.dev/~/view?ds=rosbridge-websocket&ds.url=ws%3A%2F%2F127.0.0.1%3A9090&openIn=desktop)。
2. 在布局菜单导入 [foxglove.json](foxglove.json) 为新布局。WSL 中执行 `explorer.exe visualization` 可定位文件。3D 面板的显示坐标系和点云 frame 均为 tug_lidar。
3. 动态场景循环播放。左侧观察三维点云及真值和估计曲线，右侧检查估计消息、场景及心跳。状态 1 表示角度有效，2 表示不可观测，3 表示数据过期。冻结和断流时最后一条估计可能仍显示旧角度，应以心跳状态为准。真值曲线在空场景也可能有预设角，仅对 expectation 为 0 的可见场景比较精度。
4. 运行 `make visual-check` 对 Rosbridge 的 CBOR-RAW 数据进行 ROS 2 反序列化，要求至少三组非空点云与有效角时间戳匹配。此检查覆盖传输，精度回归运行 `make review`。
5. 使用 `VIS_MODE=gazebo make visual` 切换到 20° 固定夹具。该模式没有动态真值话题，场景面板无数据。运行 `make visual` 切回动态。停止用 `make visual-stop`。

此服务单独运行仿真和 Rosbridge，与发布服务的 DDS 网络隔离。仅允许本机访问 9090。Rosbridge 具有发布和调用服务的能力，请勿将该端口转发到公网或真实车辆网络。更新源码后重新执行 visual-build 和 visual。省略 TUG_MIRROR 可使用基础镜像原有软件源。
