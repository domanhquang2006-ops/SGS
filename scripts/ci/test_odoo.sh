#!/usr/bin/env bash
# Run from the repository root with a separate checkout of the target revision.
set -euo pipefail
base=$(cd "${1:?path to baseline checkout required}" && pwd)
test -f "$base/odoo_addons/sgs/__manifest__.py"
export COMPOSE_DISABLE_ENV_FILE=1 SGS_AI_MODE=demo SGS_CHAT_API_ENABLED=1
export GEMINI_API_KEY='' GROK_API_KEY='' SGS_AI_FALLBACK=0
POSTGRES_PASSWORD=$(openssl rand -hex 24)
ODOO_ADMIN_PASSWD=$(openssl rand -hex 24)
SGS_TEST_PASS=$(openssl rand -hex 24)
export POSTGRES_PASSWORD ODOO_ADMIN_PASSWD SGS_TEST_PASS
export PASSWORD="$POSTGRES_PASSWORD"
compose=(-f docker-compose.yml)
if [[ -f docker-compose.team.yml ]]; then compose+=(-f docker-compose.team.yml); fi
docker compose --env-file /dev/null "${compose[@]}" config --quiet

project="sgs-ci-$(openssl rand -hex 8)"
db="$project-db"
web="$project-web"
logs=$(mktemp -d)
cleanup() {
    docker ps -aq --filter "network=$project" | xargs -r docker rm -fv >/dev/null 2>&1 || true
    docker volume rm "$project-files" >/dev/null || true
    docker network rm "$project" >/dev/null || true
}
trap cleanup EXIT
docker network create "$project" >/dev/null
docker volume create "$project-files" >/dev/null
docker run -d --name "$db" --network "$project" -e POSTGRES_USER=odoo \
    -e POSTGRES_PASSWORD -e POSTGRES_DB=postgres postgres:16 >/dev/null
odoo=(--network "$project" -e HOST="$db" -e USER=odoo -e PASSWORD
      -e SGS_AI_MODE -e SGS_CHAT_API_ENABLED -e SGS_AI_FALLBACK -e GEMINI_API_KEY -e GROK_API_KEY
      -v "$project-files:/var/lib/odoo")
addon="$PWD/odoo_addons"
fresh=sgs_poc02_ci

# https://www.odoo.com/documentation/19.0/developer/reference/cli.html
run_suite() {
    local phase=$1 source=$2 database=$3 action=$4 log="$logs/$1.log"
    local expected actual
    expected=$(grep -hE '^ +def test_[A-Za-z0-9_]+\(' "$source"/sgs/tests/*.py | wc -l)
    echo "Running $phase (at least $expected Python tests)"
    if ! docker run --rm "${odoo[@]}" -v "$source:/mnt/extra-addons:ro" odoo:19.0 odoo -d "$database" \
            "$action" sgs --with-demo --stop-after-init --max-cron-threads=0 \
            --test-tags /sgs >"$log" 2>&1 ||
            grep -Eq ' (ERROR|CRITICAL) ' "$log" ||
            ! grep -E 'odoo.tests.result: 0 failed, 0 error\(s\) of [1-9][0-9]* tests' "$log"; then
        tail -n 100 "$log"
        return 1
    fi
    actual=$(sed -nE 's/.*odoo\.tests\.result: 0 failed, 0 error\(s\) of ([0-9]+) tests.*/\1/p' "$log" | tail -n 1)
    if [[ -z "$actual" || "$actual" -lt "$expected" ]]; then
        echo "$phase: only $actual of at least $expected Python tests ran" >&2
        return 1
    fi
}
# The upgrade chain uses its own database, so it runs beside the fresh install.
(
    run_suite baseline "$base/odoo_addons" sgs_upgrade -i
    run_suite upgrade "$addon" sgs_upgrade -u
    run_suite repeat "$addon" sgs_upgrade -u
) &
upgrade_chain=$!
run_suite fresh "$addon" "$fresh" -i

docker run --rm -i "${odoo[@]}" -v "$addon:/mnt/extra-addons:ro" -e SGS_TEST_PASS odoo:19.0 \
    odoo shell -d "$fresh" --no-http <<'PY' | tee "$logs/poc.log"
import os
from odoo.addons.sgs.tests.test_transfer_concurrency import run_poc

run_poc(env)
env.ref("base.user_admin").write({"login": "admin", "password": os.environ["SGS_TEST_PASS"]})
env.cr.commit()
PY
test "$(grep -c '^POC-02 .*stock unchanged' "$logs/poc.log")" -eq 3

# HOOT has a time limit, so let the upgrade chain finish first.
wait "$upgrade_chain"
docker run -d --name "$web" "${odoo[@]}" -v "$addon:/mnt/extra-addons:ro" -p 127.0.0.1::8069 \
    odoo:19.0 odoo -d "$fresh" --db-filter="^$fresh$" --max-cron-threads=0 >/dev/null
url="http://$(docker port "$web" 8069/tcp)"
curl -fsS --retry-all-errors --retry 30 --retry-delay 1 --connect-timeout 3 --max-time 10 "$url/web/health"
unset POSTGRES_PASSWORD ODOO_ADMIN_PASSWD PASSWORD
node scripts/ci/test_hoot.mjs "$url" "$fresh"
