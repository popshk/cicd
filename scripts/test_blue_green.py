import shutil
from pathlib import Path

import pytest

from scripts.blue_green import switch

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture()
def k8s(tmp_path):
    destination = tmp_path / "k8s"
    shutil.copytree(ROOT / "k8s", destination)
    return destination


def test_first_release_moves_traffic_to_green(k8s):
    assert switch(k8s, "ghcr.io/popshk/cicd:abc123") == "green"

    service = (k8s / "service.yaml").read_text()
    green = (k8s / "deployment-green.yaml").read_text()
    blue = (k8s / "deployment-blue.yaml").read_text()

    assert "    color: green" in service
    assert "image: ghcr.io/popshk/cicd:abc123" in green
    assert "value: abc123" in green
    assert "replicas: 1" in green
    assert "replicas: 0" in blue
    assert "image: ghcr.io/popshk/cicd:initial" in blue
    assert "value: blue" in blue


def test_next_release_moves_traffic_back_to_blue(k8s):
    switch(k8s, "ghcr.io/popshk/cicd:abc123")

    assert switch(k8s, "ghcr.io/popshk/cicd:def456") == "blue"

    service = (k8s / "service.yaml").read_text()
    blue = (k8s / "deployment-blue.yaml").read_text()
    green = (k8s / "deployment-green.yaml").read_text()

    assert "    color: blue" in service
    assert "image: ghcr.io/popshk/cicd:def456" in blue
    assert "value: def456" in blue
    assert "replicas: 1" in blue
    assert "replicas: 0" in green
    assert "image: ghcr.io/popshk/cicd:abc123" in green
