#!/usr/bin/env bash
#
# run-proxmox-tests.sh - Run a molecule scenario on Proxmox
#
# clone (default): fresh linked clone of the latest rocky9/rocky10 template,
#                  destroyed after the run (molecule/proxmox-clone)
# podma:           the long-lived podma VM (molecule/proxmox)
#
# Usage:
#   ./run-proxmox-tests.sh -s redis
#   ./run-proxmox-tests.sh -d rocky10 -s redis
#   ./run-proxmox-tests.sh -n <slot> -d rocky10     # slots: CLONE_SLOTS_FILE (private)
#   ./run-proxmox-tests.sh -t podma -s redis,traefik

cd "$(dirname "$(readlink -f "$0")")" || exit 1  # paths below are collection-relative

# Source lab secrets (LAB_TLD, LINODE_TOKEN, etc.)
if [ -f ~/.secrets/LabProvision ]; then
    source ~/.secrets/LabProvision
fi

# Defaults
TARGET="clone"
DISTRO="rocky9"
SLOT=""  # default: clone_default_slot in the slots file
# Where/how big each clone is: private slot file (topology + sizes), example in the repo
CLONE_SLOTS_FILE="${CLONE_SLOTS_FILE:-../solti-inventory/proxmox-clones.yml}"
[ -f "$CLONE_SLOTS_FILE" ] || CLONE_SLOTS_FILE="molecule/proxmox-clone/clone-slots.example.yml"
CLONE_DISTROS="rocky9 rocky10"  # RHEL-family templates on the Proxmox node
SERVICES=""
# On-machine profile for a fresh clone: everything except traefik/dns_manager
# (those need public DNS + Linode; test them on podma with -t podma).
CLONE_SERVICES="redis,mongodb,influxdb3,grafana,obsidian,elasticsearch,gitea,hashivault,rustfs"
PODMA_SERVICES="redis,traefik"
OUTPUT_DIR="./verify_output"
DATE_STAMP=$(date +%Y%m%d-%H%M%S)

show_help() {
    cat << EOF
Usage: ${0##*/} [OPTIONS]
Run a molecule scenario on Proxmox.

Targets:
  clone  (default) fresh linked clone of the latest template on the Proxmox node, destroyed after
         the run (molecule/proxmox-clone). On-machine profile: no traefik/DNS.
  podma  the long-lived podma VM (molecule/proxmox), incl. traefik.

Options:
    -h, --help              Display this help and exit
    -t, --target TARGET    clone (default) or podma
    -d, --distro DISTRO    clone template: rocky9 (default) or rocky10
    -n, --slot SLOT        clone slot (node, VMID, IP, memory, cores, disk) from
                           \$CLONE_SLOTS_FILE (now: ${CLONE_SLOTS_FILE});
                           default: its clone_default_slot. One run per slot at a
                           time; different slots run in parallel
    -s, --services SVCS    Comma-separated services to test
                           Default (clone): ${CLONE_SERVICES}
                           Default (podma): ${PODMA_SERVICES}
                           Valid: see molecule/vars/services.yml

Examples:
    ${0##*/}                            # all on-machine services on a fresh clone
    ${0##*/} -s redis,hashivault        # subset on a fresh clone
    ${0##*/} -d rocky10 -s redis        # fresh Rocky 10 clone
    ${0##*/} -n <slot-b> -d rocky10     # second slot, alongside a default-slot run
    ${0##*/} -t podma -s redis,traefik  # podma, incl. traefik
    ${0##*/} --services redis
    ${0##*/} -s redis,traefik
    ${0##*/} -s hashivault
EOF
}

while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_help
            exit 0
            ;;
        -t|--target)
            TARGET="$2"
            shift 2
            ;;
        -d|--distro)
            DISTRO="$2"
            shift 2
            ;;
        -n|--slot|--node)
            SLOT="$2"
            shift 2
            ;;
        -s|--services)
            SERVICES="$2"
            shift 2
            ;;
        --services=*)
            SERVICES="${1#*=}"
            shift
            ;;
        *)
            echo "Unknown option: $1"
            show_help
            exit 1
            ;;
    esac
done

# Validate services
case "$TARGET" in
    clone) SCENARIO="proxmox-clone"; SERVICES="${SERVICES:-$CLONE_SERVICES}" ;;
    podma) SCENARIO="proxmox";       SERVICES="${SERVICES:-$PODMA_SERVICES}" ;;
    *) echo "Unknown target: $TARGET (clone|podma)"; exit 1 ;;
