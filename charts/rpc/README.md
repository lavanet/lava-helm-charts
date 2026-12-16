# Lava RPC Helm Chart

### Run with Helm

```bash
git clone https://github.com/lavanet/lava-helm-charts.git
helm install myrpc \
    ./lava-helm-charts/charts/rpc \
    --values myvalues.yaml
```

The default image is Lava `v0.21.1.2`. To run another release, set `image.repository` to `ghcr.io/lavanet/lava-helm-charts/lava-rpc` and `image.tag` to its version.
