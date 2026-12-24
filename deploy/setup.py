# Runs once inside "odoo shell" after the first install.
import os

params = env["ir.config_parameter"].sudo()

# Render has no permanent disk, so keep attachments in PostgreSQL.
params.set_param("ir_attachment.location", "db")
env["ir.attachment"].force_storage()

params.set_param("web.base.url", os.environ["SGS_PUBLIC_URL"].rstrip("/"))
params.set_param("web.base.url.freeze", "True")

# Odoo demo data ships public passwords (admin/admin, demo/demo, portal/portal).
env.ref("base.user_admin").password = os.environ["SGS_SETUP_ADMIN_PASSWORD"]
for xmlid in ("base.user_demo", "base.demo_user0"):
    user = env.ref(xmlid, raise_if_not_found=False)
    if user:
        user.active = False

# Odoo lets anyone register by default. Accounts are created by the admin only.
params.set_param("auth_signup.invitation_scope", "b2b")
params.set_param("auth_signup.reset_password", "False")

# Build web assets here: compiling them on a 512 MB server can run out of memory.
env["ir.qweb"]._pregenerate_assets_bundles()

env.cr.commit()
print("SGS setup done")
