FROM aircraft-tug-gazebo:review
ARG MIRROR=
RUN if [ -n "$MIRROR" ]; then sed -i "s| deb-src||g; s|http://packages.ros.org/ros2/ubuntu|$MIRROR/ros2/ubuntu|g; s|http://archive.ubuntu.com/ubuntu/|$MIRROR/ubuntu/|g; s|http://security.ubuntu.com/ubuntu/|$MIRROR/ubuntu/|g" /etc/apt/sources.list.d/*.sources; fi
RUN apt-get -o Acquire::Retries=3 update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      ros-jazzy-rosbridge-server ros-jazzy-rosapi python3-websockets && \
    rm -rf /var/lib/apt/lists/*
