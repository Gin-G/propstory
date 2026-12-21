# Deploying PropStory to Kubernetes

The UI is a static site (nginx) with the precomputed GDEX cells baked into the
image. It runs at **propstory.nickknows.net** on the homelab cluster.

1. `docker.yml` builds `ghcr.io/gin-g/propstory-ui:<commit sha>` when `web/`, the
   `Dockerfile` or `nginx.conf` changes on `main`, and after the cell and ARCO
   data builds.
2. It commits that tag to `kustomization.yaml`.
3. Argo CD (Application `propstory` in Gin-G/argo-k8s-stuff) applies this
   directory: a Deployment, a Service, and a Traefik Ingress with a
   `letsencrypt-cloudflare` certificate.

Traffic arrives through the Cloudflare tunnel, so the hostname also needs a route
in argo-k8s-stuff's `manifests/cloudflared/cloudflared-configmap.yaml`.

The GHCR package must be **public**; the cluster has no pull secret. New packages
start private: GitHub → profile → Packages → `propstory-ui` → Package settings →
Change visibility.

The browser still calls **Nominatim** and **Open-Meteo** (geocoding), **esm.sh**
(the zarrita library, for Colorado lookups) and **Esri** (imagery).
