"""代理逻辑审计回归测试：在飞泄漏、租期准入/重置、关闭门闩与误淘汰、探测判据与边界。"""

from __future__ import annotations

import threading
from unittest.mock import MagicMock, patch

import pytest
import requests

from em.application.market_data import _make_prober
from em.core.proxy import ProxyPool, ProxyRouter, ProxySettings, fetch_proxies
from em.core.resilience import RetryPolicy
from em.core.session import BoundedProxyAdapter, ExplicitProxySession
from em.core.transport import HttpClient


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch):
    now = [0.0]
    monkeypatch.setattr("em.core.proxy.time.monotonic", lambda: now[0])
    monkeypatch.setattr("em.core.budget.time.sleep", lambda d: now.__setitem__(0, now[0] + d))
    return now


def _pool_session(*batches: str) -> MagicMock:
    s = MagicMock(spec=requests.Session)
    s.get.side_effect = [MagicMock(text=b, status_code=200) for b in batches]
    return s


def test_h1_renew_exception_never_leaks_count_or_escapes(clock, monkeypatch):
    ps = ProxySettings(api="http://supplier.test", mode="always", num=5, ttl_sec=30)
    pool = ProxyPool(
        ps, _pool_session("10.0.0.1:80\n10.0.0.2:80\n10.0.0.3:80\n10.0.0.4:80\n10.0.0.5:80")
    )
    biz = MagicMock()
    biz.get.return_value = MagicMock(status_code=200, text="ok")
    client = HttpClient(
        biz, ProxyRouter(pool, ps), RetryPolicy(max_retries=0), timeout_sec=4, connect_timeout_sec=2
    )
    with patch("time.monotonic", lambda: clock[0]):
        assert client.get_text("http://t.test", {}, {}) == "ok"
        clock[0] = 18.3  # 剩余 8.7s，minimum=2+4=6 -> 续期窗口内且过准入
        with patch.object(
            threading.Thread, "start", side_effect=RuntimeError("can't start new thread")
        ):
            assert client.get_text("http://t.test", {}, {}) == "ok"
        assert pool._in_flight == {}
        assert pool._renewing is False
        # 后台续期回调本身抛错时，快路径也不应抛给前台或漏计数
        monkeypatch.setattr(pool, "_maybe_renew", MagicMock(side_effect=RuntimeError("renew boom")))
        p = pool.acquire()
        assert p is not None
        pool.release(p)
        assert pool._in_flight == {}


def test_h1_leak_free_distribution_uses_all_five_slots(clock):
    ps = ProxySettings(api="http://s.test", num=5, ttl_sec=30)
    pool = ProxyPool(
        ps, _pool_session("10.0.0.1:80\n10.0.0.2:80\n10.0.0.3:80\n10.0.0.4:80\n10.0.0.5:80")
    )
    pool._batch_started_at = 0.0
    pool._adopt([f"10.0.0.{i}:80" for i in range(1, 6)], ps.api)
    clock[0] = 18.0
    with patch.object(
        threading.Thread, "start", side_effect=RuntimeError("can't start new thread")
    ):
        first = pool.acquire(6)
        assert first is not None
    held = [pool._take_live(2) for _ in range(4)] + [first]
    assert len(set(held)) == 5
    for p in set(held):
        pool.release(p)
    assert pool._in_flight == {}


def test_m1_mixed_batch_counts_only_qualifying_known(clock):
    ps = ProxySettings(api="http://s.test", num=4, ttl_sec=30, safety_margin_sec=3)
    supplier = _pool_session("10.0.0.2:80")
    probed = []

    def prober(ip: str) -> bool:
        probed.append(ip)
        return True

    pool = ProxyPool(ps, supplier, prober=prober, prefilter_target=1)
    pool._batch_started_at = 0.0
    pool._adopt(["10.0.0.1:80"], ps.api)
    clock[0] = 14.0  # A 剩余 13s；acquire(13) 准入要求 >13 -> A 不满足
    got = pool.acquire(13)
    assert got == "10.0.0.2:80"
    assert probed == ["10.0.0.2:80"]
    assert pool.remaining_lifetime("10.0.0.1:80") == pytest.approx(13.0)
    pool.release(got)


def test_m1_reserve_without_qualifying_lease_falls_through_to_fresh_fetch(clock):
    ps = ProxySettings(api="http://s.test", num=4, ttl_sec=30, safety_margin_sec=3)
    supplier = _pool_session("10.0.0.1:80\n10.0.0.2:80", "10.0.0.9:80")

    def prober(ip: str) -> bool:
        if ip == "10.0.0.2:80":
            clock[0] += 1.5  # 预留探活耗时把剩余租期压到不满足准入
        return True

    pool = ProxyPool(ps, supplier, prober=prober, prefilter_target=1)
    first = pool.acquire(6)  # 采纳 1，预留剩 2
    assert first == "10.0.0.1:80"
    pool.release(first)
    pool.report_failure(first)
    clock[0] = 13.4  # 预留未过半租期(13.5)，但探完 10.0.0.2 后时钟到 14.9，剩余 12.1 < req(14)=13.5
    got = pool.acquire(14)
    assert got == "10.0.0.9:80"
    assert pool.remaining_lifetime(got) > pool.lifetime_requirement(14)
    assert supplier.get.call_count == 2  # 预留未满足本次租期时继续回了新批
    pool.release(got)


