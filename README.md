# lava-helm-charts
Helm charts for running lava nodes

## Provider

- Docs [/charts/provider/README.md](/charts/provider/README.md)
- Example [/examples/provider/](/examples/provider)
- Chart: [/charts/provider](/charts/provider)
- Image: `ghcr.io/lavanet/lava-helm-charts/lava-provider:latest`

## Consumer

- Docs [/charts/consumer/README.md](/charts/consumer/README.md)
- Example [/examples/consumer/](/examples/consumer)
- Chart: [/charts/consumer](/charts/consumer)
- Image: `ghcr.io/lavanet/lava-helm-charts/lava-consumer:latest`

## RPC

- Docs [/charts/rpc/README.md](/charts/rpc/README.md)
- Example [/examples/rpc/](/examples/rpc)
- Chart: [/charts/rpc](/charts/rpc)
- Image: `ghcr.io/lavanet/lava-helm-charts/lava-rpc:latest`

## Other Images:
- lavad: `ghcr.io/lavanet/lava-helm-charts/lavad:latest`
- lavap: `ghcr.io/lavanet/lava-helm-charts/lavap:latest`
- lavavisor: `ghcr.io/lavanet/lava-helm-charts/lavavisor:latest`

## Publishing

- `.github/workflows/build-docker-images.yml` runs when a Lava release adds its tag to `.github/tags.yaml`. It waits up to an hour for the release's binaries, then pushes every image to `ghcr.io/lavanet/lava-helm-charts`.
- A pre-release gets the tag `prerelease-<version>`. The newest full release gets `<version>` and `latest`.
- Lava releases are published as pre-releases. After one is promoted to a full release, run the workflow by hand ("Run workflow") to publish `<version>` and move `latest`.
