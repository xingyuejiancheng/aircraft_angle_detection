DOCKER ?= docker
VERSION := $(shell cat VERSION)
PERCEPTION := aircraft-tug-perception:$(VERSION)
GAZEBO := aircraft-tug-gazebo:$(VERSION)

.PHONY: check images verify docker-config verify-local

check:
	PYTHONPATH="$(CURDIR)/ros_ws/src/tug_perception" python3 -B -m unittest discover -s tests -v
	for script in tugctl deploy/entrypoint.sh deploy/start-docker-wsl.sh tools/record-demo.sh tools/apron-audit.sh; do bash -n "$$script" || exit 1; done

docker-config:
	$(DOCKER) compose --profile simulation --profile gazebo --profile lidar config -q

images:
	$(DOCKER) compose --profile simulation --profile gazebo build

verify:
	$(DOCKER) run --rm --network none -e ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST $(PERCEPTION)
	$(DOCKER) run --rm --network none -e ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST $(PERCEPTION) ros2 launch tug_perception simulation.launch.py suite:=stress
	$(DOCKER) run --rm --network none -e ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST $(GAZEBO)

verify-local:
	./tugctl verify
	./tugctl verify --suite stress
	./tugctl verify --suite gazebo

.PHONY: review review-images up status down
LOCAL_DOCKER ?= sudo -n docker
TUG_GAZEBO_BASE ?= $(shell $(LOCAL_DOCKER) image inspect aircraft-tug-gazebo-base:jazzy-harmonic >/dev/null 2>&1 && echo aircraft-tug-gazebo-base:jazzy-harmonic || echo runtime)
review-images:
	$(LOCAL_DOCKER) build --target runtime -t aircraft-tug-perception:review .
	$(LOCAL_DOCKER) build --target gazebo --build-arg GAZEBO_BASE=$(TUG_GAZEBO_BASE) -t aircraft-tug-gazebo:review .

review: check
	$(LOCAL_DOCKER) compose --profile simulation --profile gazebo --profile lidar config -q
	$(MAKE) review-images
	python3 -B tools/review.py $(LOCAL_DOCKER)

up:
	$(LOCAL_DOCKER) compose --profile gazebo up -d --no-build --wait --wait-timeout 60 gazebo

status:
	$(LOCAL_DOCKER) compose --profile gazebo ps
	$(LOCAL_DOCKER) compose exec -T gazebo cat /tmp/tug-health.json

down:
	$(LOCAL_DOCKER) compose --profile gazebo stop gazebo

.PHONY: visual-build visual visual-check visual-stop
visual-build: review-images
	$(LOCAL_DOCKER) compose --profile visual build --build-arg MIRROR="$(TUG_MIRROR)" visual

SCENE_SEED ?= 241
SLEW_DEG_S ?= 8
VIS_MODE ?= apron
APRON_SCENE ?= detailed
TOW_CONFIG ?= towbar
visual:
	@set -eu; f=$$(mktemp); trap 'unlink "$$f"' EXIT; \
	printf "SCENE_SEED=%s\nSLEW_DEG_S=%s\nVIS_MODE=%s\nAPRON_SCENE=%s\nTOW_CONFIG=%s\n" "$(SCENE_SEED)" "$(SLEW_DEG_S)" "$(VIS_MODE)" "$(APRON_SCENE)" "$(TOW_CONFIG)" > "$$f"; \
	$(LOCAL_DOCKER) compose --env-file "$$f" --profile visual up -d --no-build --wait --wait-timeout 60 visual
	$(MAKE) visual-check

visual-check:
	$(LOCAL_DOCKER) compose exec -T visual /tug_entrypoint.sh python3 /visual/check.py

visual-stop:
	$(LOCAL_DOCKER) compose --profile visual stop visual

.PHONY: apron-audit
apron-audit:
	bash tools/apron-audit.sh $(LOCAL_DOCKER)

.PHONY: demo-record train-wheel
demo-record:
	bash tools/record-demo.sh $(LOCAL_DOCKER)

train-wheel:
	cd training/fixture && sha256sum -c SHA256SUMS
	mkdir -p data
	$(LOCAL_DOCKER) run --rm --network none --user "$$(id -u):$$(id -g)" -e OPENBLAS_NUM_THREADS=1 -v "$(CURDIR)/visualization:/visual:ro" -v "$(CURDIR)/training/fixture:/labels:ro" -v "$(CURDIR)/data:/data" aircraft-tug-visual:apron python3 /visual/apron/train.py /labels /data/trained.json
	cmp data/trained.json visualization/apron/wheel.json
	$(LOCAL_DOCKER) run --rm --network none -v "$(CURDIR)/visualization:/visual:ro" aircraft-tug-visual:apron python3 /visual/apron/negative_test.py

.PHONY: demo-check
demo-check:
	test -n "$(BAG)"
	$(LOCAL_DOCKER) run --rm --network none -v "$(abspath $(BAG)):/bag:ro" -v "$(CURDIR)/tools:/tools:ro" -v "$(CURDIR)/visualization/apron:/vision:ro" aircraft-tug-visual:apron python3 /tools/replay-check.py /bag
