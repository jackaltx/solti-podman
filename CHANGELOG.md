# Changelog

All notable changes to this collection will be documented here.

## [Unreleased]

### Changed
- **Breaking:** `dns_service` role renamed to `dns_manager`; all its variables now use the
  `dns_manager_` prefix (`dns_ttl` → `dns_manager_ttl`, `service_state` → `dns_manager_state`, …).
  `svc-manage.sh dns_manager <action>` replaces `dns_service`.
- Matrix notifications are opt-in (`SOLTI_MATRIX_LOG`, `MATRIX_NOTIFY_ENABLED`);
  `jackaltx.solti_matrix_mgr` is no longer a dependency.
- RHEL-family hosts only; Debian/Ubuntu dropped.

### Fixed
- `dns_manager remove` now removes records (state was read from an unset variable, so it ran sync).

## [1.0.0] - 2026-05-05

### Added
- Initial collection release
- 14 service roles: `_base`, `traefik`, `hashivault`, `redis`, `elasticsearch`, `minio`, `mongodb`, `influxdb3`, `mattermost`, `grafana`, `gitea`, `obsidian`, `conduit`, `dns_service`
- Podman rootless containers with Quadlet/systemd integration
- Shared `_base` role pattern for common container setup (networks, directories, SELinux)
- Dynamic playbook generation via `manage-svc.sh`
- Molecule testing with Podman scenarios for Debian 12, Rocky 9, and Ubuntu 24
- Support for RHEL 9+, CentOS Stream 9+, Debian 12+, Ubuntu 22.04+
