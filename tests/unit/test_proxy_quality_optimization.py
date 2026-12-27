"""基于真网代理 IP 质量的深度优化回归：超时自锁解除、host 隔离、软超时路由与质量分发。"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
import requests

from em.core.errors import ProxyConnectError, UpstreamReadTimeout
from em.core.proxy import ProxyPool, ProxyRouter, ProxySettings
from em.core.resilience import RetryPolicy
from em.core.transport import HttpClient


def _read_timeout_exc(msg: str = "read timeout") -> requests.ReadTimeout:
    err = requests.ReadTimeout(msg)
    err._em_network_phase = "response_headers"
    return err


def _client_with_session(session: MagicMock, mode: str = "auto", **router_kw) -> HttpClient:
    ps = ProxySettings(api="http://supplier.test", mode=mode, num=2, **router_kw)  # type: ignore[arg-type]
    pool_session = MagicMock(spec=requests.Session)
    pool_session.get.return_value = MagicMock(text="1.1.1.1:8080\n2.2.2.2:8080")
    pool = ProxyPool(ps, pool_session)
    router = ProxyRouter(pool, ps)
    return HttpClient(
        session,
        router,
        RetryPolicy(max_retries=1, backoff_sec=0.0, connect_backoff_sec=0.0, jitter_sec=0.0),
        timeout_sec=15,
        connect_timeout_sec=3,
        dynamic_timeout=True,
    )


def test_host_rtt_windows_isolate_fast_host_from_slow_host():
    session = MagicMock(spec=requests.Session)
    client = _client_with_session(session, mode="never")
    for _ in range(10):
        client._record_rtt(None, 0.05, host="fast.test")
    assert client._read_timeout(None, host="fast.test") == pytest.approx(1.5)
    # 同一直连桶的快样本不再压窄未测慢 host 的读超时
    assert client._read_timeout(None, host="slow.test") == pytest.approx(15.0)
    # 不传 host 的旧调用保持聚合桶口径
    assert client._read_timeout(None) == pytest.approx(1.5)


def test_read_timeout_feedback_widens_budget_and_never_switches_direct_to_proxy():
    session = MagicMock(spec=requests.Session)
    session.get.side_effect = [_read_timeout_exc(), _read_timeout_exc()]
    client = _client_with_session(session, mode="auto", direct_fails=1)
    # 先把 slow.test 自己的窗口压到下限 1.5s（模拟该 host 曾连续出现快响应）
    for _ in range(20):
        client._record_rtt(None, 0.05, host="slow.test")
    assert client._read_timeout(None, host="slow.test") == pytest.approx(1.5)

    with pytest.raises(UpstreamReadTimeout):
        client.get_text("http://slow.test/big", {}, {})

    st = client._router.host_state("slow.test")
    assert st is not None and st.mode == "direct"  # 软读超时不得按 direct_fails=1 切去代理
    # 两次超时反馈（1.5×1.5=2.25）进入 20 窗口使 P95 抬到 2.25 → P95×3=6.75s
    assert client._read_timeout(None, host="slow.test") == pytest.approx(6.75)


def test_proven_proxy_removed_after_egress_failure():
    session = MagicMock(spec=requests.Session)
    session.get.side_effect = requests.ConnectionError("conn reset")
    client = _client_with_session(session, mode="always")
    client._proven_proxies.update({"1.1.1.1:8080", "2.2.2.2:8080"})
    with pytest.raises(ProxyConnectError):
        client.get_text("http://h.test/x", {}, {})
    # 失败过的出口不得继续留在 proven 集合享受宽松连接超时
    used = {c.kwargs["proxies"]["https"].replace("http://", "") for c in session.get.call_args_list}
    assert client._proven_proxies.isdisjoint(used)


def test_pool_prefers_ip_without_open_soft_strikes():
    pool_session = MagicMock(spec=requests.Session)
    pool_session.get.return_value = MagicMock(text="10.0.0.1:80\n10.0.0.2:80")
    pool = ProxyPool(ProxySettings(api="http://s.test", num=2), pool_session)
    ip1, ip2 = "10.0.0.1:80", "10.0.0.2:80"
    pool._batch_started_at = __import__("time").monotonic()
    pool._adopt([ip1, ip2], "http://s.test")
    # 让 ip1 在飞更少（旧纯在飞策略必选中 ip1），但 ip1 有未清零软失败
    pool.report_failure(ip1, hard=False)
    pool._in_flight = {ip1: 0, ip2: 1}
    chosen = pool.acquire()
    assert chosen == ip2
    pool.release(chosen)
    pool._in_flight = {}

    # 抖动恢复后 _strikes 清零，恢复最少在飞均衡
    pool.report_success(ip1)
    pool._in_flight = {ip2: 1}
    chosen2 = pool.acquire()
    assert chosen2 == ip1
    pool.release(chosen2)


def test_fetch_min_interval_only_applies_when_configured(monkeypatch: pytest.MonkeyPatch):
    sleeps: list[float] = []
    now = [100.0]

    def fake_sleep(d):
        sleeps.append(round(d, 4))
        now[0] += d

    monkeypatch.setattr("em.core.proxy.time.sleep", fake_sleep)
    monkeypatch.setattr("em.core.proxy.time.monotonic", lambda: now[0])

    # 默认 0：不插入额外提取间隔睡眠（只保留既有轮间退避）
    s0 = MagicMock()
    s0.get.return_value = MagicMock(text="10.0.0.1:80")
    pool0 = ProxyPool(ProxySettings(api="http://s.test", num=1, fetch_min_interval_sec=0.0), s0)
    pool0._fetch_batch()
    pool0._fetch_batch()
    assert sleeps == []

    # 开启 1.2s：同源连续提取自动补齐间隔
    s1 = MagicMock()
    s1.get.return_value = MagicMock(text="10.0.0.1:80")
    pool1 = ProxyPool(ProxySettings(api="http://s.test", num=1, fetch_min_interval_sec=1.2), s1)
    pool1._fetch_batch()
    now[0] += 0.2
    pool1._fetch_batch()
    assert sleeps == [pytest.approx(1.0)]
