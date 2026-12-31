"""APP REGISTRY - every app (feature) MUST be listed here, under the URL prefix of the person who builds it.

    ("tenban", "leave_request")   ->  /tenban-leave-request   (landing page)
                                      /tenban-leave-request-<page slug>   (other pages)

Read by the frontend (router: URLs, Home cards, menu) and the backend (gateway: an unregistered app's controller
refuses every call). An app missing from this list is NOT shown and `scripts/check.py` fails until it is added.
Prefix: the builder's short name, lower-case letters and digits only (e.g. "tenban", "duyne07", "xuan2894").
One line per app, so branches never conflict. `scripts/new_feature.py` adds the line; never remove another app's line.
"""

APPS: tuple[tuple[str, str], ...] = (
    ("aiteam", "sample_product_import"),
    ("soteam", "yarn_costing"),
    ("soteam", "woven_costing"),
    ("thynguyen", "sewing_productivity"),
    ("soteam", "so_tasks"),
    ("aiteam", "attendance"),
)
