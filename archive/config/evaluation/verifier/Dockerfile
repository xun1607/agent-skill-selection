FROM python:3.11.11-slim-bookworm@sha256:081075da77b2b55c23c088251026fb69a7b2bf92471e491ff5fd75c192fd38e5

COPY requirements.lock /tmp/requirements.lock
RUN python -m pip install --no-cache-dir --disable-pip-version-check --no-deps \
      -r /tmp/requirements.lock \
    && python -m pytest --version \
    && mkdir -p /workspace \
    && chown 65534:65534 /workspace

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
    PIP_NO_INDEX=1
WORKDIR /workspace
USER 65534:65534
