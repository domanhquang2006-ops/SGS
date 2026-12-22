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
