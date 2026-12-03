"""Application layer, part 1: the mailboxes the app may send from, stored in the database (``core__mail_account``).

Two kinds:
    user  the mailbox of ONE logged-in user (they enter it themselves): mails go out under their own name
    app   the mailbox of ONE app (an administrator enters it on /admin): the server sends in the app's name

The password is encrypted (Fernet) with the key of THIS installation: ``APP_MAIL_SECRET_KEY``, or a key file
``data/mail.key`` generated on first use. Every checkout shares one database, so a row carries the fingerprint of its
key (``key_id``) and an installation reads only its own rows: a mailbox saved on a laptop is never used, nor
overwritten, by the server - it is simply entered again there.
"""

import base64
import hashlib
import secrets
import time
from enum import StrEnum

from cryptography.fernet import Fernet, InvalidToken
from pydantic import Field

from backend.core.apps import ensure_registered
from backend.core.base import BaseEntity, SqlRepository
from backend.core.config import get_settings
from backend.core.current_user import get_current_user
from backend.core.exceptions import ConfigurationError, InvalidInputError, MailError, PermissionDeniedError
from backend.core.logger import get_logger
from backend.core.mail.smtp import MailCredentials, clean_address

KEY_FILE = "mail.key"
_KEY_BYTES = 32


def _fernet_key() -> bytes:
    """The key of this installation (resolved on every call: settings and the data folder may differ per test)."""
    settings = get_settings()
    if settings.mail_secret_key:
        raw = settings.mail_secret_key.encode()
    else:
        path = settings.data_dir / KEY_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(path, "xb") as file:  # exclusive create: replicas sharing data/ end up with ONE key
                file.write(secrets.token_bytes(_KEY_BYTES))
        except FileExistsError:
            pass  # another process created it: read that one
        for _ in range(50):  # the creator may still be writing
            raw = path.read_bytes()
            if len(raw) == _KEY_BYTES:
                break
            time.sleep(0.02)
        else:
            raise ConfigurationError(f"{path} is not a valid mail key file: delete it and enter the mailboxes again")
    return base64.urlsafe_b64encode(hashlib.sha256(raw).digest())


def _key_id(key: bytes) -> str:
    return hashlib.sha256(key).hexdigest()[:12]


class MailAccountKind(StrEnum):
    USER = "user"
    APP = "app"


class MailAccount(BaseEntity):
    kind: MailAccountKind
    owner: str  # username (lower case) or feature key
    address: str  # the From address
    username: str = ""  # login name when it is not the address
    display_name: str = ""  # name shown to the recipients
    secret: str = Field(repr=False)  # the password, encrypted with the key ``key_id``
    key_id: str


class MailAccountRepository(SqlRepository[MailAccount]):
    table_name = "core__mail_account"


class MailAccountManager:
    """Save / read the mailboxes. A user manages only their own; an app's mailbox is managed by its administrators."""

    def __init__(self, accounts: MailAccountRepository | None = None) -> None:
        self.accounts = accounts or MailAccountRepository()
        self.logger = get_logger(__name__)

    # ---- the logged-in user's own mailbox (never another user's: there is no username parameter) ----
    def own(self) -> MailAccount | None:
        user = get_current_user()
        return self._find(MailAccountKind.USER, user.username.lower()) if user else None

    def save_own(self, address: str, password: str, username: str = "") -> MailAccount:
        user = get_current_user()
        if user is None:
            raise PermissionDeniedError("Log in to save your own mailbox.")
        return self._save(MailAccountKind.USER, user.username.lower(), address, password, username, user.display_name)

    def delete_own(self) -> None:
        self._delete(self.own())

    # ---- the mailbox of an app (administrators of that app) ----
    def of_app(self, app_key: str) -> MailAccount | None:
        return self._find(MailAccountKind.APP, app_key)

    def save_for_app(
        self, app_key: str, address: str, password: str, username: str = "", display_name: str = ""
    ) -> MailAccount:
        self._require_app_admin(app_key)
        return self._save(MailAccountKind.APP, app_key, address, password, username, display_name)

    def delete_for_app(self, app_key: str) -> None:
        self._require_app_admin(app_key)
        self._delete(self.of_app(app_key))

    # ---- shared ----
    def credentials(self, account: MailAccount) -> MailCredentials:
        """The login of a stored mailbox (the only place a password is decrypted)."""
        try:
            password = Fernet(_fernet_key()).decrypt(account.secret.encode()).decode()
        except InvalidToken as exc:
            raise MailError(
                f"The saved password of mailbox '{account.address}' can not be read on this installation: "
                "enter the mailbox and its password again."
            ) from exc
        return MailCredentials(account.address, password, account.username, account.display_name)

    def _find(self, kind: MailAccountKind, owner: str) -> MailAccount | None:
        found = self.accounts.find_by(kind=kind, owner=owner, key_id=_key_id(_fernet_key()))
        return found[0] if found else None

    def _save(
        self, kind: MailAccountKind, owner: str, address: str, password: str, username: str, display_name: str
    ) -> MailAccount:
        if not password:
            raise InvalidInputError("The password of the mailbox is required.")
        key = _fernet_key()
        values = {
            "address": clean_address(address),
            "username": username.strip(),
            "display_name": display_name.strip(),
            "secret": Fernet(key).encrypt(password.encode()).decode(),
            "key_id": _key_id(key),
        }
        stored = self._find(kind, owner)
        account = stored.model_copy(update=values) if stored else MailAccount(kind=kind, owner=owner, **values)
        self.logger.info("Mailbox of %s %s saved: %s", kind.value, owner, account.address)
        return self.accounts.save(account)

    def _delete(self, account: MailAccount | None) -> None:
        if account is not None:
            # soft delete like every stored row, but the row no longer carries the (encrypted) password
            self.accounts.delete(self.accounts.save(account.model_copy(update={"secret": ""})).id)
            self.logger.info("Mailbox of %s %s removed", account.kind.value, account.owner)

    @staticmethod
    def _require_app_admin(app_key: str) -> None:
        ensure_registered(app_key)
        user = get_current_user()
        if user is not None and not (user.is_admin and user.can_open_feature(app_key)):
            raise PermissionDeniedError(f"Only an administrator of app '{app_key}' manages its mailbox.")
