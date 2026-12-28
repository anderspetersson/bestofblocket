# kiac deployment (16GB Mac mini)

Bestofblocket runs on a local kiac cluster (Kubernetes in Apple
Containers) on a 16GB Mac mini. The cluster is declared in
[`cluster.yaml`](cluster.yaml); everything else is the existing
`Dockerfile` + `infra/deployment.yaml` + `infra/routes.yaml`.

## 1. Install kiac

```sh
brew install --cask saiyam1814/tap/kiac
kiac doctor        # macOS 26+, Apple container CLI, kubectl, arm64
kiac doctor --fix  # if the container system service is stopped
```

## 2. Create the cluster (reproducible)

```sh
kiac create cluster --config infra/kiac/cluster.yaml --dry-run   # preview only
kiac create cluster --config infra/kiac/cluster.yaml             # create
```

The config pins Kubernetes 1.36, kubeadm + kindnet, 2 workers,
4 vCPUs per node, 4G control plane / 2G workers (8G total VM
memory), metrics + storage + LoadBalancer + edge proxy, and the
Gateway API addon (Traefik) for `infra/routes.yaml`. After a reboot:

```sh
kiac resume cluster --name bestofblocket
```

## 3. Secrets (never committed)

```sh
kubectl create secret generic bestofblocket-db-secret \
  --from-literal=user=<db user> --from-literal=password=<db password>

kubectl create secret generic bestofblocket-secrets \
  --from-literal=django-secret-key=<django secret> \
  --from-literal=cloudflare-account-id=<account id> \
  --from-literal=r2-bucket-name=<bucket> \
  --from-literal=r2-access-key-id=<access key id> \
  --from-literal=r2-secret-access-key=<secret access key>
```

## 4. Build and load the image (no registry)

```sh
container build --secret id=DJANGO_SECRET_KEY,env=DJANGO_SECRET_KEY \
  --secret id=MAILGUN_API_KEY,env=MAILGUN_API_KEY \
  -t bestofblocket:local .

kiac load image bestofblocket:local --name bestofblocket
```

The `Dockerfile` runs `collectstatic` during build (as before).
`imagePullPolicy: IfNotPresent` in the manifests makes pods use the
loaded image instead of pulling from a registry.

## 5. Apply Postgres, migrate, then the app

```sh
kubectl apply -f infra/kiac/postgres.yaml
kubectl wait --for=condition=available deployment/postgres --timeout=5m

kubectl apply -f infra/kiac/migrate.yaml
kubectl wait --for=condition=complete job/migrate --timeout=5m

kubectl apply -f infra/deployment.yaml
kubectl apply -f infra/routes.yaml
```

Verify through the Gateway (Traefik, `kiac-gateway` namespace):

```sh
GW=$(kubectl get svc traefik -n kiac-gateway -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
curl -H 'Host: www.bestofblocket.se' http://$GW/
```

## What was rolled back

The Cloudflare Workers migration (`wrangler.jsonc`, `worker.py`,
`bestofblocket/conf/settings/workers.py`, management endpoints,
`infra/cloudflare/`) was reverted. The Dockerfile, `infra/deployment.yaml`,
`infra/routes.yaml`, and the Django app are back to their pre-Cloudflare
state, adapted only for kiac: local image load instead of the GKE
Artifact Registry, and the kiac default Gateway (`kiac` in
`kiac-gateway`) instead of `traefik-gateway`.
