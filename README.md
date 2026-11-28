# cicd

Python service released with a single-Service blue/green switch. The shape follows [blue/green for one service](https://github.com/elisska/k8s-deployment-strategies/tree/master/blue-green/single-service): version 1 keeps the traffic, version 2 is deployed beside it, the Service selector moves, then version 1 is shut down.

`GET /` returns the color and version of the pod that answered. `GET /health` returns `ok`.

| Object | Role |
| --- | --- |
| Deployment `cicd-blue` | pods labeled `color=blue` |
| Deployment `cicd-green` | pods labeled `color=green` |
| Service `cicd` | sends traffic to one color |

## Pipeline

`.github/workflows/ci-cd.yml` runs when `app/` or the workflow file changes on `main`.

The CI job runs pytest, builds `app/Dockerfile`, and pushes `ghcr.io/popshk/cicd:<git sha>`.

The CD job runs when the repository variables `GKE_CLUSTER` and `GKE_LOCATION` are set. It calls `scripts/blue_green.py`, which writes the new image into the idle Deployment, waits until that Deployment is ready, points the Service at it, and scales the previous color to 0. The job then commits the three manifests back to `main`.

```bash
gh variable set GKE_CLUSTER --body "<cluster name>"
gh variable set GKE_LOCATION --body us-central1
gh secret set GCP_CREDENTIALS < key.json
```

`GCP_CREDENTIALS` is a service account key with `roles/container.developer` on project `d-popkov-homework`. The GHCR package has to be public, otherwise the cluster cannot pull it.

A push that only updates `k8s/` does not start the workflow, so the manifest commit does not release the service again.

## Tests

Python 3.12.

```bash
python3 -m pip install -r app/requirements.txt pytest
python3 -m pytest
```

## Local image

```bash
docker build -t cicd:local app
docker run --rm -p 8080:8080 -e COLOR=blue -e APP_VERSION=local cicd:local
curl -s localhost:8080/health
curl -s localhost:8080/
```

Remove the app from a cluster:

```bash
kubectl delete all -l app=cicd
```
