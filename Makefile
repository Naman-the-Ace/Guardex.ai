# Mini NVR - convenience targets. On Windows without make, run the
# equivalent `docker compose ...` commands shown in README.md.
SHELL := /bin/bash
COMPOSE := docker compose

.PHONY: up down logs ps test test-unit lint smoke bench metrics chaos clean sim-native gen-config

up: gen-config ## build and start the whole stack
	@test -f .env || cp .env.example .env
	$(COMPOSE) up -d --build
	@echo ""
	@echo "Dashboard : http://localhost:$${DASHBOARD_PORT:-8080}"
	@echo "NVR RTSP  : rtsp://$${VIEW_USER:-viewer}:$${VIEW_PASS:-viewer-demo-pass-789}@localhost:$${NVR_RTSP_PORT:-8555}/cam01"
	@echo "Farm RTSP : rtsp://$${CAM_USER:-cam}:$${CAM_PASS:-cam-demo-pass-123}@localhost:$${FARM_RTSP_PORT:-8554}/cam01"
	@echo "Sim API   : http://127.0.0.1:$${SIM_API_PORT:-8100}/cameras"

down: ## stop the stack
	$(COMPOSE) down

logs: ## follow logs
	$(COMPOSE) logs -f

ps: ## service status
	$(COMPOSE) ps

gen-config: ## regenerate config/mediamtx-nvr.yml from config/cameras.yaml
	python3 scripts/gen_nvr_config.py

test: test-unit ## unit tests (e2e separately, needs a running stack)

test-unit:
	python3 -m pytest camera-sim/tests nvr-api/tests -q

lint:
	python3 -m ruff check camera-sim/src nvr-api/src scripts 2>/dev/null || true

smoke: ## full smoke test against the running stack
	bash scripts/smoke_test.sh

bench: ## encoder benchmark (run inside camera-sim container or on host with ffmpeg)
	bash scripts/bench_encoders.sh

metrics: ## 5-minute bandwidth + latency measurement into results/runs/<ts>/
	python3 scripts/measure_bandwidth.py && python3 scripts/measure_latency.py

chaos: ## drop 3 random cameras for 15s and print recovery times
	bash scripts/demo_chaos.sh

clean: ## stop and remove containers, volumes, recordings (prints what it deletes)
	@echo "Removing containers, networks, volumes, recordings/, results/runs/"
	$(COMPOSE) down -v --remove-orphans
	rm -rf recordings/* results/runs/*

sim-native: ## run camera-sim on the host (for GPU encoders on macOS/Windows)
	cd camera-sim && python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt && python3 -m camera_sim.main
