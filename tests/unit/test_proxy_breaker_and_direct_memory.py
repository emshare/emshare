"""预筛连败短熔断冷却等待与 auto 模式直连封禁短期记忆的离线回归。"""

from __future__ import annotations

import time
from unittest.mock import MagicMock

import pytest
import requests

from em.application import market_data
from em.core import budget
from em.core.errors import PageDeadlineExceeded, ProxyUnavailableError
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


def test_empty_source_return_uses_negative_cache_without_breaker_trip() -> None:
    """源空返回走 1s 负缓存而不触发熔断；cooldown_remaining 汇报负缓存剩余量供上层等待。"""
    session = _pool_session("")
    ps = ProxySettings(api=_API, num=2, ttl_sec=60, mode="always")
    pool = ProxyPool(ps, session, prober=lambda _ip: True)
    assert pool.acquire() is None
    assert pool.stats()["source_breaker_trips"] == 0
    assert pool._source_dead_until == {}
    rem = pool.cooldown_remaining()
    assert 0.0 < rem <= 1.0


def test_always_mode_waits_out_empty_negative_cache_and_recovers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """always 模式下源限频空返回一次后 1s 恢复：重试跨过负缓存再回源成功，不空转烧光重试。"""
    now = _install_fake_clock(monkeypatch)
    bodies = iter(["IP资源不足", "1.2.3.4:8080"])
    session = MagicMock(spec=requests.Session)
    call_times: list[float] = []

    def tracked_get(*args: object, **kwargs: object) -> MagicMock:
        call_times.append(now[0])
        return MagicMock(text=next(bodies))

    session.get.side_effect = tracked_get
    biz_session = MagicMock(spec=requests.Session)
    biz_session.get.return_value = MagicMock(status_code=200, text='{"rc":0,"data":{"total":2}}')
    ps = ProxySettings(api=_API, num=1, ttl_sec=60, mode="always")
    pool = ProxyPool(ps, session, prober=lambda _ip: True, prefilter_target=1)
    client = HttpClient(
        biz_session,
        ProxyRouter(pool, ps),
        RetryPolicy(max_retries=4, backoff_sec=0.2, jitter_sec=0.0),
        timeout_sec=3,
        connect_timeout_sec=3,
    )
    text = client.get_text("https://push2.test/api/qt/clist/get", {}, {})
    assert text == '{"rc":0,"data":{"total":2}}'
    assert len(call_times) == 2
    assert call_times[1] - call_times[0] >= 1.0
    assert biz_session.get.call_count == 1
    assert pool.stats()["source_breaker_trips"] == 0


def test_cooldown_remaining_combines_breaker_and_negative_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """熔断剩余与负缓存剩余同时存在时取较大值（两道闸门都放行才回源）。"""
    now = _install_fake_clock(monkeypatch)
    session = _pool_session("")
    ps = ProxySettings(api=_API, num=1, ttl_sec=60, mode="always")
    pool = ProxyPool(ps, session)
    pool._source_dead_until[ps.api] = now[0] + 5.0
    pool._empty_at = now[0] - 0.2  # 负缓存剩余约 0.8s
    rem = pool.cooldown_remaining()
    assert 4.9 < rem <= 5.0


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


def _multi_source_env(
    monkeypatch: pytest.MonkeyPatch, prober_delay: float
) -> tuple[ProxyPool, dict[str, int], list[float]]:
    now = _install_fake_clock(monkeypatch)
    state = {"free_calls": 0, "backup_calls": 0}
    session = MagicMock(spec=requests.Session)

    def fake_get(url: str, **_kw: object) -> MagicMock:
        if url.startswith("http://free.test"):
            state["free_calls"] += 1
            n = state["free_calls"]
            text = "\n".join(f"10.{n}.0.{i}:8080" for i in range(1, 6))
            return MagicMock(text=text)
        state["backup_calls"] += 1
        return MagicMock(text="9.9.9.9:8080\n9.9.9.8:8080")

    session.get.side_effect = fake_get

    def prober(_ip: str) -> bool:
        time.sleep(prober_delay)
        return False

    ps = ProxySettings(
        api="http://free.test/get,http://backup.test/get",
        num=5,
        ttl_sec=60,
        mode="always",
        prefilter_sources=1,
        degraded_mode="lenient",
    )
    pool = ProxyPool(ps, session, prober=prober, fallback_prober=prober, prefilter_target=1)
    return pool, state, now


