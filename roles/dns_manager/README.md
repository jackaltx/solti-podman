# DNS Manager Role

Manages DNS records for container services using the Linode DNS API.

> **Migration Note**: This role replaces the deprecated `update-dns.sh` and `update-dns-auto.sh` bash scripts (removed Jan 2026). The dns_manager role provides the same functionality with better integration, verification capabilities, and support for multiple inventories.

## Overview

The `dns_manager` role automatically creates/updates/removes DNS CNAME records for all services deployed on a host. It integrates with the existing `svc-manage.sh` and `svc-manage.sh` workflow.

## Features

- **Auto-discovery**: Finds all `*_svc_name` variables in inventory
- **Idempotent**: Uses `linode.cloud` collection for reliable DNS management
- **State-based**: Follows same prepare/deploy/remove pattern as other services
- **Verification**: Check DNS propagation status
- **Multi-host**: Manage DNS for different inventories independently

## Requirements

- Linode DNS provider account
- `linode.cloud` Ansible collection
- A Linode API token: `LINODE_TOKEN` in the environment, or `dns_manager_linode_token` in inventory

### Install Collection

```bash
ansible-galaxy collection install linode.cloud
```

## Usage

### Lifecycle Management (svc-manage.sh)

**Prepare** - Check requirements:
```bash
./svc-manage.sh -i inventory/myhost2.yml dns_manager prepare
```

**Deploy** - Create DNS records for all services:
```bash
export LINODE_TOKEN="your-api-token"
./svc-manage.sh -i inventory/myhost2.yml dns_manager deploy
```

**Remove** - Delete all DNS records:
```bash
./svc-manage.sh -i inventory/myhost2.yml dns_manager remove
```

### Task Execution (svc-manage.sh)

**Sync** - Update DNS records (idempotent):
```bash
./svc-manage.sh -i inventory/myhost2.yml dns_manager sync
```

**Verify** - Check DNS propagation:
```bash
./svc-manage.sh -i inventory/myhost2.yml dns_manager verify
```

## How It Works

1. **Auto-discovery**: Scans inventory for `*_svc_name` variables on target host
2. **CNAME Creation**: Creates `service-name.domain.com → host.domain.com`
3. **Idempotent**: Updates existing records, creates missing ones
4. **Verification**: Uses `dig` to check DNS propagation

## Example Workflow

```bash
# Initial setup for myhost2 host
export LINODE_TOKEN="your-token-here"

# Deploy services
./svc-manage.sh -i inventory/myhost2.yml redis deploy
./svc-manage.sh -i inventory/myhost2.yml elasticsearch deploy
./svc-manage.sh -i inventory/myhost2.yml traefik deploy

# Create DNS records for all deployed services
./svc-manage.sh -i inventory/myhost2.yml dns_manager deploy

# Verify DNS propagation
./svc-manage.sh -i inventory/myhost2.yml dns_manager verify

# Later: Add new service and sync DNS
./svc-manage.sh -i inventory/myhost2.yml mattermost deploy
./svc-manage.sh -i inventory/myhost2.yml dns_manager sync

# When decommissioning host
./svc-manage.sh -i inventory/old-host.yml dns_manager remove
```

## Variables

### Defaults (roles/dns_manager/defaults/main.yml)

```yaml
dns_manager_provider: linode              # Currently only Linode supported
dns_manager_ttl: 60                       # TTL in seconds
dns_manager_target_host: "{{ inventory_hostname }}.{{ domain }}"
dns_manager_verify_timeout: 300           # Max wait for propagation (seconds)
dns_manager_verify_interval: 10           # Check interval (seconds)
dns_manager_debug: false                  # Enable debug output
```

### Required Variables

- `domain` - Domain name (from inventory group_vars/all.yml)
- `dns_manager_linode_token` - Linode API token. Defaults to `LINODE_TOKEN` from the
  environment. A private inventory can override it, for example with a HashiVault
  lookup in `group_vars/all.yml` (svc-manage.sh always runs dns_manager against localhost).
- `dns_manager_no_log` - hide secret-bearing output (default `mylab_nolog`, true)
- `dns_manager_hosts` - limit sync/verify/remove to records targeting these inventory hosts
  (list, or comma string: `-e dns_manager_hosts=myhost2,myhost3`). Empty = all hosts.
- `dns_manager_remove_all` - `remove` refuses to run with an empty `dns_manager_hosts`
  unless this is `true` (it would delete every host's records)

`verify` checks the Linode API (does each record exist and point at the right host?) and
fails if any are missing or wrong. It also reports what public DNS returns, for information
only: Linode publishes zone changes on a schedule, so public DNS can lag the API by minutes.

Remove one host's records:

```bash
./svc-manage.sh -i inventory/myhost2.yml dns_manager remove -e dns_manager_hosts=myhost2
```

### Discovered Variables

The role automatically discovers service names from inventory:
- `elasticsearch_svc_name` → Creates `elasticsearch-test.example.com`
- `redis_svc_name` → Creates `redis-ui-test.example.com`
- `mattermost_svc_name` → Creates `mattermost-test.example.com`

## DNS Record Structure

For host `myhost2` with domain `example.com`:

```
redis-ui-test.example.com         → CNAME myhost2.example.com
elasticsearch-test.example.com    → CNAME myhost2.example.com
mattermost-test.example.com       → CNAME myhost2.example.com
```

Combined with Traefik SSL termination:
```
https://redis-ui-test.example.com:8080 → Traefik → redis container
```

## Integration with Inventory

The role works with the standard inventory structure:

```yaml
# inventory/myhost2.yml
all:
  vars:
    domain: example.com

  children:
    mylab:
      hosts:
        myhost2:
          ansible_host: "myhost2.example.com"

      children:
        redis_svc:
          hosts:
            myhost2:
              redis_svc_name: "redis-ui-test"

        elasticsearch_svc:
          hosts:
            myhost2:
              elasticsearch_svc_name: "elasticsearch-test"
```

## Troubleshooting

**Collection not found**:
```bash
ansible-galaxy collection install linode.cloud
```

**API token error**:
```bash
export LINODE_TOKEN="your-api-token"
# Test token
curl -H "Authorization: Bearer $LINODE_TOKEN" https://api.linode.com/v4/domains
```

**No services discovered**:
- Check inventory has `*_svc_name` variables defined
- Verify host is in service group (`redis_svc`, `elasticsearch_svc`, etc.)

**DNS not propagating**:
- TTL is 60 seconds by default
- Use `./svc-manage.sh dns_manager verify` to check status
- Wait up to 5 minutes for global propagation

## Future Enhancements

- Support for A records (direct IP mapping)
- Multiple DNS providers (Cloudflare, Route53)
- Automatic wildcard certificate management
- DNS backup/restore functionality
