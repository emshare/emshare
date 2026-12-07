"""上游繁忙不能遗留 auto 路由的探测单飞，也不能消耗末次退避。"""

import json
from unittest.mock import MagicMock

import pytest
import requests

from em.channels.eastmoney.source import _validate_datacenter
from em.core.errors import UpstreamBusyError
from em.core.proxy import ProxyPool, ProxyRouter, ProxySettings
from em.core.resilience import RetryPolicy
from em.core.transport import HttpClient


@pytest.mark.parametrize("max_retries", [0, 1, 3])
def test_busy_probe_can_recover_without_penalizing_proxy(monkeypatch, max_retries):
    host = "datacenter-web.eastmoney.com"
    target = f"https://{host}/api/data/v1/get"
    supplier = MagicMock(spec=requests.Session)
    supplier.get.return_value = MagicMock(text="192.0.2.1:8080")
    settings = ProxySettings(
        api="https://supplier.test",
        mode="auto",
        ttl_sec=60,
        cooldown_sec=0,
        proxy_successes=1,
    )
    pool = ProxyPool(settings, supplier)
    router = ProxyRouter(pool, settings)
    session = MagicMock(spec=requests.Session)
    session.get.return_value = MagicMock(
        status_code=200,
        text=json.dumps({"success": False, "message": "服务器繁忙", "code": 9701, "result": None}),
    )
    client = HttpClient(session, router, RetryPolicy(max_retries=max_retries), timeout_sec=5)
    backoffs = []
    monkeypatch.setattr("em.core.transport.sleep_backoff", lambda *args: backoffs.append(args) or 0)
    try:
        # 正常状态转换：直连被封 → 代理成功 → 冷却到期后等待唯一一次直连探测。
        assert router.acquire(host) is None
        router.report_result(host, None, success=False, banned=True)
        proxy = router.acquire(host)
        router.report_result(host, proxy, success=True)
        router.release(proxy)
        assert router.host_state(host).mode == "probe"

        with pytest.raises(UpstreamBusyError, match="9701"):
            client.get_text(target, {}, {}, validator=_validate_datacenter)

        expected_calls = min(max_retries + 1, 2)
        assert session.get.call_count == expected_calls
        assert len(backoffs) == expected_calls - 1
        assert pool.stats()["ip_failures"] == 0
        assert router.host_state(host).probe_in_flight is False
        assert router.host_state(host).mode == "proxy"

        # 繁忙解除后仍可重新发起直连探测，不能永远停留在 probe_in_flight=True。
        session.get.return_value = MagicMock(status_code=200, text="ok")
        assert client.get_text(target, {}, {}) == "ok"
        assert session.get.call_args.kwargs["proxies"] is not None
        assert router.host_state(host).mode == "probe"
        assert client.get_text(target, {}, {}) == "ok"
        assert session.get.call_args.kwargs["proxies"] is None
        assert router.host_state(host).mode == "direct"
    finally:
        client.close()
