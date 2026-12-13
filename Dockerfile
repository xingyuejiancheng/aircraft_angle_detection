ARG ROS_IMAGE=ros:jazzy-ros-base-noble
ARG GAZEBO_BASE=runtime
FROM ${ROS_IMAGE} AS build
SHELL ["/bin/bash", "-c"]
WORKDIR /work
COPY ros_ws/src/ /work/src/
RUN source /opt/ros/jazzy/setup.bash && \
    colcon build --merge-install --install-base /opt/tug/install \
      --event-handlers console_direct+

FROM ${ROS_IMAGE} AS runtime
COPY --from=build /opt/tug/install /opt/tug/install
COPY deploy/entrypoint.sh /tug_entrypoint.sh
ENV PYTHONUNBUFFERED=1 ROS_LOG_DIR=/tmp/tug-ros-log HOME=/tmp
ENTRYPOINT ["/tug_entrypoint.sh"]
CMD ["ros2", "launch", "tug_perception", "simulation.launch.py"]

FROM ${GAZEBO_BASE} AS gazebo
RUN if ! dpkg-query -W -f='${Status}\n' ros-jazzy-ros-gz-sim ros-jazzy-ros-gz-bridge libegl-mesa0 libgl1-mesa-dri \
      | grep -Fxc 'install ok installed' | grep -qx 4; then \
      apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        ros-jazzy-ros-gz-sim ros-jazzy-ros-gz-bridge libegl-mesa0 libgl1-mesa-dri && \
      rm -rf /var/lib/apt/lists/*; \
    fi
COPY --from=build /opt/tug/install /opt/tug/install
COPY deploy/entrypoint.sh /tug_entrypoint.sh
ENV PYTHONUNBUFFERED=1 ROS_LOG_DIR=/tmp/tug-ros-log HOME=/tmp \
    LIBGL_ALWAYS_SOFTWARE=1 EGL_PLATFORM=surfaceless
ENTRYPOINT ["/tug_entrypoint.sh"]
CMD ["ros2", "launch", "tug_perception", "gazebo.launch.py", "verify:=true"]

FROM runtime AS default
