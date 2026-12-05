# SOLTI Podman - Lightweight Development Services

> **A comprehensive Ansible collection for deploying containerized development and testing services using Podman, Quadlets, and systemd integration.**

**Part of the [SOLTI Ansible Collections Suite](../README.md)** - This collection provides containerized testing and development infrastructure services.

## 📖 Quick Reference

| Attribute | Value |
|-----------|-------|
| **Collection** | `jackaltx.solti_podman` |
| **Container Runtime** | Podman (rootless) |
| **Service Management** | Systemd user services via Quadlets |
| **Network** | `ct-net` (shared container network with DNS) |
| **Management Scripts** | `svc-manage.sh` (lifecycle), `svc-manage.sh` (operations), `svc-manage.sh` (unified — preliminary) |
| **Deployment Targets** | localhost, remote hosts via SSH |
| **Configuration Files** | [inventory.yml](inventory.yml), [ansible.cfg](ansible.cfg) |
| **Related Collections** | [solti-monitoring](https://github.com/jackaltx/solti-monitoring/), [solti-ensemble](https://github.com/jackaltx//solti-ensemble/) |

## 🎯 Project Philosophy

Modern development requires lightweight, ephemeral services that can be quickly deployed, tested, and removed. Virtual machines are too heavy for rapid iteration cycles. This collection addresses the need for:

- **Consistent deployment patterns** across different services
- **Lightweight testing environments** using containers instead of VMs  
- **Easy service lifecycle management** (prepare → deploy → verify → remove)
- **Standardized configuration** with security best practices
- **Rapid iteration** for development and testing workflows

I always use the latest version of the container. This can be painful sometimes. I did not intend for these to be long running services. They are here to satisfy a need for rapid development on the developer machine.

You may ask why not a Debian distro? That is because Podman is RHEL-focused and the versions on Debian are behind. Debian distributions are generally better at Docker. I prefer to have non-privileged containers.

## 🚀 Quick Start

There are two places I test: localhost and a Fedora server VM named podman.

There are two scripts that manage container lifecycle:

1. **`svc-manage.sh`** - Service lifecycle management:
   - `prepare`: Create data directories and apply SELinux contexts (RHEL/Fedora)
   - `deploy`: Deploy pod and containers using Podman quadlets
   - `remove`: Stop and remove containers (preserves data by default)

2. **`svc-manage.sh`** - Task execution (verify, check_upgrade, configure)

### Local Deployment

```bash
# Deploy container stack
./svc-manage.sh <service> prepare && ./svc-manage.sh <service> deploy

# Verify the container stack
./svc-manage.sh <service> verify

# Check for updated container
./svc-manage.sh <service> check_upgrade

# Clean up (preserves data)
./svc-manage.sh <service> remove

# Full removal using env variables
DELETE_DATA=true DELETE_IMAGES=true ./svc-manage.sh <service> remove
```

**Available services:**

Core Infrastructure:

- **traefik** - SSL reverse proxy with automatic Let's Encrypt
- **hashivault** - Secrets management

Data Stores:

- **redis** - Key-value cache and message broker
- **elasticsearch** - Search and analytics engine
- **minio** - S3-compatible object storage
- **mongodb** - Document database
- **influxdb3** - Time-series metrics database

Applications:

- **mattermost** - Team communication platform
- **grafana** - Metrics visualization dashboards
- **gitea** - Lightweight Git hosting
- **obsidian** - Note-taking and knowledge management

### Remote Host Deployment

```bash
# Deploy to remote host (e.g., podma)
./svc-manage.sh -h podma -i inventory/podma.yml redis prepare
./svc-manage.sh -h podma -i inventory/podma.yml redis deploy

# Verify remote service
./svc-manage.sh -h podma -i inventory/podma.yml redis verify

# Clean up remote host
./svc-manage.sh -h podma -i inventory/podma.yml redis remove
```

> **Note**: `svc-manage.sh` will prompt for your sudo password. This is required because containers create files with elevated ownership that your user cannot modify without privileges.

## 📋 Service Catalog

### Infrastructure Services

| Service | Purpose | Ports | SSL Domain | Role Path |
|---------|---------|-------|------------|-----------|
| **[Traefik](roles/traefik/README.md)** | HTTP reverse proxy with SSL termination | 8080, 8443, 9999 | `*.domain.com` | [roles/traefik](roles/traefik) |
| **[HashiVault](roles/hashivault/README.md)** | Secrets management and credential storage | 8200, 8201 | `vault.domain.com` | [roles/hashivault](roles/hashivault) |

### Data Storage Services

| Service | Purpose | Ports | SSL Domain | Role Path |
|---------|---------|-------|------------|-----------|
| **[Redis](roles/redis/README.md)** | Key-value cache and message broker | 6379, 8081 | `redis-ui.domain.com` | [roles/redis](roles/redis) |
| **[Elasticsearch](roles/elasticsearch/README.md)** | Search and analytics engine for logs | 9200, 8088 | `elasticsearch.domain.com` | [roles/elasticsearch](roles/elasticsearch) |
| **[MinIO](roles/minio/README.md)** | S3-compatible object storage | 9000, 9001 | `minio.domain.com` | [roles/minio](roles/minio) |
| **[MongoDB](roles/mongodb/README.md)** | NoSQL document database | 27017 | `mongodb.domain.com` | [roles/mongodb](roles/mongodb) |
| **[InfluxDB3](roles/influxdb3/README.md)** | Time-series database for metrics | 8086 | `influxdb.domain.com` | [roles/influxdb3](roles/influxdb3) |

### Application Services

| Service | Purpose | Ports | SSL Domain | Role Path |
|---------|---------|-------|------------|-----------|
| **[Mattermost](roles/mattermost/README.md)** | Team communication and notifications | 8065 | `mattermost.domain.com` | [roles/mattermost](roles/mattermost) |
| **[Grafana](roles/grafana/README.md)** | Metrics visualization and dashboards | 3001 | `grafana.domain.com` | [roles/grafana](roles/grafana) |
| **[Gitea](roles/gitea/README.md)** | Lightweight Git hosting service | 3000, 2222 | `gitea.domain.com` | [roles/gitea](roles/gitea) |
| **[Obsidian](roles/obsidian/README.md)** | Note-taking and knowledge management | TBD | `obsidian.domain.com` | [roles/obsidian](roles/obsidian) |

### Planned Services

| Service | Status | Purpose |
|---------|--------|---------|
| **Jepson** | 📋 Planned | Fuzzing framework for security testing |
| **Trivy** | 📋 Planned | Container vulnerability scanner |

## 🏗️ Architecture Overview

### Relationship with SOLTI Orchestrator

This collection is designed to work both **standalone** and **integrated** with the SOLTI orchestrator:

- **Standalone Mode**: Use `svc-manage.sh` and `svc-manage.sh` directly in this repository
- **Orchestrator Mode**: The [../mylab/](../mylab/) orchestrator provides:
  - Centralized inventory management across all SOLTI collections
  - Workflow automation (e.g., [deploy-fleur-workflow.sh](../mylab/deploy-fleur-workflow.sh))
  - Site-specific credentials and tokens (kept out of this collection)
  - Cross-collection service coordination

**Key Principle**: This collection contains **generic, reusable roles**. Site-specific data lives in `../mylab/`.

### The SOLTI Pattern

All services follow a consistent pattern based on the `_base` role:

```
┌─────────────────────────────────────────────────────────────────┐
│                        Service Layer                           │
├─────────────────┬─────────────────┬─────────────────┬─────────────┤
│     Redis       │  Elasticsearch  │   Mattermost    │   MinIO     │
│   (Testing)     │   (Analytics)   │  (Communication)│  (Storage)  │
└─────────────────┴─────────────────┴─────────────────┴─────────────┘
                              │
┌─────────────────────────────────────────────────────────────────┐
│                      Infrastructure Layer                       │
├─────────────────┬─────────────────┬─────────────────┬─────────────┤
│    Traefik      │   HashiVault    │     _base       │   Quadlets  │
│  (SSL Proxy)    │   (Secrets)     │   (Common)      │  (systemd)  │
└─────────────────┴─────────────────┴─────────────────┴─────────────┘
                              │
┌─────────────────────────────────────────────────────────────────┐
│                       Platform Layer                           │
├─────────────────┬─────────────────┬─────────────────┬─────────────┤
│     Podman      │     systemd     │    SELinux      │   Network   │
│  (Containers)   │   (Services)    │  (Security)     │   (ct-net)  │
└─────────────────┴─────────────────┴─────────────────┴─────────────┘
```

### Service Integration Flow

```mermaid
graph TD
    A[Developer] --> B[svc-manage.sh]
    A --> C[svc-manage.sh]
    
    B --> D[prepare]
    B --> E[deploy] 
    B --> F[remove]
    
    C --> G[verify]
    C --> H[configure]
    C --> I[backup]
    
    D --> J[_base/prepare]
    E --> K[_base/containers]
    F --> L[_base/cleanup]
    
    J --> M[Directories]
    J --> N[SELinux]
    K --> O[Quadlets]
    K --> P[systemd]
    
    subgraph "Service Layer"
        Q[Redis]
        R[Elasticsearch] 
        S[Mattermost]
        T[MinIO]
    end
    
    subgraph "Infrastructure"
        U[Traefik SSL]
        V[HashiVault]
        W[Container Network]
    end
    
    O --> Q
    O --> R
    O --> S
    O --> T
    
    Q --> U
    R --> U
    S --> U
    T --> U
```

## 🛠️ Management Interface

### Unified Script — `svc-manage.sh` *(preliminary)*

> **Note**: `svc-manage.sh` is under active testing. The original `svc-manage.sh` and
> `svc-manage.sh` are unchanged and remain the stable interface. Use the unified script
> for evaluation only until this notice is removed.

`svc-manage.sh` merges both scripts into a single command. The `<command>` argument
self-routes: `prepare`/`deploy`/`remove` run the full role (state mode); anything
else runs a task inside the role (task mode).

```bash
# State commands — always use --become (password probed automatically)
./svc-manage.sh redis prepare
./svc-manage.sh redis deploy
./svc-manage.sh redis remove
DELETE_DATA=true ./svc-manage.sh redis remove

# Task commands — no sudo unless -K
./svc-manage.sh redis verify
./svc-manage.sh -K redis configure
./svc-manage.sh redis check_upgrade

# Remote host
./svc-manage.sh -h podma -i inventory/podma.yml redis deploy
```

The generated playbooks are simpler than the originals — Matrix pre/post tasks are
removed from the YAML (the optional `bin/matrix-log.py` shell call is kept).

See [docs/ideas/unified-script.md](docs/ideas/unified-script.md) for the full design
rationale and decision log.

---

### Primary Commands

#### Service Lifecycle (`svc-manage.sh`)

```bash
# System preparation (one-time per service)
./svc-manage.sh <service> prepare

# Deploy and start service
./svc-manage.sh <service> deploy

# Remove service (preserves data by default)
./svc-manage.sh <service> remove
```

**Note**: Requires sudo password - containers create files with elevated ownership requiring privilege escalation for prepare/deploy/remove operations.

#### Service Operations (`svc-manage.sh`)

```bash
# Execute verification tasks
./svc-manage.sh <service> verify

# Run service-specific tasks
./svc-manage.sh <service> configure
./svc-manage.sh <service> backup
./svc-manage.sh <service> initialize

# Use sudo for privileged operations
./svc-manage.sh -K <service> <task>
```

### Script Features

- **Dynamic playbook generation** - Creates Ansible playbooks on-the-fly
- **Inventory integration** - Uses your inventory variables and defaults
- **Error handling** - Preserves generated playbooks on failure for debugging
- **Cleanup automation** - Removes successful temporary playbooks
- **Flexible task execution** - Any role task file can be executed independently

## 🌐 SSL and Networking

### Automatic SSL with Traefik

When Traefik is deployed, all services automatically get SSL termination:

```bash
# Deploy Traefik first
./svc-manage.sh traefik prepare
./svc-manage.sh traefik deploy

# Now all other services get automatic SSL
./svc-manage.sh redis deploy     # → https://redis-ui.yourdomain.com
./svc-manage.sh mattermost deploy # → https://mattermost.yourdomain.com
```

### DNS Requirements

Point wildcard DNS to your development machine:

```
*.yourdomain.com → 192.168.1.100
```

### Container Networking

All services use a common network with consistent DNS:

```yaml
service_network: "ct-net"
service_dns_servers: ["1.1.1.1", "8.8.8.8"]
service_dns_search: "yourdomain.com"
```

## 🔧 System Requirements

### Minimum Requirements

- **OS**: RHEL 9+, CentOS 9+, Debian 12+, Ubuntu 22.04+
- **Podman**: 4.x or later
- **systemd**: User services enabled (`loginctl enable-linger $USER`)
- **Memory**: 4GB RAM minimum, 8GB recommended
- **Storage**: 20GB free space for service data

### Recommended Setup

- **CPU**: 4+ cores for multiple concurrent services
- **Memory**: 16GB for full service stack
- **Storage**: SSD storage for better I/O performance
- **Network**: Stable internet for Let's Encrypt certificates

### Prerequisites Installation

```bash
# RHEL/CentOS/Rocky Linux
sudo dnf install podman ansible-core python3-pip
pip3 install --user containers.podman

# Debian/Ubuntu  
sudo apt install podman ansible python3-pip
pip3 install --user containers.podman

# Enable user services
loginctl enable-linger $USER
```

## 📁 Project Structure

```
solti-podman/
├── roles/                          # Service role definitions
│   ├── _base/                      # Common functionality
│   │   ├── tasks/
│   │   │   ├── prepare.yml         # Directory and permission setup
│   │   │   ├── networks.yml        # Container networking
│   │   │   └── cleanup.yml         # Service removal
│   │   └── defaults/main.yml       # Common defaults
│   │
│   ├── redis/                      # Redis key-value store
│   ├── elasticsearch/              # Search and analytics
│   ├── hashivault/                 # Secrets management
│   ├── mattermost/                 # Team communication
│   ├── traefik/                    # SSL reverse proxy
│   └── minio/                      # S3-compatible storage
│
├── inventory.yml                   # Service configuration
├── ansible.cfg                     # Ansible settings
├── svc-manage.sh                   # Service lifecycle management
├── svc-manage.sh                     # Task execution wrapper
└── README.md                       # This file
```

### Role Structure Pattern

Each service role follows this structure:

```
roles/<service>/
├── defaults/main.yml               # Default variables
├── handlers/main.yml               # Service restart handlers
├── meta/main.yml                   # Role metadata
├── tasks/
│   ├── main.yml                   # Role entry point
│   ├── prepare.yml                # System preparation
│   ├── prerequisites.yml          # Configuration setup
│   ├── quadlet_rootless.yml       # Container deployment
│   ├── verify.yml                 # Health verification
│   └── <service-specific>.yml     # Custom tasks
└── templates/
    ├── <service>.conf.j2          # Service configuration
    └── <service>.env.j2           # Environment variables
```

## 🔐 Security Model

### Container Security

- **Rootless containers** - All services run without root privileges
- **SELinux integration** - Proper security contexts on RHEL systems  
- **Network isolation** - Services communicate via dedicated container network
- **Resource limits** - Memory and CPU constraints prevent resource exhaustion

### Access Control

- **Localhost binding** - Services bind to 127.0.0.1 by default
- **Password protection** - All services require authentication
- **SSL/TLS encryption** - Traefik provides automatic HTTPS
- **API tokens** - Role-based access where supported

### Data Protection

- **Volume encryption** - Data stored in user directories with proper permissions
- **Backup integration** - Services support data backup and restore
- **Secrets management** - HashiVault integration for credential storage

## 🧪 Development Workflows

### Testing New Features

```bash
# Create isolated test environment
./svc-manage.sh redis deploy
./svc-manage.sh elasticsearch deploy

# Run your tests against the services
pytest tests/ --redis-url=localhost:6379 --es-url=localhost:9200

# Analyze results
./svc-manage.sh redis verify
./svc-manage.sh elasticsearch verify

# Clean up
./svc-manage.sh redis remove
./svc-manage.sh elasticsearch remove
```

### Service Development

```bash
# Test single service changes
./svc-manage.sh myservice prepare
./svc-manage.sh myservice deploy
./svc-manage.sh myservice verify

# Make changes to role
vim roles/myservice/tasks/main.yml

# Redeploy with changes
./svc-manage.sh myservice deploy
./svc-manage.sh myservice verify
```

### Iterative Development with Data Persistence

The `-K` flag combined with data preservation enables rapid "iterate until you get it right" workflow:

```bash
# Initial deployment
./svc-manage.sh elasticsearch deploy

# Test and discover issues
./svc-manage.sh elasticsearch verify

# Remove container (data preserved by default)
./svc-manage.sh elasticsearch remove

# Modify role: edit tasks, templates, configuration
vim roles/elasticsearch/tasks/prerequisites.yml

# Redeploy with your changes - data still intact
./svc-manage.sh elasticsearch deploy

# Your test data, indices, and configurations persist!
# Repeat this cycle until working correctly
```

**Key Benefits**:

- **Data persists across cycles**: Elasticsearch indices, Mattermost channels, database records remain intact
- **Faster iteration**: No need to recreate test data after each change
- **True testing**: Work with realistic data throughout development

**Data-Centric Services** (benefit from persistence):

- elasticsearch (indices, mappings)
- mattermost (channels, messages, users)
- minio (buckets, objects)
- hashivault (secrets, policies)

**Stateless Services** (less critical):

- redis (just cache)
- traefik (just proxy configuration)

**When to Reset Data**:

```bash
# Set in inventory.yml for full cleanup
elasticsearch_delete_data: true
./svc-manage.sh elasticsearch remove  # Removes data directories
```

### Integration Testing

```bash
# Deploy full stack
for service in traefik redis elasticsearch mattermost; do
    ./svc-manage.sh $service prepare
    ./svc-manage.sh $service deploy
done

# Run integration tests
./svc-manage.sh traefik verify
for service in redis elasticsearch mattermost; do
    ./svc-manage.sh $service verify
done

# Test cross-service communication
./test-integration.sh
```

## 🔄 Data Management

### Backup Strategy

Each service supports backup operations:

```bash
# Backup service data
./svc-manage.sh <service> backup

# Backup with compression
./svc-manage.sh <service> backup --compress

# Backup to specific location
./svc-manage.sh <service> backup --dest /backup/location
```

### Data Persistence

- **Data preservation** - `remove` command preserves data by default
- **Complete cleanup** - Set `<SERVICE>_DELETE_DATA=true` to remove all data
- **Volume management** - Data stored in `~/service-data/` directories
- **Migration support** - Data directories can be moved/copied between systems

### Disaster Recovery

```bash
# Backup critical service data
for service in hashivault mattermost; do
    ./svc-manage.sh $service backup
done

# Restore from backup
./svc-manage.sh <service> restore --from /backup/location

# Verify restored service
./svc-manage.sh <service> verify
```

## 🎛️ Monitoring and Observability

### Health Monitoring

```bash
# Check all service status
systemctl --user status | grep -E "(redis|elasticsearch|mattermost)"

# Resource utilization
podman stats --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}"

# Network connectivity
./svc-manage.sh traefik verify
```

### Log Aggregation

```bash
# Centralized logging via Elasticsearch
./svc-manage.sh elasticsearch deploy

# Configure log forwarding (example)
for service in redis mattermost; do
    ./svc-manage.sh $service configure-logging
done

# Search logs via Elasticvue
open https://elasticsearch.yourdomain.com:8088
```

### Performance Monitoring

```bash
# Service-specific metrics
./svc-manage.sh redis info
./svc-manage.sh elasticsearch stats
./svc-manage.sh mattermost metrics

# Container resource usage
podman stats --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}\t{{.BlockIO}}"
```

## 🔧 Troubleshooting

### Common Issues

**Services won't start**

```bash
# Check systemd status
systemctl --user status <service>-pod

# Check container logs
podman logs <service>-svc

# Verify directory permissions
ls -la ~/<service>-data/
```

**SSL certificates not working**

```bash
# Check Traefik status
./svc-manage.sh traefik verify

# Verify DNS configuration
dig +short *.yourdomain.com

# Check certificate logs
podman logs traefik-svc | grep -i acme
```

**Network connectivity issues**

```bash
# Check container network
podman network inspect ct-net

# Test inter-service communication
podman exec redis-svc ping elasticsearch-svc

# Verify port bindings
ss -tlnp | grep -E "(6379|9200|8065)"
```

### Debug Mode

```bash
# Enable debug logging
export SOLTI_DEBUG=1

# Run with verbose output
./svc-manage.sh <service> deploy -vvv

# Check generated playbooks
ls -la tmp/<service>-*.yml
```

## 🤝 Contributing

### Adding New Services

1. Follow the [Service Template](service-template.md)
2. Implement the standard task files
3. Add Traefik integration labels
4. Include comprehensive verification tasks
5. Update management scripts as needed

### Development Guidelines

1. **Consistency** - Follow established patterns
2. **Documentation** - Include comprehensive README
3. **Testing** - Add verification tasks
4. **Security** - Implement proper access controls
5. **Integration** - Support Traefik SSL and HashiVault secrets

### Testing Changes

```bash
# Test role syntax
ansible-playbook --syntax-check roles/<service>/tasks/main.yml

# Test deployment
./svc-manage.sh <service> prepare
./svc-manage.sh <service> deploy
./svc-manage.sh <service> verify

# Test cleanup
./svc-manage.sh <service> remove
```

### Molecule Testing

**⚠️ Note**: The `run-podman-tests.sh` script currently does not work for local nested container testing due to rootless Podman limitations (newuidmap/newgidmap permission errors). It works correctly in GitHub CI (which uses VMs, not nested containers).

**Recommended testing approaches**:

1. **Local testing** - Deploy directly to localhost:

   ```bash
   ./svc-manage.sh redis deploy && ./svc-manage.sh redis verify
   ```

2. **GitHub CI** - Automated testing runs in VMs on push/PR

3. **Proxmox testing** - `run-proxmox-tests.sh` (coming soon) - Uses real VMs

The script syntax for reference (works in GitHub CI):

```bash
# Test service on all platforms (GitHub CI only)
./run-podman-tests.sh --services redis

# View test results
cat verify_output/debian/consolidated_test_report.md
```

See [molecule/README.md](molecule/README.md) for comprehensive testing documentation and explanation of the nested container limitation.

## 📚 Additional Resources

### Documentation

- [Service Template](service-template.md) - Template for creating new services
- [Traefik Integration Guide](traefik-integration.md) - SSL setup and configuration
- [Security Best Practices](security-guide.md) - Security recommendations
- [Performance Tuning](performance-guide.md) - Optimization guidelines

### External References

- [Podman Documentation](https://docs.podman.io/)
- [Quadlets Guide](https://docs.podman.io/en/latest/markdown/podman-systemd.unit.5.html)
- [Ansible Collections](https://docs.ansible.com/ansible/latest/collections_guide/)
- [Traefik Documentation](https://doc.traefik.io/traefik/)

## 📄 License

MIT License - See [LICENSE](LICENSE) file for details.

## 👨‍💻 Maintained By

**Jackaltx** - Created for development testing workflows with significant assistance from Claude AI for pattern development and documentation.

### Project Goals

This project aims to provide:

- Lightweight alternatives to heavy VM-based development environments
- Consistent patterns for containerized service deployment
- Easy-to-use management interfaces for rapid iteration
- Production-ready security and monitoring capabilities
- Educational examples of modern container orchestration

### Support

- **Issues**: Report bugs or request features via GitHub issues
- **Documentation**: Comprehensive README files in each role
- **Community**: Share your service implementations and improvements

---

## 🤖 Metadata for AI Tools

This section provides structured information for AI documentation tools and code assistants.

### Collection Metadata

```yaml
collection_name: jackaltx.solti_podman
collection_type: ansible_collection
namespace: jackaltx
version: 1.0.0
container_runtime: podman
service_manager: systemd
deployment_mode: rootless
network_model: shared_bridge
```

### Key Files Reference

| File | Purpose | Used By |
|------|---------|---------|
| [svc-manage.sh](svc-manage.sh) | Lifecycle (prepare/deploy/remove) + any task (verify/configure/backup/...) | Human operators, orchestrator, CI/CD |
| [inventory.yml](inventory.yml) | Service configuration variables | Ansible playbooks |
| [ansible.cfg](ansible.cfg) | Ansible settings and vault config | Ansible engine |
| [roles/_base/](roles/_base/) | Common functionality for all services | All service roles |
| [CLAUDE.md](CLAUDE.md) | AI assistant context and patterns | Claude Code, AI tools |

### Service Role Structure

All service roles follow this standard structure:

```text
roles/<service>/
├── defaults/main.yml          # Default variables
├── handlers/main.yml          # systemd restart handlers
├── tasks/
│   ├── main.yml              # Entry point (includes other tasks)
│   ├── prepare.yml           # Directory/permission setup
│   ├── prerequisites.yml     # Service-specific config
│   ├── quadlet_rootless.yml  # Container deployment
│   └── verify.yml            # Health checks
├── templates/
│   ├── <service>.conf.j2     # Configuration files
│   └── <service>.env.j2      # Environment variables
└── README.md                 # Service-specific documentation
```

### Common Ansible Variables

```yaml
# Network Configuration
service_network: "ct-net"
service_dns_servers: ["1.1.1.1", "8.8.8.8"]
service_dns_search: "{{ domain }}"
domain: "example.com"

# Service Paths
<service>_data_dir: "{{ ansible_env.HOME }}/<service>-data"
<service>_config_dir: "{{ <service>_data_dir }}/config"

# Container Lifecycle
<service>_delete_data: false    # Preserve data on remove
<service>_delete_images: false  # Preserve images on remove

# Security
ansible_become: true            # Required for prepare/deploy/remove
secure_logging: true            # Hide credentials in logs
```

### Related Documentation

- **Project Overview**: [Solit Documentation](https://solti.jackaltx.com/) - SOLTI Collections Suite overview
- **Monitoring**: [../solti-monitoring/README.md](https://github.com/jackaltx/solti-monitoring/README.md) - Metrics and logging
- **Ensemble**: [../solti-ensemble/README.md](https://github.com/jackaltx/solti-ensemble/README.md) - Shared infrastructure services

---

*Happy containerizing! 🐋*