def test_m3_squeezed_released_redelivery_keeps_original_lease(clock):
    ps = ProxySettings(api="http://s.test", num=1, ttl_sec=30, safety_margin_sec=0)
    supplier = _pool_session("192.0.2.1:80")
    pool = ProxyPool(ps, supplier)
    pool._batch_started_at = 0.0
    pool._adopt(["192.0.2.1:80"], ps.api)
    p = pool.acquire()
    assert p == "192.0.2.1:80"
    clock[0] = 1.0
    pool._batch_started_at = 1.0
    pool._adopt(["192.0.2.2:80"], ps.api)
    clock[0] = 2.0
    pool._batch_started_at = 2.0
    pool._adopt(["192.0.2.3:80"], ps.api)
    assert p not in ([pool._current] if pool._current else []) + pool._standby
    clock[0] = 5.0
    pool.release(p)
    assert pool._in_flight == {}
    assert pool._adopted_at.get(p) == 0.0  # 保留原租期起点
    # 原租期内源重复交付 p：走真实 pool.acquire 回源路径后租期不得重置
    clock[0] = 10.0
    for other in list({x for x in ([pool._current] if pool._current else []) + pool._standby if x}):
        pool.report_failure(other)
    pool._session = _pool_session("192.0.2.1:80")
    assert pool.acquire() == p
    assert pool._adopted_at[p] == 0.0
    assert pool.remaining_lifetime(p) == pytest.approx(20.0)
    clock[0] = 30.0
    assert not pool._is_live(p)
    pool.release(p)


def test_m4_adapter_closed_latch_blocks_send_and_manager_recreation():
    adapter = BoundedProxyAdapter()
    adapter.close()
    with pytest.raises(requests.ConnectionError):
        adapter.proxy_manager_for("http://192.0.2.1:80")
    req = requests.Request("GET", "http://target.test").prepare()
    with pytest.raises(requests.ConnectionError):
        adapter.send(req, proxies={"http": "http://192.0.2.1:80"})
    assert adapter.proxy_manager == {}


def test_m4_close_during_inflight_does_not_blacklist_proxy_or_leak_manager():
    ps = ProxySettings(api="http://s.test", mode="always", num=1)
    pool = ProxyPool(ps, _pool_session("1.2.3.4:8080"))
    pool._batch_started_at = __import__("time").monotonic()
    pool._adopt(["1.2.3.4:8080"], ps.api)
    sess = ExplicitProxySession()
    client = HttpClient(
        sess, ProxyRouter(pool, ps), RetryPolicy(max_retries=3, jitter_sec=0), timeout_sec=5
    )

    from urllib3.connectionpool import HTTPConnectionPool

    entered = threading.Event()
    proceed = threading.Event()
    orig_urlopen = HTTPConnectionPool.urlopen
    once = [True]

    def gated(self, *a, **kw):
        if once[0]:
            once[0] = False
            entered.set()
            proceed.wait(5)
        return orig_urlopen(self, *a, **kw)

    outcome = []

    with patch.object(HTTPConnectionPool, "urlopen", gated):
        t = threading.Thread(
            target=lambda: _run_catching(client.get_text, "http://t.test", outcome)
        )
        t.start()
        assert entered.wait(5)
        client.close()
        proceed.set()
        t.join(5)

    assert outcome and outcome[0] == "closed"
    assert pool._failed_at == {}
    assert pool.stats()["ip_failures"] == 0
    assert pool._in_flight == {}
    assert len(sess.get_adapter("http://").proxy_manager) == 0


def _run_catching(fn, url, out: list) -> None:
    try:
        fn(url, {}, {})
        out.append("ok")
    except RuntimeError as exc:
        out.append("closed" if "已关闭" in str(exc) else type(exc).__name__)
    except Exception as exc:
        out.append(type(exc).__name__)


def test_m4_hold_rejected_after_pool_close():
    pool = ProxyPool(ProxySettings(api="http://s.test"), _pool_session("1.1.1.1:80"))
    p = pool.acquire()
    pool.release(p)
    pool.close()
    assert pool.hold(p) is False
    assert pool._in_flight == {}


