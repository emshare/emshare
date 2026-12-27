"""预筛连败短熔断冷却等待与 auto 模式直连封禁短期记忆的离线回归。"""

from __future__ import annotations

import time
from unittest.mock import MagicMock

import pytest
import requests

from em.application import market_data
from em.core import budget
from em.core.errors import ProxyUnavailableError
from em.core.fixed_proxy import FixedProxyRouter
from em.core.proxy import ProxyPool, ProxyRouter, ProxySettings
from em.core.resilience import RetryPolicy
from em.core.settings import Settings
from em.core.transport import HttpClient

_API = "http://supplier.test/get"


def _pool_session(*bodies: str) -> MagicMock:
    session = MagicMock(spec=requests.Session)
    session.get.side_effect = [MagicMock(text=b) for b in bodies]
    return session


def _install_fake_clock(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    now = [100.0]

    def fake_sleep(sec: float) -> None:
        now[0] += max(0.0, sec)

    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    monkeypatch.setattr(time, "sleep", fake_sleep)
    return now


def test_dead_batch_breaker_uses_short_cooldown_and_recovers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """两批预筛全死触发短冷却（约 8s），冷却到期自动恢复回源。"""
    _install_fake_clock(monkeypatch)
    session = _pool_session(
        "1.1.1.1:8080\n1.1.1.2:8080",
        "2.2.2.1:8080\n2.2.2.2:8080",
        "3.3.3.1:8080",
    )
    ps = ProxySettings(api=_API, num=2, ttl_sec=60, mode="always", degraded_mode="lenient")
    prober = lambda ip: ip == "3.3.3.1:8080"  # noqa: E731
    pool = ProxyPool(ps, session, prober=prober, fallback_prober=prober, prefilter_target=1)

    assert pool.cooldown_remaining() == 0.0
    assert pool.acquire() is None
    assert session.get.call_count == 2
    assert pool.stats()["source_breaker_trips"] == 1
    rem = pool.cooldown_remaining()
    assert 7.0 < rem <= 8.0

    time.sleep(8.5)
    assert pool.cooldown_remaining() == 0.0
    assert pool.acquire() == "3.3.3.1:8080"
    assert session.get.call_count == 3


def test_empty_source_return_does_not_set_breaker_cooldown() -> None:
    """源空返回走原负缓存逻辑，不设置熔断冷却窗口。"""
    session = _pool_session("")
    ps = ProxySettings(api=_API, num=2, ttl_sec=60, mode="always")
    pool = ProxyPool(ps, session, prober=lambda _ip: True)
    assert pool.acquire() is None
    assert pool.cooldown_remaining() == 0.0
    assert pool.stats()["source_breaker_trips"] == 0


def test_http_client_waits_through_breaker_and_recovers_without_wasting_business_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """业务客户端在熔断冷却内等待而非空转重试，冷却结束后用恢复批次成功取数。"""
    now = _install_fake_clock(monkeypatch)
    pool_session = _pool_session("1.1.1.1:8080", "2.2.2.2:8080", "10.0.0.1:8080")
    biz_session = MagicMock(spec=requests.Session)
    biz_session.get.return_value = MagicMock(status_code=200, text='{"rc":0,"data":{"total":2}}')

    ps = ProxySettings(api=_API, num=1, ttl_sec=60, mode="always", degraded_mode="lenient")
    prober = lambda ip: ip == "10.0.0.1:8080"  # noqa: E731
    pool = ProxyPool(ps, pool_session, prober=prober, fallback_prober=prober, prefilter_target=1)
    router = ProxyRouter(pool, ps)
    client = HttpClient(
        biz_session,
        router,
        RetryPolicy(max_retries=3, backoff_sec=0.2, jitter_sec=0.0),
        timeout_sec=5,
        connect_timeout_sec=3,
    )
    started = now[0]
    with budget.request_budget(started + 30.0):
        text = client.get_text("https://push2.test/api/qt/clist/get", {}, {})
    assert text == '{"rc":0,"data":{"total":2}}'
    assert pool.stats()["source_breaker_trips"] == 1
    assert pool.stats()["fetch_calls"] == 3
    assert biz_session.get.call_count == 1
    assert now[0] - started >= 8.0


def test_http_client_persistent_dead_source_raises_without_direct_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """源持续交付死 IP 时，重试与预算内仍只抛 ProxyUnavailableError，绝不退化直连。"""
    now = _install_fake_clock(monkeypatch)
    pool_session = MagicMock(spec=requests.Session)

    def fake_get(_url: str, **_kw: object) -> MagicMock:
        return MagicMock(text=f"192.0.2.{int(now[0] * 10) % 200 + 1}:8080")

    pool_session.get.side_effect = fake_get
    biz_session = MagicMock(spec=requests.Session)
    ps = ProxySettings(api=_API, num=1, ttl_sec=60, mode="always", degraded_mode="lenient")
    pool = ProxyPool(ps, pool_session, prober=lambda _ip: False, fallback_prober=lambda _ip: False)
    client = HttpClient(
        biz_session,
        ProxyRouter(pool, ps),
        RetryPolicy(max_retries=3, backoff_sec=0.2, jitter_sec=0.0),
        timeout_sec=5,
    )
    with pytest.raises(ProxyUnavailableError), budget.request_budget(now[0] + 60.0):
        client.get_text("https://push2.test/api/qt/clist/get", {}, {})
    assert pool.stats()["source_breaker_trips"] >= 1
    biz_session.get.assert_not_called()


def test_cooldown_remaining_handles_router_test_doubles() -> None:
    """路由池替身返回非数值或不支持该方法时冷却剩余量安全回退为 0。"""
    ps = ProxySettings(api=_API, mode="always")
    pool = MagicMock()
    pool.cooldown_remaining.return_value = MagicMock()
    assert ProxyRouter(pool, ps).cooldown_remaining() == 0.0
    pool_no_method = MagicMock(spec=[])
    assert ProxyRouter(pool_no_method, ps).cooldown_remaining() == 0.0
    assert FixedProxyRouter(None).cooldown_remaining() == 0.0


def test_shared_direct_ban_lets_new_router_skip_direct_immediately() -> None:
    """一个 auto 路由判定直连封禁后，共享同一记忆的新路由首次 acquire 即走代理。"""
    shared: dict[str, float] = {}
    ps = ProxySettings(api=_API, mode="auto", direct_fails=1)
    pool1 = MagicMock()
    pool1.enabled = True
    pool1.has_sources = True
    r1 = ProxyRouter(pool1, ps, direct_ban=shared)
    host = "push2.eastmoney.com"

    assert r1.acquire(host) is None
    assert shared == {}
    r1.report_result(host, None, success=False, banned=False)
    assert shared.get(host, 0.0) > time.monotonic()

    pool2 = MagicMock()
    pool2.enabled = True
    pool2.has_sources = True
    pool2.acquire.return_value = "1.2.3.4:8080"
    pool2.lifetime_requirement.return_value = 0.0
    r2 = ProxyRouter(pool2, ps, direct_ban=shared)
    assert r2.acquire(host) == "1.2.3.4:8080"
    pool2.acquire.assert_called_once()

    # 未传 direct_ban 的独立路由不受共享记忆影响；其他 host 也仍走直连
    r_isolated = ProxyRouter(pool2, ps)
    assert r_isolated.acquire(host) is None
    assert r2.acquire("unrelated.example.com") is None


def test_direct_ban_respects_soft_fail_expiry_and_direct_recovery() -> None:
    """直连软失败不写封禁；封禁过期自动重试直连；直连成功或探测成功清除封禁。"""
    ps = ProxySettings(api=_API, mode="auto", direct_fails=1)
    pool = MagicMock()
    pool.enabled = True
    pool.has_sources = True
    pool.acquire.return_value = "1.2.3.4:8080"
    pool.lifetime_requirement.return_value = 0.0
    shared: dict[str, float] = {}
    router = ProxyRouter(pool, ps, direct_ban=shared)
    host = "pushguest.eastmoney.com"

    router.report_result(host, None, success=False, soft=True)
    assert shared == {}

    shared[host] = time.monotonic() - 1.0
    assert router.acquire(host) is None
    assert host not in shared

    shared[host] = time.monotonic() + 60.0
    assert router.acquire(host) == "1.2.3.4:8080"
    router.report_result(host, "1.2.3.4:8080", success=True)
    assert host in shared  # 代理成功不代表直连已恢复，保留封禁记忆

    # 在途直连请求成功时清除并发写入的封禁记忆
    router_direct = ProxyRouter(pool, ps, direct_ban=shared)
    shared.pop(host, None)
    assert router_direct.acquire(host) is None
    shared[host] = time.monotonic() + 60.0
    router_direct.report_result(host, None, success=True)
    assert host not in shared


def test_direct_ban_expired_and_pool_empty_never_silently_uses_direct() -> None:
    """封禁有效期内即使代理池暂时为空也不退化直连（直连已被封）。"""
    shared = {"push2.eastmoney.com": time.monotonic() + 60.0}
    ps = ProxySettings(api=_API, mode="auto", direct_fails=1)
    pool = MagicMock()
    pool.enabled = True
    pool.has_sources = True
    pool.acquire.return_value = None
    pool.lifetime_requirement.return_value = 0.0
    router = ProxyRouter(pool, ps, direct_ban=shared)
    with pytest.raises(ProxyUnavailableError):
        router.acquire("push2.eastmoney.com")


def test_direct_ban_memory_is_bounded() -> None:
    """共享封禁字典最多保留 128 个 host，防止长期运行无界增长。"""
    shared = {f"h{i}.test": time.monotonic() + 60.0 for i in range(128)}
    ps = ProxySettings(api=_API, mode="auto", direct_fails=1)
    router = ProxyRouter(MagicMock(), ps, direct_ban=shared)
    router._remember_direct_ban("overflow.test")
    assert len(shared) == 128
    assert "overflow.test" in shared


def test_market_data_shares_direct_ban_per_proxy_api_and_clears_on_reset() -> None:
    """装配层对同一 proxy_api 的多个客户端共享直连封禁记忆，不同源隔离，reset 清空。"""
    s_a1 = Settings(
        proxy_mode="auto", proxy_api="https://supplier-a.test/get", proxy_prefilter=False
    )
    s_a2 = Settings(
        proxy_mode="auto",
        proxy_api="https://supplier-a.test/get",
        proxy_prefilter=False,
        request_timeout_sec=s_a1.request_timeout_sec + 1,
    )
    s_b = Settings(
        proxy_mode="auto", proxy_api="https://supplier-b.test/get", proxy_prefilter=False
    )
    market_data._reset_client_cache()
    try:
        c1 = market_data._create_client(s_a1)
        c2 = market_data._create_client(s_a2)
        c3 = market_data._create_client(s_b)
        assert c1._router is not c2._router  # type: ignore[attr-defined]
        assert c1._router._direct_ban is c2._router._direct_ban  # type: ignore[attr-defined]
        assert c1._router._direct_ban is not c3._router._direct_ban  # type: ignore[attr-defined]
        market_data._direct_ban_by_api[s_a1.proxy_api]["push2.eastmoney.com"] = (
            time.monotonic() + 30
        )
    finally:
        market_data._reset_client_cache()
    assert market_data._direct_ban_by_api == {}