esac
TEST_NAME="$SCENARIO"
if [ "$TARGET" = clone ]; then
    if [[ " $CLONE_DISTROS " != *" $DISTRO "* ]]; then
        echo "Unknown distro: $DISTRO ($CLONE_DISTROS)"; exit 1
    fi
    export CLONE_DISTRO="$DISTRO"
    # Resolve the slot from the slots file (molecule reads the same file via CLONE_SLOT)
    SLOT_INFO=$(python3 - "$CLONE_SLOTS_FILE" "$SLOT" <<'PY'
import sys, yaml
data = yaml.safe_load(open(sys.argv[1]))
slots = data.get("clone_slots", {})
name = sys.argv[2] or data.get("clone_default_slot", "")
if name not in slots:
    sys.exit(f"Unknown slot '{name}' (have: {' '.join(slots)}) in {sys.argv[1]}")
s = slots[name]
missing = [k for k in ("node", "vmid", "ip", "gateway", "netmask", "memory", "cores", "disk") if k not in s]
if missing:
    sys.exit(f"Slot '{name}' is missing: {', '.join(missing)}")
print(name, s["node"], s["vmid"], s["ip"], s["memory"], s["cores"], s["disk"])
PY
    ) || exit 1
    read -r SLOT SLOT_NODE SLOT_VMID SLOT_IP SLOT_MEM SLOT_CORES SLOT_DISK <<< "$SLOT_INFO"
    export CLONE_SLOTS_FILE="$(readlink -f "$CLONE_SLOTS_FILE")" CLONE_SLOT="$SLOT"
    # Own molecule state per slot, so parallel runs don't reset each other
    export MOLECULE_EPHEMERAL_DIRECTORY="${HOME}/.ansible/tmp/molecule.proxmox-clone-${SLOT}"
    TEST_NAME="${SCENARIO}-${SLOT}-${DISTRO}"
fi

valid_services=($(grep -oE '^  [a-z0-9_]+:' molecule/vars/services.yml | tr -d ' :'))  # single source: molecule/vars/services.yml
IFS=',' read -ra SVCS_ARRAY <<< "$SERVICES"
for svc in "${SVCS_ARRAY[@]}"; do
    found=0
    for valid_svc in "${valid_services[@]}"; do
        if [ "$svc" = "$valid_svc" ]; then
            found=1
            break
        fi
    done
    if [ $found -eq 0 ]; then
        echo "Error: Invalid service '$svc'"
        echo "Valid services: ${valid_services[*]}"
        exit 1
    fi
done

mkdir -p "$OUTPUT_DIR"
LOG_FILE="${OUTPUT_DIR}/${TEST_NAME}-test-${DATE_STAMP}.out"

export MOLECULE_SERVICES="$SERVICES"
# Run record (molecule/shared/run-record): one run_id for every platform in this run
RUN_STARTED="${RUN_STARTED:-$(date -u +%Y-%m-%dT%H:%M:%SZ)}"
RUN_ID="${RUN_ID:-solti-podman-$(date -u -d "$RUN_STARTED" +%Y%m%dT%H%M%SZ)-$(od -An -N2 -tx1 /dev/urandom | tr -d ' \n')}"
export RUN_ID RUN_STARTED RUN_RECORD_TOOL="run-proxmox-tests.sh"

{
    echo "=== Molecule Proxmox Test Configuration ==="
    echo "Date:     $(date)"
    echo "Services: $SERVICES"
    echo "Target:   ${TARGET} (scenario ${SCENARIO})"
    [ "$TARGET" = clone ] && echo "Clone:    ${DISTRO}, slot ${SLOT}: ${SLOT_NODE} VMID ${SLOT_VMID} ${SLOT_IP}, ${SLOT_MEM} MiB, ${SLOT_CORES} cores, ${SLOT_DISK}"
    echo "Log:      $LOG_FILE"
    echo "==========================================="
    echo
} | tee "$LOG_FILE"

# Activate virtual environment if present
if [ -d "solti-venv" ]; then
    source solti-venv/bin/activate
elif [ -d "../solti-venv" ]; then
    source ../solti-venv/bin/activate
fi

# Re-source secrets (may not have been loaded at top if file appeared after venv)
source ~/.secrets/LabProvision 2>/dev/null || true

TEMP_OUTPUT=$(mktemp)
{
    # Clear molecule state first: with no create/destroy in the sequence, a leftover
    # prepared=true (e.g. from a manual `molecule prepare`) makes `test` skip the
    # clean-slate prepare and converge then trips "already prepared".
    molecule reset -s "$SCENARIO" 2>&1
    molecule test -s "$SCENARIO" 2>&1
    echo $? > "$TEMP_OUTPUT"
} | tee -a "$LOG_FILE"

TEST_EXIT_CODE=$(cat "$TEMP_OUTPUT")
rm -f "$TEMP_OUTPUT"

{
    echo
    echo "=== Test Summary ==="
    echo "Completed: $(date)"
    if [ "$TEST_EXIT_CODE" -eq 0 ]; then
        echo "Status: SUCCESS"
    else
        echo "Status: FAILED (exit $TEST_EXIT_CODE)"
    fi
} | tee -a "$LOG_FILE"

ln -sf "$(basename "${LOG_FILE}")" "${OUTPUT_DIR}/latest_${TEST_NAME//-/_}_test.out"

if [ "$TEST_EXIT_CODE" -eq 0 ]; then
    echo "Tests completed successfully. Log: $LOG_FILE"
    exit 0
else
    echo "Tests failed. Log: $LOG_FILE"
    exit 1
fi
