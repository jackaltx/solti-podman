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
#   ./run-proxmox-tests.sh -t podma -s redis,traefik

cd "$(dirname "$(readlink -f "$0")")" || exit 1  # paths below are collection-relative

# Source lab secrets (LAB_TLD, LINODE_TOKEN, etc.)
if [ -f ~/.secrets/LabProvision ]; then
    source ~/.secrets/LabProvision
fi

# Defaults
TARGET="clone"
DISTRO="rocky9"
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
    -s, --services SVCS    Comma-separated services to test
                           Default (clone): ${CLONE_SERVICES}
                           Default (podma): ${PODMA_SERVICES}
                           Valid: see molecule/vars/services.yml

Examples:
    ${0##*/}                            # all on-machine services on a fresh clone
    ${0##*/} -s redis,hashivault        # subset on a fresh clone
    ${0##*/} -d rocky10 -s redis        # fresh Rocky 10 clone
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
    TEST_NAME="${SCENARIO}-${DISTRO}"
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

{
    echo "=== Molecule Proxmox Test Configuration ==="
    echo "Date:     $(date)"
    echo "Services: $SERVICES"
    echo "Target:   ${TARGET} (scenario ${SCENARIO})"
    [ "$TARGET" = clone ] && echo "Distro:   ${DISTRO}"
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
