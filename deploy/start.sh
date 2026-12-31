#!/bin/sh
# web: run the site. init: first install. upgrade: update the sgs addon.
set -eu
umask 077
: "${PGHOST:?}" "${PGUSER:?}" "${PGPASSWORD:?}" "${PGDATABASE:?}" "${ODOO_ADMIN_PASSWD:?}"

export ODOO_RC=/tmp/sgs-odoo.conf
cat > "$ODOO_RC" <<EOF
[options]
addons_path = /mnt/extra-addons
data_dir = /var/lib/odoo
admin_passwd = $ODOO_ADMIN_PASSWD
list_db = False
proxy_mode = True
workers = 0
max_cron_threads = 1
db_maxconn = 16
EOF
unset ODOO_ADMIN_PASSWD

case "${1:-web}" in
    web)
        # Upgrade the DB only when the addon code changed. On failure, never start the site.
        want=$(cd /mnt/extra-addons/sgs && find . -type f ! -path './tests/*' ! -name '*.pyc' \
            | LC_ALL=C sort | xargs sha256sum | sha256sum | cut -c1-64)
        have=$(psql -qAtc "SELECT value FROM ir_config_parameter WHERE key='sgs.addon_checksum'")
        if [ "$want" != "$have" ]; then
            code=0
            odoo -u sgs --stop-after-init --no-http >/tmp/upgrade.log 2>&1 || code=$?
            cat /tmp/upgrade.log
            if [ "$code" -ne 0 ] || grep -Eq ' (ERROR|CRITICAL) ' /tmp/upgrade.log; then
                echo "SGS upgrade failed" >&2
                exit 1
            fi
            psql -qc "INSERT INTO ir_config_parameter (key, value, create_uid, write_uid, create_date, write_date)
                VALUES ('sgs.addon_checksum', '$want', 1, 1, now(), now())
                ON CONFLICT (key) DO UPDATE SET value = excluded.value, write_date = now()"
        fi
        # Render uses PORT for the website, not for PostgreSQL.
        exec odoo --http-port="${PORT:-10000}"
        ;;
    init)
        : "${SGS_SETUP_ADMIN_PASSWORD:?}" "${SGS_PUBLIC_URL:?}"
        odoo -i sgs --with-demo --stop-after-init --no-http
        exec odoo shell --no-http < /usr/local/share/sgs-setup.py
        ;;
    upgrade)
        exec odoo -u sgs --stop-after-init --no-http
        ;;
    *)
        echo "Use: web, init or upgrade" >&2
        exit 2
        ;;
esac
