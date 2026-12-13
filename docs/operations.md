# 安装、发布与运行维护

日常源码验收执行 `make review`，持续观察发布版执行 `make up` 和 `make status`，停止使用 `make down`。详见[验收说明](review.md)。本机环境已配置，以下安装和导入命令仅用于新机或恢复。验收工具需要 Python 3，使用标准库。

## Docker 主机

当前 WSL 已启用 systemd。Docker 使用系统服务和默认网桥，在更新后的内核上可正常启动。仿真容器仍使用各自隔离的网络，实物 ROS 模式用 Linux host 网络。

```bash
sudo -n apt-get install docker.io docker-compose-v2 docker-buildx make
sudo -n systemctl start docker
sudo -n docker info
```

若在未启用 systemd、且默认桥接 NAT 无法初始化的旧 WSL 中运行，可使用 `sudo -n ./deploy/start-docker-wsl.sh`。该兼容入口沿用系统 Docker 数据目录和 Unix socket，守护进程日志位于 `/var/log/docker-wsl.log`。

[Docker 离线发布包](../deploy/artifacts/aircraft-tug-docker-amd64-0.2.0.tar)包含本次从源码重建并通过验收的两份 Linux amd64 镜像。导入前核对校验和。

```bash
(cd deploy/artifacts && sha256sum -c SHA256SUMS)
sudo -n docker load -i deploy/artifacts/aircraft-tug-docker-amd64-0.2.0.tar
sudo -n docker compose --profile gazebo up -d --no-build --wait --wait-timeout 45
```

目录中的两份 `0.2.0.oci.tar` 独立归档也可导入 Docker，供按组件分发和 `tugctl` 用户级安装使用。Docker 发布包和 OCI 归档来自同一版本源码，对应不同镜像构建摘要。

## 从源码构建和验证

以下命令从当前代码生成镜像，运行 CPU 动态、边界和 Gazebo 三套验收。Docker 构建默认使用官方 ROS Jazzy Noble 基础镜像，Gazebo 构建还依赖 ROS 与 Ubuntu 签名软件源。离线构建可把已缓存的 ROS 基础镜像传给 `ROS_IMAGE`，并把预装 Gazebo 依赖的已核验基础镜像传给 `TUG_GAZEBO_BASE`。

```bash
make check
make DOCKER="sudo -n docker" docker-config
make DOCKER="sudo -n docker" images
make DOCKER="sudo -n docker" verify
```

当前 WSL 已缓存两种基础镜像，可用以下方式从源码离线重建：

```bash
sudo -n docker build --pull=false --network=none --target runtime \
  -t aircraft-tug-perception:0.2.0 .
sudo -n docker build --pull=false --network=none --target gazebo \
  --build-arg GAZEBO_BASE=aircraft-tug-gazebo-base:jazzy-harmonic \
  -t aircraft-tug-gazebo:0.2.0 .
```

若只改算法，可单独构建运行镜像：

```bash
sudo -n docker build --target runtime -t aircraft-tug-perception:0.2.0 .
```

发布时同步更新 `VERSION`、两个 ROS 包版本和 Compose 标签。存档镜像校验和、镜像摘要及本次回归报告。先导入候选镜像跑验收，再切换服务使用的标签。回退时重新导入上一已验版本，设置其标签并重建对应服务实例。样机或目标平台为 ARM64 时，应在对应平台另建同版本镜像并实测；当前离线包的架构为 amd64。

## 实物感知模式

复制并标定参数文件。驱动发布的 frame_id、坐标、时间戳、DDS 配置与 ROS 域需匹配。可先确认通信网络和数据权限，再用隔离台架检查状态。

```bash
cp ros_ws/src/tug_perception/config/perception.yaml ./perception.local.yaml
sudo ROS_DOMAIN_ID=20 TUG_CONFIG_FILE="$PWD/perception.local.yaml" \
  docker compose --profile lidar up -d --no-build
sudo -n docker compose --profile lidar exec perception cat /tmp/tug-health.json
```

`lidar` 使用 Linux host 网络和 Fast DDS UDPv4。驱动与感知实例应采用兼容传输和相同的 ROS 域。默认发现范围为同一宿主机 `LOCALHOST`。独立部署驱动时，可通过 `TUG_ROS_STATIC_PEERS` 将其 IP 加到感知实例的发现对端，并在驱动端配置感知实例的 IP。多对端用分号隔开。跨主机时也可按现场 DDS 网络设置 `TUG_ROS_DISCOVERY_RANGE`。 [Fast DDS 内置传输方式](https://fast-dds.docs.eprosima.com/en/stable/fastdds/env_vars/env_vars.html#fastdds-builtin-transports)

本机已用同容器合成点云验证 `WAITING → VALID → STALE`，并在隔离 Docker 网桥中用静态 DDS 对端验证跨容器点云。WSL host 网络自动发现的跨容器试验未获得有效角度。部署独立驱动时按已选网络做端到端测试。服务健康状态表示进程存活，`VALID` 表示当前有有效角度。CAN 终端和车辆操作边界沿用一期技术协议。


## 无 Docker 的用户级安装

Linux 上也可以用 `bubblewrap` 运行校验过的 OCI 文件。仅首次获取打包工具需要 apt 软件源，安装、验证和仿真运行支持离线。该方式把归档解包到 XDG 数据目录，用当前用户的命名空间隔离，仿真模式创建独立网络命名空间。

```bash
./tugctl install-tools
./tugctl install
./tugctl install --profile gazebo
./tugctl doctor
./tugctl verify --suite dynamic
./tugctl verify --suite stress
./tugctl verify --suite gazebo
./tugctl start --mode gazebo
./tugctl status
./tugctl logs
./tugctl restart --mode gazebo
./tugctl stop
```

配置文件默认在 `~/.config/aircraft-tug/perception.yaml`，版本安装目录默认在 `~/.local/share/aircraft-tug`，本地日志默认在 `~/.local/state/aircraft-tug/service.log`。同一 profile 已安装过新旧两个版本时，停止该服务后执行 `./tugctl rollback --profile gazebo` 切回上一版本。若标准 Linux 启用了用户 systemd，可使用 [用户服务模板](../deploy/systemd/aircraft-tug@.service) 将 `tugctl run` 纳入重启和日志管理。模板默认工程路径为 `~/aircraft_detection`。
