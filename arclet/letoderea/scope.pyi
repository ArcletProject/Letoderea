import asyncio
from collections.abc import AsyncGenerator, Awaitable, Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, ClassVar, Generic, TypeVar, overload
from typing_extensions import Self

from tarina import ContextModel

from .decorate import Check
from .effect import EffectManager
from .exceptions import ExitState
from .provider import Provider, ProviderFactory, TProviders
from .publisher import Publisher
from .subscriber import Propagator, Subscriber
from .utils import DisposableList, Resultable

T = TypeVar("T")
TC = TypeVar("TC")
T1 = TypeVar("T1")
R1 = TypeVar("R1")
_scopes: dict[str, Scope]
scope_ctx: ContextModel[Scope]


@dataclass(slots=True, frozen=True)
class SubscriberSlot:
    subscriber: Subscriber
    publisher_id: str
    priority: int


class RegisterWrapper(Generic[T, TC]):
    _scope: Scope
    _publisher: tuple[type, Publisher] | tuple[tuple[type, ...], tuple[Publisher, ...]] | None
    _priority: int
    _providers: TProviders
    _propagators: list[Propagator]
    _once: bool
    _skip_req_missing: bool
    _label: str | None
    _effect_manager: EffectManager
    _depth: int
    _predicates: list[Check]

    def if_(self, predicate: Propagator | Callable[..., bool] | Callable[..., Awaitable[bool]] | bool, priority: int = 0) -> Self: ...
    def unless(self, predicate: Propagator | Callable[..., bool] | Callable[..., Awaitable[bool]] | bool, priority: int = 0) -> Self: ...
    def propagate(self, *propagators: Propagator) -> Self: ...
    def __init__(self, _scope: Scope, _publisher: tuple[type, Publisher] | tuple[tuple[type, ...], tuple[Publisher, ...]] | None, _priority: int, _providers: TProviders, _propagators: list[Propagator], _effect_manager: EffectManager, _once: bool = False, _skip_req_missing: bool | None = None, _label: str | None = None, _depth: int = 2): ...
    @overload
    def __call__(self: RegisterWrapper[None, Callable], func: Callable[..., T1]) -> Subscriber[T1]: ...
    @overload
    def __call__(self: RegisterWrapper[T, None], func: Callable[..., AsyncGenerator[T | ExitState | None, None]]) -> Subscriber[AsyncGenerator[T, None]]: ...
    @overload
    def __call__(self: RegisterWrapper[T, None], func: Callable[..., Generator[T | ExitState | None, None, None]]) -> Subscriber[Generator[T, None, None]]: ...
    @overload
    def __call__(self: RegisterWrapper[T, None], func: Callable[..., Awaitable[T | ExitState | None]]) -> Subscriber[Awaitable[T]]: ...
    @overload
    def __call__(self: RegisterWrapper[T, None], func: Callable[..., T | ExitState | None]) -> Subscriber[T]: ...


TWrapper = TypeVar("TWrapper", bound=RegisterWrapper[None, Callable])


class Scope(Generic[TWrapper]):
    global_skip_req_missing: ClassVar[bool]
    id: str
    subscribers: list[SubscriberSlot]
    available: bool
    providers: list[Provider[Any] | ProviderFactory]
    propagators: list[Propagator]
    _effect_manager: EffectManager
    _subscopes: DisposableList[Scope]

    effect = EffectManager.effect

    @staticmethod
    def root() -> Scope: ...
    @classmethod
    def wrapper_class(cls) -> type[TWrapper]: ...
    @classmethod
    def of(cls: type[Self], id_: str | None = None, effect_manager: EffectManager | None = None) -> Self: ...
    def __init__(self, id_: str | None = None, effect_manager: EffectManager | None = None): ...
    @contextmanager
    def context(self) -> Generator[Scope, None, None]: ...
    def remove_subscriber(self, subscriber: Subscriber) -> None: ...
    @overload
    def register(self, func: Callable[..., T], event: type | None = None, *, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, publisher: str | Publisher | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> Subscriber[T]: ...
    @overload
    def register(self, *, event: type | None = None, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, publisher: str | Publisher | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> TWrapper: ...
    def iter(self, pub_ids: set[str], pass_backend: bool = True) -> Generator[Subscriber, None, None]: ...
    def disable(self) -> None: ...
    def enable(self) -> None: ...
    def dispose(self) -> set[asyncio.Task]: ...
    async def cleanup(self) -> None: ...


def configure(skip_req_missing: bool = False) -> None: ...

@overload
def on(target: type[Resultable[T1, Any]], func: Callable[..., Generator[T1 | ExitState | None, None, None]], *, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> Subscriber[Generator[T1, None, None]]: ...
@overload
def on(target: type[Resultable[T1, Any]], func: Callable[..., AsyncGenerator[T1 | ExitState | None, None]], *, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> Subscriber[AsyncGenerator[T1, None]]: ...
@overload
def on(target: type[Resultable[T1, Any]], func: Callable[..., Awaitable[T1 | ExitState | None]], *, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> Subscriber[Awaitable[T1]]: ...
@overload
def on(target: type[Resultable[T1, Any]], func: Callable[..., T1 | ExitState | None], *, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> Subscriber[T1]: ...
@overload
def on(target: type[Resultable[T1, Any]], *, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> RegisterWrapper[T1, None]: ...
@overload
def on(target: type[Any], func: Callable[..., T], *, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> Subscriber[T]: ...  # type: ignore
@overload
def on(target: type[Any], *, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> RegisterWrapper[None, Callable]: ...  # type: ignore
@overload
def on(target: Publisher[Resultable[T1, Any]], func: Callable[..., Generator[T1 | ExitState | None, None, None]], *, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> Subscriber[Generator[T1, None, None]]: ...
@overload
def on(target: Publisher[Resultable[T1, Any]], func: Callable[..., AsyncGenerator[T1 | ExitState | None, None]], *, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> Subscriber[AsyncGenerator[T1, None]]: ...
@overload
def on(target: Publisher[Resultable[T1, Any]], func: Callable[..., Awaitable[T1 | ExitState | None]], *, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> Subscriber[Awaitable[T1]]: ...
@overload
def on(target: Publisher[Resultable[T1, Any]], func: Callable[..., T1 | ExitState | None], *, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> Subscriber[T1]: ...
@overload
def on(target: Publisher[Resultable[T1, Any]], *, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> RegisterWrapper[T1, None]: ...
@overload
def on(target: Publisher[Any], func: Callable[..., T], *, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> Subscriber[T]: ...
@overload
def on(target: Publisher[Any], *, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> RegisterWrapper[None, Callable]: ...
@overload
def on(target: str, func: Callable[..., T], *, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> Subscriber[T]: ...
@overload
def on(target: str, *, priority: int = 16, providers: TProviders | None = None, propagators: list[Propagator] | None = None, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> RegisterWrapper[None, Callable]: ...
@overload
def on_global(func: Callable[..., T], *, priority: int = 16, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> Subscriber[T]: ...
@overload
def on_global(*, priority: int = 16, once: bool = False, skip_req_missing: bool | None = None, label: str | None = None) -> RegisterWrapper[None, Callable]: ...
