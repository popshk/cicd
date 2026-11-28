#!/usr/bin/env python3
"""Switch one Service from the live color to the idle color.

The Service keeps a single selector. The idle Deployment receives the new
image and is scaled up. After it is ready, the Service selector moves and
the previous Deployment is scaled to zero.
"""

import argparse
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
K8S = ROOT / "k8s"


def live_color(service_text):
    match = re.search(r"(?m)^    color: (blue|green)$", service_text)
    if not match:
        raise SystemExit("service selector color is missing")
    return match.group(1)


def other_color(color):
    if color == "blue":
        return "green"
    if color == "green":
        return "blue"
    raise SystemExit(f"unknown color {color}")


def _replace_one(text, pattern, value, label):
    def replacer(match):
        return match.group(1) + value

    updated, count = re.subn(pattern, replacer, text, count=1)
    if count != 1:
        raise SystemExit(f"{label} was not found")
    return updated


def set_image(text, image):
    return _replace_one(text, r"(?m)^(\s*image: ).+$", image, "image")


def set_replicas(text, replicas):
    return _replace_one(text, r"(?m)^(\s*replicas: )\d+$", str(replicas), "replicas")


def set_app_version(text, version):
    return _replace_one(
        text,
        r"(?m)^(\s*- name: APP_VERSION\n\s*value: ).+$",
        version,
        "APP_VERSION",
    )


def set_selector_color(text, color):
    return _replace_one(text, r"(?m)^(    color: )(?:blue|green)$", color, "selector color")


def plan(service_text, blue_text, green_text, image):
    """Return the color that becomes live and the three updated manifests."""
    current = live_color(service_text)
    target = other_color(current)
    tag = image.rsplit(":", 1)[-1]
    manifests = {"blue": blue_text, "green": green_text}
    manifests[target] = set_replicas(manifests[target], 1)
    manifests[target] = set_image(manifests[target], image)
    manifests[target] = set_app_version(manifests[target], tag)
    manifests[current] = set_replicas(manifests[current], 0)
    return target, set_selector_color(service_text, target), manifests["blue"], manifests["green"]


def apply_switch(target, service_text, blue_text, green_text):
    manifests = {"blue": blue_text, "green": green_text}
    idle = other_color(target)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        target_file = root / "target.yaml"
        service_file = root / "service.yaml"
        idle_file = root / "idle.yaml"
        target_file.write_text(manifests[target])
        service_file.write_text(service_text)
        idle_file.write_text(manifests[idle])
        subprocess.run(["kubectl", "apply", "-f", str(target_file)], check=True)
        subprocess.run(
            ["kubectl", "rollout", "status", f"deployment/cicd-{target}", "--timeout=180s"],
            check=True,
        )
        subprocess.run(["kubectl", "apply", "-f", str(service_file)], check=True)
        subprocess.run(["kubectl", "apply", "-f", str(idle_file)], check=True)


def switch(k8s_dir, image, apply=False):
    k8s_dir = Path(k8s_dir)
    target, service_text, blue_text, green_text = plan(
        (k8s_dir / "service.yaml").read_text(),
        (k8s_dir / "deployment-blue.yaml").read_text(),
        (k8s_dir / "deployment-green.yaml").read_text(),
        image,
    )
    if apply:
        apply_switch(target, service_text, blue_text, green_text)
    (k8s_dir / "service.yaml").write_text(service_text)
    (k8s_dir / "deployment-blue.yaml").write_text(blue_text)
    (k8s_dir / "deployment-green.yaml").write_text(green_text)
    return target


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--k8s", default=str(K8S))
    args = parser.parse_args()
    target = switch(args.k8s, args.image, apply=args.apply)
    print(f"live color is {target}")


if __name__ == "__main__":
    main()
