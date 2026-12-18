{
    "name": "SGS - Smart SCM & Warehouse",
    "version": "19.0.1.0.0",
    "depends": ["base", "web", "stock"],
    "data": [
        "security/sgs_groups.xml",
        "views/res_users_views.xml",
        "views/dashboard.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "sgs/static/src/core/contracts.js",
            "sgs/static/src/core/feature_registry.js",
            "sgs/static/src/core/api_client.js",
            "sgs/static/src/core/sgs_service.js",
            "sgs/static/src/components/controls.js",
            "sgs/static/src/components/controls.xml",
            "sgs/static/src/dashboard/dashboard.js",
            "sgs/static/src/dashboard/dashboard.xml",
            "sgs/static/src/dashboard/dashboard.scss",
        ],
        "web.assets_unit_tests": [
            "sgs/static/tests/sgs_service.test.js",
            "sgs/static/tests/dashboard.test.js",
        ],
    },
    "installable": True,
    "application": True,
}
