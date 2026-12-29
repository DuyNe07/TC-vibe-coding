"""Base class for services (``services/`` folder). ONE service = ONE use case (called by ONE controller method).

    class CreateOrderService(BaseService[CreateOrderRequest, OrderResponse]):
        def __init__(self, repository: OrderRepository | None = None) -> None:
            self.repository = repository or OrderRepository()

        def execute(self, request: CreateOrderRequest) -> OrderResponse:
            ...  # orchestrate: repository -> business -> builder -> response DTO

``handle()`` is the fixed template method (validate input -> execute -> check output). Never override it.
"""

import logging
import time
from abc import ABC, abstractmethod
from collections.abc import Mapping
from contextlib import ExitStack
from typing import TYPE_CHECKING, Any, ClassVar, Generic, TypeVar

from pydantic import ValidationError as PydanticValidationError

from backend.core.base._generics import generic_args, is_abstract
from backend.core.base.base_dto import BaseRequestDTO, BaseResponseDTO
from backend.core.base.base_repository import SqlRepository, exclusive_on
from backend.core.current_user import CurrentUser, get_current_user
from backend.core.exceptions import ConfigurationError, InvalidInputError
from backend.core.logger import get_logger
from backend.core.naming import feature_key_from_module

if TYPE_CHECKING:
    from backend.core.mail import AppMailer

TRequest = TypeVar("TRequest", bound=BaseRequestDTO)
TResponse = TypeVar("TResponse", bound=BaseResponseDTO)


class BaseService(ABC, Generic[TRequest, TResponse]):
    request_model: ClassVar[type[BaseRequestDTO]]
    response_model: ClassVar[type[BaseResponseDTO]]
    # Repositories only ONE run at a time may work on, over all replicas of the server; they are read fresh. Needed when
    # the use case takes the next number, or checks other rows before it writes (rules 02, "Two people, one row").
    exclusive: ClassVar[tuple[type[SqlRepository[Any]], ...]] = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        if "handle" in cls.__dict__:
            raise ConfigurationError(f"{cls.__name__} must not override handle(); implement execute()")
        args = generic_args(cls, BaseService)
        if len(args) == 2 and all(isinstance(a, type) for a in args):
            request_model, response_model = args
            if not issubclass(request_model, BaseRequestDTO):
                raise ConfigurationError(f"{cls.__name__}: request type must inherit BaseRequestDTO")
            if not issubclass(response_model, BaseResponseDTO):
                raise ConfigurationError(f"{cls.__name__}: response type must inherit BaseResponseDTO")
            cls.request_model, cls.response_model = request_model, response_model
        elif not is_abstract(cls) and not hasattr(cls, "request_model"):
            raise ConfigurationError(f"Declare {cls.__name__} as BaseService[MyRequest, MyResponse]")

    @property
    def logger(self) -> logging.Logger:
        return get_logger(type(self).__module__)

    @property
    def current_user(self) -> CurrentUser | None:
        """The logged-in user (None in tests and scripts): use it for "who did it" fields, not for access checks
        (the gateway already refuses features the user may not open)."""
        return get_current_user()

    @property
    def mailer(self) -> "AppMailer":
        """Send e-mail in the name of THIS app: ``self.mailer.send(MailMessage(to=[...], subject=..., content=...))``
        (``backend.core.mail``; the framework picks the mailbox and ends the mail with the app's link)."""
        from backend.core.mail import AppMailer  # imported here: backend.core.mail itself uses the base classes

        feature_key = feature_key_from_module(type(self).__module__)
        if feature_key is None:
            raise ConfigurationError(f"{type(self).__name__} is not a service of a feature: it has no app to mail for")
        return AppMailer(feature_key)

    def handle(self, payload: Any = None) -> TResponse:
        """Called by the controller: validate the request -> execute() -> check the response type.

        Start/end are logged at DEBUG; the gateway logs the result/failure of the call at INFO/WARNING.
        """
        name = type(self).__name__
        started = time.perf_counter()
        self.logger.debug("%s started", name)
        request = self._parse_request(payload)
        with ExitStack() as self._exclusive_part:
            if self.exclusive and self.writes(request):
                self._exclusive_part.enter_context(exclusive_on(*self.exclusive))
            response = self.execute(request)
        if not isinstance(response, self.response_model):
            raise ConfigurationError(
                f"{name}.execute() must return {self.response_model.__name__}, got {type(response).__name__}"
            )
        self.logger.debug("%s finished in %.0f ms", name, (time.perf_counter() - started) * 1000)
        return response

    def writes(self, request: TRequest) -> bool:
        """Override it when some requests only show a preview: those do not need ``exclusive``."""
        return True

    def end_exclusive(self) -> None:
        """Everything is stored: let the next one in before slow work such as sending a mail (``exclusive``)."""
        self._exclusive_part.close()

    @abstractmethod
    def execute(self, request: TRequest) -> TResponse:
        """Implement the use case here."""

    def _parse_request(self, payload: Any) -> TRequest:
        if isinstance(payload, self.request_model):
            return payload  # type: ignore[return-value]
        try:
            if payload is None:
                return self.request_model()  # type: ignore[return-value]
            if isinstance(payload, Mapping):
                return self.request_model.model_validate(dict(payload))  # type: ignore[return-value]
        except PydanticValidationError as exc:
            raise InvalidInputError.from_pydantic(exc) from exc
        raise InvalidInputError(f"Expected a {self.request_model.__name__}, got {type(payload).__name__}.")
