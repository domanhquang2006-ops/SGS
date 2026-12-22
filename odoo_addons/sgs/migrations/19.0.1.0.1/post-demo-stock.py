"""Seed the new SGS demo records once when upgrading a demo database."""

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    if not env.ref("base.module_sgs").demo:
        return
    product = env.ref("sgs.product_sku_std_01", raise_if_not_found=False)
    if not product:
        return
    # Even an empty warehouse can have prior activity. Never replenish it.
    domain = [("product_id", "=", product.id)]
    if env["stock.move"].search_count(domain, limit=1) or env["stock.quant"].search_count(domain, limit=1):
        return
    product._sgs_setup_mvp_demo_stock()
