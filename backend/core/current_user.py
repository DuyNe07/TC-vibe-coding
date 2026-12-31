"""Who is using the app right now, and what they may open. Set by the UI on every run (``frontend/core/auth.py``).

Permission keys (stored on users and groups):
    "<feature_key>"              the whole feature (every page; NOT its roles)
    "<feature_key>/<page_slug>"  one page of a feature (landing page without slug: "<feature_key>/main")
    "<feature_key>/@<ROLE>"      a role the feature declares in its manifest (e.g. "yarn_costing/@SO"); the feature's
                                 own business rules decide what a role may do (``CurrentUser.roles_in``)

``group_ids`` (the user's live groups on /admin) is for data rules such as "a group sees each other's rows"; opening
apps and pages still goes only through ``permissions``.

``None`` (no user set) means system code: tests, scripts. The UI never runs a page without a logged-in user.
"""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, replace

LANDING_PAGE_SLUG = "main"


def page_permission(feature_key: str, page_slug: str) -> str:
    return f"{feature_key}/{page_slug or LANDING_PAGE_SLUG}"


def role_permission(feature_key: str, role: str) -> str:
    return f"{feature_key}/@{role}"


def in_app(permission: str, feature_key: str) -> bool:
    """True when the key is about this app (the whole app, one of its pages or one of its roles)."""
    return permission == feature_key or permission.startswith(f"{feature_key}/")


@dataclass(frozen=True)
class CurrentUser:
    """``is_master``: the owner account above every administrator (opens everything, manages administrators).
    ``admin_scoped``: an administrator limited to the apps the master ticked for them (true as soon as a master
    account exists); an unscoped administrator opens everything, as before the master existed."""

    username: str
    full_name: str = ""
    is_admin: bool = False
    permissions: frozenset[str] = field(default_factory=frozenset)  # personal + every group (union)
    is_master: bool = False
    admin_scoped: bool = False
    origin: str = ""  # where this user opens the app ("http://host:port", set by the UI): links in mails point there
    group_ids: frozenset[str] = field(default_factory=frozenset)  # ids of the user's groups on /admin (live ones only)
    for_everyone: frozenset[str] = field(default_factory=frozenset)  # pages opened for every account: open, not manage

    def in_group(self, group_id: str) -> bool:
        return group_id in self.group_ids

    @property
    def all_apps(self) -> bool:
        """Opens every app and page without ticks: the master, or an administrator not scoped by a master."""
        return self.is_master or (self.is_admin and not self.admin_scoped)

    @property
    def display_name(self) -> str:
        return self.full_name or self.username

    def can_open_feature(self, feature_key: str) -> bool:
        """True when the user may open at least one page of the feature (gateway check)."""
        return self.all_apps or any(in_app(p, feature_key) for p in self.permissions | self.for_everyone)

    def can_manage_feature(self, feature_key: str) -> bool:
        """An administrator who runs this app (its rights, mailbox, jobs). A page opened for everyone gives no such
        right, or it would hand the app to every administrator the master scoped to other apps."""
        return self.is_admin and (self.all_apps or any(in_app(p, feature_key) for p in self.permissions))

    def within(self, feature_key: str) -> "CurrentUser":
        """The user as the business rules of one app see them: an administrator who does not manage the app and is only
        there because a page is open for everyone is an ordinary user in it (features ask ``is_admin``)."""
        return replace(self, is_admin=False) if self.is_admin and not self.can_manage_feature(feature_key) else self

    def roles_in(self, feature_key: str) -> frozenset[str]:
        """Role codes granted in one app (personal + groups). Administrators get none automatically: the app decides."""
        prefix = role_permission(feature_key, "")
        return frozenset(p.removeprefix(prefix) for p in self.permissions if p.startswith(prefix))

    def can_open_page(self, feature_key: str, page_slug: str) -> bool:
        return (
            self.all_apps
            or feature_key in self.permissions
            or page_permission(feature_key, page_slug) in self.permissions | self.for_everyone
        )


_current: ContextVar[CurrentUser | None] = ContextVar("tc_current_user", default=None)
_session_source: Callable[[], CurrentUser | None] | None = None


def set_session_user_source(source: Callable[[], CurrentUser | None] | None) -> None:
    """Registered once by the UI (``frontend/core/auth.py``): returns the user of the running browser session.
    A dialog or fragment reruns alone, on a new thread where ``set_current_user`` was never called; without this
    its backend calls would run as nobody (system code)."""
    global _session_source  # one process-wide hook, set when the UI is imported
    _session_source = source


def get_current_user() -> CurrentUser | None:
    user = _current.get()
    if user is None and _session_source is not None:
        return _session_source()
    return user


def set_current_user(user: CurrentUser | None) -> None:
    _current.set(user)


@contextmanager
def acting_as(user: CurrentUser | None) -> Iterator[None]:
    """``user`` for the length of the block, then whoever it was before."""
    token = _current.set(user)
    try:
        yield
    finally:
        _current.reset(token)
