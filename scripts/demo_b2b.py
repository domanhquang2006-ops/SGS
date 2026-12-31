"""Manage the isolated SGS-31 demo with the project's existing Compose files."""

import argparse
import getpass
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "sgs31-demo"
DATABASE = "sgs31_b2b"
COMPOSE = [
    "docker", "compose", "-p", PROJECT,
    "-f", "docker-compose.yml", "-f", "docker-compose.team.yml",
]

# The image appends DB arguments after the subcommand, but 'odoo db' expects
# them before 'init'. Expand secrets only inside the ephemeral container.
INIT = f"""
exec odoo db --db_host db --db_port 5432 --db_user "$USER" --db_password "$PASSWORD" \
    --data-dir /var/lib/odoo init {DATABASE} --force --country VN \
    --password "$SGS_DEMO_PASSWORD"
"""

# All-module demo installation selects Odoo's generic USD chart. Load only the
# SGS manifest after installing the Vietnamese chart, before any demo receipt.
SEED = """
from odoo.modules.loading import load_demo
from odoo.modules.module_graph import ModuleGraph

module = env.ref('base.module_sgs')
if module.demo or env.company.currency_id.name != 'VND':
    raise RuntimeError('Expected a fresh Vietnamese database before seeding')
graph = ModuleGraph(env.cr, mode='load')
graph.extend(env['ir.module.module'].search([('state', '=', 'installed')]).mapped('name'))
package = next(node for node in graph if node.name == 'sgs')
if not load_demo(env, package, {}, 'init'):
    raise RuntimeError('SGS demo data did not load')
module.demo = True
"""

REQUIRE_DEMO = """
module = env.ref('base.module_sgs')
if module.state != 'installed' or not module.demo:
    raise RuntimeError('Expected an installed SGS demo database')
if env.company.currency_id.name != 'VND':
    raise RuntimeError('Expected VND in the isolated demo database')
"""

CHECK = REQUIRE_DEMO + """
for vendor in ('a', 'b'):
    order = env.ref('sgs.b2b_po_' + vendor)
    if (len(order.order_line) != 2 or len(order.picking_ids) != 1 or
            order.picking_ids.state != 'done' or order.currency_id.name != 'VND'):
        raise RuntimeError('Incomplete demo purchase: ' + vendor)
locations = [env.ref('sgs.warehouse_wh_' + code).lot_stock_id for code in ('central', 'hn', 'hcm')]
locations.append(env.ref('base.main_company').internal_transit_location_id)
print('SKU             WH-CENTRAL  WH-HN  WH-HCM  Transit')
for sku in ('fifo', 'avco'):
    product = env.ref('sgs.b2b_' + sku)
    amounts = []
    for location in locations:
        quants = env['stock.quant'].search([
            ('product_id', '=', product.id), ('location_id', 'child_of', location.id), ('owner_id', '=', False),
        ])
        amounts.append(sum(quants.mapped('quantity')))
    print(f'{product.default_code:<15} {amounts[0]:>10g} {amounts[1]:>6g} {amounts[2]:>7g} {amounts[3]:>8g}')
    if fresh and amounts != [12, 5, 3, 0]:
        raise RuntimeError('Unexpected initial stock for ' + product.default_code)
"""


def compose(*args, source=None, capture=False):
    """Run Compose only against the local demo project and its own PostgreSQL."""
    env = dict(os.environ, POSTGRES_HOST="db", POSTGRES_PORT="5432")
    env.setdefault("ODOO_PORT", "18082")
    result = subprocess.run(
        [*COMPOSE, *args], cwd=ROOT, env=env, check=True,
        input=source, encoding="utf-8", stdout=subprocess.PIPE if capture else None,
    )
    return result.stdout


def main():
    """Reset only the dedicated database or upgrade its installed addon in place."""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("reset", "upgrade", "check"))
    parser.add_argument("--confirm-reset", action="store_true", help="Replace only sgs31-demo/sgs31_b2b")
    args = parser.parse_args()
    fresh = args.action == "reset"
    if fresh != args.confirm_reset:
        parser.error("Use --confirm-reset only with reset. This replaces sgs31_b2b in sgs31-demo.")
    if fresh and not os.getenv("SGS_DEMO_PASSWORD"):
        password = getpass.getpass("Choose a local demo login password for admin: ")
        if not password:
            parser.error("A demo password is required.")
        os.environ["SGS_DEMO_PASSWORD"] = password

    compose("up", "-d", "--wait", "db")
    run = ["run", "--rm", "--no-deps", "-T"]
    shell = [*run, "web", "odoo", "shell", "-d", DATABASE, "--no-http", "--log-level=warn"]
    if args.action == "check":
        compose(*shell, source="fresh = False\n" + CHECK)
        return
    if not fresh:
        compose(*shell, source=REQUIRE_DEMO)
    running = "web" in compose("ps", "--services", "--status", "running", capture=True).splitlines()
    if running:
        compose("stop", "web")
    try:
        if fresh:
            compose(*run, "-e", "SGS_DEMO_PASSWORD", "web", "sh", "-ec", INIT)
        operation = ["-i", "l10n_vn,sgs"] if fresh else ["-u", "sgs"]
        compose(
            *run, "web", "odoo", "-d", DATABASE, *operation,
            "--no-http", "--stop-after-init", "--max-cron-threads=0", "--log-level=warn",
        )
        if fresh:
            compose(*shell, source=SEED + "fresh = True\n" + CHECK + "env.cr.commit()\n")
        else:
            compose(*shell, source="fresh = False\n" + CHECK)
    finally:
        if running:
            compose("start", "web")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(f"Demo command failed (exit {error.returncode}). Check the Odoo and Docker messages above.")