def test_multi_source_slow_dead_prefilter_uses_backup_quickly(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """主源慢死预筛（15s）后不再买第 2 批免费死批，短窗口内直接让备用源补救。"""
    pool, state, _now = _multi_source_env(monkeypatch, prober_delay=3.0)
    now = time.monotonic()
    started = now
    with budget.request_budget(started + 30.0):
        got = pool.acquire(min_lifetime=6.0)
    assert got == "9.9.9.9:8080"
    assert state["free_calls"] == 1
    assert state["backup_calls"] == 1
    assert time.monotonic() - started < 18.0
    assert pool._primary_off_until > time.monotonic()


def test_multi_source_slow_dead_next_page_gets_backup_fast_and_recovers_free(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """15s 非首页预算下主源慢死使第 1 页超期，但下一页直接走备用源快速出数，窗口后回探免费主源。"""
    pool, state, now = _multi_source_env(monkeypatch, prober_delay=3.0)
    t0 = time.monotonic()
    with pytest.raises(PageDeadlineExceeded), budget.request_budget(t0 + 15.0):
        pool.acquire(min_lifetime=6.0)
    assert state["free_calls"] == 1
    assert state["backup_calls"] == 0
    assert pool.stats()["source_breaker_trips"] == 0  # 第 1 批慢死未触发 2 连败熔断

    # 紧接着第 2 页/补漏请求：主源已在短降级窗口内，直接跳过免费死批走备用源
    t2 = time.monotonic()
    with budget.request_budget(t2 + 15.0):
        got2 = pool.acquire(min_lifetime=6.0)
    assert got2 == "9.9.9.9:8080"
    assert now[0] - t2 < 2.0
    assert state["free_calls"] == 1
    assert state["backup_calls"] == 1

    # 15s 降级窗口过后且池内旧 IP 到期：自动回探免费主源（mock 此时起主源恢复供活 IP）
    now[0] += 20.0
    pool._adopted_at.clear()
    pool._current = None
    pool._standby = []
    pool._failed_at.clear()
    # 将 free 源恢复为可交付活 IP：直接替换 prober 使新提取的免费 IP 探活通过
    pool._prober = lambda _ip: True  # type: ignore[assignment]
    pool._fallback_prober = lambda _ip: True  # type: ignore[assignment]
    t_after = time.monotonic()
    with budget.request_budget(t_after + 30.0):
        got3 = pool.acquire(min_lifetime=6.0)
    assert got3 is not None and got3.startswith("10.")
    assert state["free_calls"] >= 2


def test_multi_source_fast_dead_prefilter_keeps_two_streak_breaker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """快速判死的全死批不触发慢死降级，仍按原 2 连败阈值熔断后走备用源。"""
    pool, state, _now = _multi_source_env(monkeypatch, prober_delay=0.0)
    got = pool.acquire(min_lifetime=0.0)
    assert got == "9.9.9.9:8080"
    assert pool.stats()["source_breaker_trips"] == 1
    assert pool._primary_off_until == -float("inf")
    assert state["free_calls"] == 2


def test_single_source_slow_dead_does_not_set_primary_off(monkeypatch: pytest.MonkeyPatch) -> None:
    """单源配置下即使慢死也不设置主源降级窗口，保持原有行为不变。"""
    _install_fake_clock(monkeypatch)
    session = MagicMock(spec=requests.Session)
    session.get.return_value = MagicMock(text="1.1.1.1:8080")
    ps = ProxySettings(api=_API, num=1, ttl_sec=60, mode="always", degraded_mode="lenient")
    pool = ProxyPool(
        ps,
        session,
        prober=lambda _ip: time.sleep(3.0) or False,
        fallback_prober=lambda _ip: time.sleep(1.5) or False,
        prefilter_target=1,
    )
    with budget.request_budget(time.monotonic() + 60.0):
        assert pool.acquire(min_lifetime=0.0) is None
    assert pool._primary_off_until == -float("inf")


_FREE2 = "http://free.test/get"
_BACKUP2 = "http://backup.test/get"


def _dual_settings(**kw: object) -> ProxySettings:
    base: dict = {"api": f"{_FREE2},{_BACKUP2}", "num": 5, "ttl_sec": 60}
    base.update(kw)
    return ProxySettings(**base)


def test_multi_source_slow_delivery_uses_short_15s_window_and_recovers_at_16s(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """主源慢但有交付只短降级 15s（而非 60s），窗口内用备用，16s 后自动回探主源。"""
    now = _install_fake_clock(monkeypatch)
    state = {"free_calls": 0}
    urls: list[str] = []
    session = MagicMock(spec=requests.Session)

    def fake_get(url: str, **_kw: object) -> MagicMock:
        urls.append(url)
        if url == _FREE2:
            state["free_calls"] += 1
            if state["free_calls"] == 1:
                time.sleep(3.5)
                return MagicMock(text="5.5.5.5:8080")
            return MagicMock(text="7.7.7.7:8080")
        return MagicMock(text="6.6.6.6:8080")

    session.get.side_effect = fake_get
    pool = ProxyPool(_dual_settings(), session)
    assert pool.acquire() == "5.5.5.5:8080"
    win_rem = pool._primary_off_until - now[0]
    assert 14.0 < win_rem <= 15.0

    pool.report_failure("5.5.5.5:8080")
    assert pool.acquire() == "6.6.6.6:8080"
    assert urls[-1] == _BACKUP2

    time.sleep(16.0)
    pool.report_failure("6.6.6.6:8080")
    assert pool.acquire() == "7.7.7.7:8080"
    assert urls[-1] == _FREE2


def test_multi_source_empty_return_keeps_60s_failover_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """主源空返回/异常仍保持原 60s 降级窗口不变。"""
    now = _install_fake_clock(monkeypatch)
    session = MagicMock(spec=requests.Session)
    session.get.side_effect = [MagicMock(text="IP资源不足"), MagicMock(text="5.5.5.5:8080")]
    pool = ProxyPool(_dual_settings(), session)
    assert pool.acquire() == "5.5.5.5:8080"
    win_rem = pool._primary_off_until - now[0]
    assert 59.0 < win_rem <= 60.0


def test_multi_source_backup_empty_clears_failover_and_reprobes_primary(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """降级窗口内备用也空返回时，立即解除降级同轮回探主源（序列 主→备→主）拿到活 IP。"""
    _install_fake_clock(monkeypatch)
    state = {"free_calls": 0}
    urls: list[str] = []
    session = MagicMock(spec=requests.Session)

    def fake_get(url: str, **_kw: object) -> MagicMock:
        urls.append(url)
        if url == _FREE2:
            state["free_calls"] += 1
            if state["free_calls"] == 1:
                time.sleep(3.5)
                return MagicMock(text="\n".join(f"10.0.0.{i}:8080" for i in range(1, 6)))
            return MagicMock(text="9.9.9.9:8080")
        return MagicMock(text="")

    session.get.side_effect = fake_get
    prober = lambda ip: ip == "9.9.9.9:8080"  # noqa: E731
    pool = ProxyPool(
        _dual_settings(mode="always", degraded_mode="lenient"),
        session,
        prober=prober,
        fallback_prober=prober,
        prefilter_target=1,
    )
    assert pool.acquire(min_lifetime=0.0) == "9.9.9.9:8080"
    assert urls == [_FREE2, _BACKUP2, _FREE2]


def test_primary_failover_fallback_does_not_bypass_primary_breaker_cooldown(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """主源自身处于 _source_dead_until 熔断冷却时，备用空返回也不得绕过熔断去重打主源。"""
    now = _install_fake_clock(monkeypatch)
    urls: list[str] = []
    session = MagicMock(spec=requests.Session)

    def fake_get(url: str, **_kw: object) -> MagicMock:
        urls.append(url)
        return MagicMock(text="")

    session.get.side_effect = fake_get
    pool = ProxyPool(_dual_settings(), session)
    pool._primary_off_until = now[0] + 30.0
    pool._source_dead_until[_FREE2] = now[0] + 8.0

    assert pool._fetch_batch() == ([], None)
    assert urls == [_BACKUP2]
    assert now[0] < pool._primary_off_until


def test_http_client_dual_source_slow_free_and_dead_backup_recovers_to_free(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """端到端复现日常 .env 双源场景：主源首提慢 3.4s 给死批、随后恢复活 IP、备用无货 → 一次调用即回主源出数。"""
    now = _install_fake_clock(monkeypatch)
    counts = {"free": 0, "paid": 0}
    session = MagicMock(spec=requests.Session)

    def fake_get(url: str, **kw: object) -> MagicMock:
        if url == _FREE2:
            counts["free"] += 1
            if counts["free"] == 1:
                time.sleep(3.4)
                return MagicMock(text="\n".join(f"1.1.1.{i}:8080" for i in range(1, 6)))
            return MagicMock(text="8.8.8.8:8080")
        if url == _BACKUP2:
            counts["paid"] += 1
            return MagicMock(text="")
        if kw.get("proxies"):
            return MagicMock(status_code=200, text='{"rc":0,"data":{"total":2}}')
        raise requests.ConnectionError("direct banned")

    session.get.side_effect = fake_get
    ps = _dual_settings(mode="auto", direct_fails=1, degraded_mode="lenient")
    prober = lambda ip: ip == "8.8.8.8:8080"  # noqa: E731
    pool = ProxyPool(ps, session, prober=prober, fallback_prober=prober, prefilter_target=1)
    client = HttpClient(
        session,
        ProxyRouter(pool, ps),
        RetryPolicy(max_retries=4, jitter_sec=0.0),
        timeout_sec=3,
        connect_timeout_sec=3,
    )
    started = now[0]
    text = client.get_text("https://pushguest.test/api", {}, {})
    assert text == '{"rc":0,"data":{"total":2}}'
    assert counts["paid"] == 1  # 备用空返回 1 次后立即回免费主源，不在备用上连打 4~5 次
    assert now[0] - started < 12.0


def test_multi_source_partial_breaker_cooldown_remaining_only_waits_negative_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """多源只有主源熔断、备用未熔断时只需等负缓存剩余量，不陪主源等熔断。"""
    now = _install_fake_clock(monkeypatch)
    pool = ProxyPool(_dual_settings(mode="always"), MagicMock(spec=requests.Session))
    pool._source_dead_until[_FREE2] = now[0] + 8.0
    pool._empty_at = now[0]
    rem = pool.cooldown_remaining()
    assert 0.5 < rem <= 1.0

    # 主源熔断即将在 0.4s 内过期（早于 1s 负缓存）：负缓存一过也能回源，仍只等负缓存
    pool._source_dead_until[_FREE2] = now[0] + 0.4
    assert pool.cooldown_remaining() <= 1.0


def test_multi_source_all_breaker_cooldown_remaining_waits_earliest_breaker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """多源所有源在负缓存到期后仍处熔断时，才取最近熔断剩余与负缓存剩余的较大值。"""
    now = _install_fake_clock(monkeypatch)
    pool = ProxyPool(_dual_settings(mode="always"), MagicMock(spec=requests.Session))
    pool._source_dead_until[_FREE2] = now[0] + 8.0
    pool._source_dead_until[_BACKUP2] = now[0] + 5.0
    pool._empty_at = now[0]
    rem = pool.cooldown_remaining()
    assert 4.9 < rem <= 5.0

    # 单源等价性：负缓存剩余大于熔断剩余时仍返回负缓存剩余；熔断更长时返回熔断剩余
    single = ProxyPool(_settings_single(), MagicMock(spec=requests.Session))
    single._source_dead_until[_API] = now[0] + 8.0
    single._empty_at = now[0]
    assert 7.9 < single.cooldown_remaining() <= 8.0
    single._source_dead_until[_API] = now[0] + 0.5
    assert 0.9 < single.cooldown_remaining() <= 1.0


def _settings_single() -> ProxySettings:
    return ProxySettings(api=_API, num=1, ttl_sec=60, mode="always")


def test_http_client_partial_breaker_cooldown_waits_minimal_and_recovers_backup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """回归 X1：主源 8s 熔断中、备用源前 3.2s 限频 3.2s 后恢复，5s 页预算内必须及时等负缓存救回。"""
    now = _install_fake_clock(monkeypatch)
    b_fetch_times: list[float] = []
    biz_http_calls = 0
    t_b_start = [None]
    session = MagicMock(spec=requests.Session)

    def fake_get(url: str, **kw: object) -> MagicMock:
        nonlocal biz_http_calls
        if url == _FREE2:
            return MagicMock(text="1.1.1.1:8080")
        if url == _BACKUP2:
            b_fetch_times.append(now[0])
            if t_b_start[0] is None:
                t_b_start[0] = now[0]
            if now[0] - t_b_start[0] < 3.2:
                return MagicMock(text="IP资源不足")
            return MagicMock(text="6.6.6.6:8080")
        if kw.get("proxies"):
            biz_http_calls += 1
            return MagicMock(status_code=200, text='{"rc":0,"data":{"total":2}}')
        raise requests.ConnectionError("direct should not be used")

    session.get.side_effect = fake_get
    ps = _dual_settings(mode="always", prefilter_sources=1, num=1)
    pool = ProxyPool(
        ps, session, prober=lambda ip: True, fallback_prober=lambda ip: True, prefilter_target=1
    )
    pool._source_dead_until[_FREE2] = now[0] + 8.0
    pool._stats["source_breaker_trips"] = 1
    client = HttpClient(
        session,
        ProxyRouter(pool, ps),
        RetryPolicy(max_retries=4, backoff_sec=0.2, jitter_sec=0.0),
        timeout_sec=3,
        connect_timeout_sec=3,
    )
    started = now[0]
    with budget.request_budget(started + 5.0):
        text = client.get_text("https://pushguest.test/api", {}, {})
    assert text == '{"rc":0,"data":{"total":2}}'
    rel_times = [round(t - started, 3) for t in b_fetch_times]
    assert len(rel_times) >= 3, f"B 在预算内尝试次数不足: {rel_times}"
    assert 1.0 < rel_times[1] < 1.5, f"第二次 B 回源应紧接负缓存而非长睡 2.8s: {rel_times}"
    assert rel_times[-1] > 3.2, f"恢复后 B 应已被成功请求: {rel_times}"
    assert biz_http_calls == 1  # 业务请求只在拿到活 IP 后发一次并成功