def test_l1_abandon_without_matching_probe_route_is_noop():
    router = ProxyRouter(MagicMock(), ProxySettings(api="http://x", mode="auto"))
    from em.core.proxy import HostState

    router._hosts["h"] = HostState("h", mode="probe", probe_in_flight=True, generation=2)
    # 无 route 的其他线程调用 abandon 不得解除他人探测单飞
    router.abandon("h", None)
    assert router.host_state("h").mode == "probe"
    assert router.host_state("h").probe_in_flight is True
    # 持有其他 host route 的本线程调用也不得误解除 h 的单飞
    router._local.route = ("other.test", 1, True)
    router.abandon("h", None)
    assert router.host_state("h").probe_in_flight is True
    # 真正的探测持有者仍可正常解除
    router._local.route = ("h", 2, True)
    router.abandon("h", None)
    assert router.host_state("h").probe_in_flight is False
    assert router.host_state("h").mode == "proxy"


def test_l2_base_exception_releases_probe_single_flight():
    ps = ProxySettings(api="http://x", mode="auto")
    pool = ProxyPool(ps, MagicMock())
    router = ProxyRouter(pool, ps)
    from em.core.proxy import HostState

    router._hosts["h"] = HostState("h", mode="probe", probe_in_flight=False, generation=1)
    sess = MagicMock()

    class Interrupt(BaseException):
        pass

    sess.get.side_effect = Interrupt()
    client = HttpClient(sess, router, RetryPolicy(max_retries=2), timeout_sec=3)
    with pytest.raises(Interrupt):
        client.get_text("http://h/", {}, {})
    st = router.host_state("h")
    assert st is not None and st.probe_in_flight is False and st.mode == "proxy"
    assert pool._in_flight == {}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ('{"rc":102,"rt":1,"data":null}', False),
        ('cb({"rc":-1,"data":null});', False),
        ('<html><script>var "rc" = 1;</script></html>', False),
        ('{"rc":0,"data":{"total":1}}', True),
        ('cb({"rc":0,"data":{"total":1}});', True),
    ],
)
def test_l4_prober_matches_business_rc0_contract(text, expected):
    sess = MagicMock(spec=requests.Session)
    sess.get.return_value = MagicMock(status_code=200, text=text)
    assert _make_prober(sess, 2.5)("1.1.1.1:8080") is expected


def test_l4_prober_uses_registry_business_validator(monkeypatch: pytest.MonkeyPatch):
    from em.application import registry

    seen = []

    def fake_validator(text: str) -> bool:
        seen.append(text)
        return True

    monkeypatch.setattr(registry, "is_valid_payload", fake_validator)
    sess = MagicMock(spec=requests.Session)
    sess.get.return_value = MagicMock(status_code=200, text="not-json")
    assert _make_prober(sess, 2.5)("1.1.1.1:8080") is True
    assert seen == ["not-json"]


def test_l9_proxy_entry_ranges_checked():
    text = "\n".join(
        [
            "999.1.1.1:8080",
            "256.0.0.1:8080",
            "1.2.3.4:0",
            "1.2.3.4:65536",
            "1.2.3.4:99999",
            "1.2.3.4:" + "9" * 5000,
            "domain.example.com:8080",
            "https://user:pw@192.0.2.8:443",
            "192.0.2.9:65535",
        ]
    )
    got = fetch_proxies(ProxySettings(api="http://s.test"), _pool_session(text))
    assert got == ["https://user:pw@192.0.2.8:443", "192.0.2.9:65535"]


def test_l11_renew_worker_exception_backoffs_without_propagating(clock):
    ps = ProxySettings(api="http://s.test", ttl_sec=30)
    pool = ProxyPool(ps, _pool_session("1.1.1.1:80"), prober=lambda _: True, prefilter_target=1)
    p = pool.acquire()
    pool.release(p)
    clock[0] = 25.0

    def boom(_ip: str) -> bool:
        raise RuntimeError("custom prober boom")

    pool._prober = boom
    pool._renewing = True
    pool._renew_worker()  # 不得向外抛异常
    assert pool._renewing is False
    assert pool._renew_after >= clock[0] + pool._RENEW_RETRY_SEC
    assert pool._current == p  # 旧批次保留


def test_l12_prefilter_stops_new_waves_after_close():
    entered = threading.Event()
    release_probe = threading.Event()
    calls = []

    def prober(ip: str) -> bool:
        calls.append(ip)
        entered.set()
        release_probe.wait(3)
        return False

    pool = ProxyPool(
        ProxySettings(api="http://s.test", num=5), MagicMock(), prober=prober, prefilter_target=1
    )
    result = {}

    t = threading.Thread(
        target=lambda: result.setdefault(
            "r", pool._prefilter(["10.0.0.1:80", "10.0.0.2:80", "10.0.0.3:80"], need=1)
        )
    )
    t.start()
    assert entered.wait(2)
    pool.close()  # 当前预筛不在 renew_thread 上，close 立即置位 _closed
    release_probe.set()
    t.join(3)
    assert not t.is_alive()
    assert calls == ["10.0.0.1:80"]  # 关闭后不再发起后续波的探测
