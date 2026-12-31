"""FeatureManifest: one app (= feature). It is a card on Home; its pages are the sidebar menu inside the app.

Every ``frontend/features/<key>/manifest.py`` defines exactly one ``FEATURE = FeatureManifest(...)``.
"""

import re
from dataclasses import dataclass

from backend.core.naming import PAGE_SLUG_PATTERN, is_valid_feature_key
from frontend.core.base_page import BasePage

ROLE_CODE = re.compile(r"^[A-Z][A-Z0-9_]{0,29}$")


@dataclass(frozen=True)
class FeatureManifest:
    key: str  # == folder name == backend feature key
    title: str  # shown on the Home card and above the app's menu (Vietnamese)
    description: str  # one or two sentences for the Home card
    pages: tuple[type[BasePage], ...]  # first page = landing page (/<feature-slug>)
    icon: str = "🧩"  # one emoji
    group: str = "Chức năng"  # what the app is for ("Tính giá", "Nhân sự"): section of Home arranged by function
    owner: str = ""  # team in charge ("Phòng SO"), the same spelling in all its apps: section of Home arranged by team
    order: int = 100  # smaller = shown first inside the group
    enabled: bool = True  # False hides the feature everywhere
    start_here: bool = False  # somebody who has just signed up lands in this app (when they may open it)
    sample: bool = False  # framework demo: hidden from the app as soon as one real feature exists
    # roles the app's business rules check, ticked per user / group on /admin: (("SALES", "Sales"), ("SO", "Phòng SO"))
    roles: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not is_valid_feature_key(self.key):
            raise ValueError(f"Invalid feature key {self.key!r} (snake_case, 3-50 chars, not reserved)")
        if not self.title or not self.description:
            raise ValueError(f"Feature {self.key!r}: title and description are required")
        if not self.pages:
            raise ValueError(f"Feature {self.key!r}: at least one page is required")
        codes = [code for code, _ in self.roles]
        if any(not ROLE_CODE.match(c) for c in codes) or len(set(codes)) != len(codes):
            raise ValueError(f"Feature {self.key!r}: role codes must be unique UPPER_CASE (e.g. 'SO', 'XS1'): {codes}")
        slugs: set[str] = set()
        for index, page in enumerate(self.pages):
            if not (isinstance(page, type) and issubclass(page, BasePage)):
                raise TypeError(f"Feature {self.key!r}: {page!r} must inherit BasePage")
            if not page.title:
                raise ValueError(f"{page.__name__}.title is required")
            if index > 0:
                if not PAGE_SLUG_PATTERN.match(page.slug or ""):
                    raise ValueError(f"{page.__name__}.slug is required (kebab-case) for non-landing pages")
                if page.slug in slugs:
                    raise ValueError(f"Feature {self.key!r}: duplicate page slug {page.slug!r}")
                slugs.add(page.slug)
