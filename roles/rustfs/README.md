# rustfs

S3-compatible object storage as a rootless Podman pod (`rustfs.pod` → `rustfs-svc`).
Image: `docker.io/rustfs/rustfs` (`rustfs_version`, default `latest`). Replaces the minio role.

## Lifecycle

```bash
./svc-manage.sh -h <host> -i inventory/hosts/<host>.yml rustfs prepare   # dirs, SELinux (one-time)
./svc-manage.sh -h <host> -i inventory/hosts/<host>.yml rustfs deploy    # quadlets + start
./svc-manage.sh -h <host> -i inventory/hosts/<host>.yml rustfs verify    # container + API + console
./svc-manage.sh -h <host> -i inventory/hosts/<host>.yml rustfs remove    # keeps data
DELETE_DATA=true ./svc-manage.sh -h <host> -i inventory/hosts/<host>.yml rustfs remove

# molecule (nested containers)
./run-podman-tests.sh -s rustfs -p uut-rocky9
```

## Key Variables

| Name | Default | Source | Purpose |
| --- | --- | --- | --- |
| `rustfs_version` | `latest` | inventory | image tag |
| `rustfs_data_dir` | `<home>/rustfs-data` | defaults | `data/` is mounted at `/data` |
| `rustfs_api_port` | `9000` | defaults | S3 API, bound to 127.0.0.1 |
| `rustfs_console_port` | `9001` | defaults | web console, bound to 127.0.0.1 |
| `rustfs_console_enable` | `true` | defaults | `RUSTFS_CONSOLE_ENABLE` |
| `rustfs_svc_name` | `rustfs` | host vars | Traefik route `<name>.<domain>` (S3 API) |
| `rustfs_console_svc_name` | `rustfs-console` | host vars | Traefik route for the console |
| `rustfs_access_key` / `rustfs_secret_key` | env / molecule fallback | `group_vars/rustfs_svc.yml` (Vault) | root credentials |
| `rustfs_no_log` | `mylab_nolog` | inventory | hide credentials in output |

## Credentials

Vault path `kv/infrastructure/<inventory_hostname>/rustfs` → `access_key`, `secret_key`
(same layout as solti-docker's rustfs role). Without Vault (local/molecule):

```bash
export RUSTFS_ACCESS_KEY=... RUSTFS_SECRET_KEY=...   # secret ≥ 8 chars
```

Credentials are written to `~/.config/containers/systemd/env/rustfs.env` (0600) and loaded via
`EnvironmentFile=`; changing them restarts the pod.

## Gotchas

- rustfs requires auth on **every** endpoint, health included — `403` from `/health/live` means "up".
- Bucket / IAM-user provisioning (solti-docker's `configure_iam_user.yml`) is not ported yet.
- The `:U` volume flag chowns `data/` to the container user inside the rootless user namespace;
  on the host it shows a subuid owner — use `podman unshare ls -ln` to inspect.
