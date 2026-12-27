"""动态代理池：TTL 内复用、失败即淘汰换 IP、池内备选。

与 LoongSoar 的 ProxyPool 同构，但只保留抓取所需的判据（不引入连接层跨 origin 启发式）。
"""

import concurrent.futures
import hashlib
import logging
import re
import threading
import time
from collections.abc import Callable
from contextvars import copy_context
from dataclasses import dataclass
from typing import Any, Literal
from urllib.parse import urlparse

import requests

from em.core import budget
from em.core.errors import ConfigError, ProxyUnavailableError
from em.core.session import ExplicitProxySession

log = logging.getLogger(__name__)

# 代理条目：ip:port，可选 http(s):// 前缀与 user:pass@ 认证（厂商裸返回 ip:port 为主）。
# 不接受 socks：requests 需要 PySocks 才能用，本项目不引新依赖。
_PROXY_RE = re.compile(r"^(?:https?://)?(?:[^@\s]+@)?\d{1,3}(?:\.\d{1,3}){3}:\d+$")
# 回源空返回（IP 资源不足/限频）后的负缓存窗口：此期间排队线程直接退化直连，
# 不再连环调用代理 API（单飞只能合并同刻等待，挡不住前一个回源结束后的后继线程）
_EMPTY_REFILL_COOLDOWN_SEC = 1.0
# 回源轮间短退避：整批不可用后立刻重拉等于连打限流中的 API，0.2s 与连接类退避同量级
_REFILL_ROUND_BACKOFF_SEC = 0.2
# 代理 API 回源的连接超时（秒）：读取仍用 ProxySettings.timeout_sec，二者分别计时
_PROXY_API_CONNECT_TIMEOUT_SEC = 3
# proxy 态池空时的重试等待：回源单飞通常零点几秒产出新批次，
# 短等一次再取，避免静默退化直连（此刻直连多半正是被封才切的代理）
_POOL_EMPTY_RETRY_SEC = 0.3
# 预筛/黑名单判死导致的连败只短冷却 8s：源本身能交付 IP，整批不可用多因预筛假阴性或
# 上游短时抖动；源空返回/异常的 60s 熔断与 1s 空返回负缓存保持不变
_PREFILTER_DEAD_COOLDOWN_SEC = 8.0
# 多源下主源“慢死”（预筛超阈值且整批无活 IP）的短降级窗口：比空返回的 60s 短，
# 让付费备用源及时接住业务，窗口过后立即回探免费主源，不长期占用付费流量
_PREFILTER_SLOW_FAILOVER_SEC = 15.0
# auto 模式共享直连封禁记忆的有效期：期内新建客户端直接复用结论，过期再给直连恢复机会
_DIRECT_BAN_TTL_SEC = 120.0
ProxyMode = Literal["auto", "always", "never"]
_VALID_MODES = ("auto", "always", "never")
# 整批探测全死后的处置：adopt=暂停预筛（批次直接进池，旧行为）；
# lenient=改用更短读超时的快筛继续过滤，避免把未验证的 hang IP 交给业务侧鉴死
DegradedMode = Literal["adopt", "lenient"]
_VALID_DEGRADED = ("adopt", "lenient")


def _is_valid_entry(line: str) -> bool:
    """校验代理条目结构与 IP 八位组、端口数值范围（不含域名/IPv6，与既有约定一致）。"""
    if not _PROXY_RE.match(line):
        return False
    hostport = line.split("@", 1)[-1].split("://", 1)[-1]
    host, _, port_s = hostport.rpartition(":")
    if len(port_s) > 5 or not 1 <= int(port_s) <= 65535:
        return False
    return all(0 <= int(octet) <= 255 for octet in host.split("."))


@dataclass(frozen=True)
class ProxySettings:
    api: str
    enabled: bool = True
    num: int = 1
    ttl_sec: int = 30
    safety_margin_sec: int = 3
    timeout_sec: int = 8
    mode: ProxyMode = "auto"
    direct_fails: int = 1
    proxy_successes: int = 5
    cooldown_sec: int = 300
    # 参与回源预筛的源数量（按 ``api`` 书写顺序，前 N 个）。
    prefilter_sources: int = 1
    # 同源两次提取的最小间隔秒数：默认 0 不限（单测/自建源），生产装配层按厂商限频规则传入
    fetch_min_interval_sec: float = 0.0
    # 默认降级快筛：实测同窗口对照下失败数 4→1 / 11→5 / 10→0，采购从未更高；
    # adopt（暂停预筛直接放行）保留为回退路径，出问题可用环境变量切回
    degraded_mode: DegradedMode = "lenient"

    def __post_init__(self) -> None:
        if self.timeout_sec <= 0:
            raise ConfigError("timeout_sec 必须为正")
        if self.safety_margin_sec < 0:
            raise ConfigError("safety_margin_sec 不能为负")
        if self.num < 1:
            raise ConfigError("num 必须 >= 1")
        if self.ttl_sec <= self.safety_margin_sec:
            raise ConfigError("ttl_sec 必须大于 safety_margin_sec")
        if self.mode not in _VALID_MODES:
            raise ConfigError(f"mode 必须是 {','.join(_VALID_MODES)}")
        if self.direct_fails < 1:
            raise ConfigError("direct_fails 必须 >= 1")
        if self.proxy_successes < 1:
            raise ConfigError("proxy_successes 必须 >= 1")
        if self.cooldown_sec < 0:
            raise ConfigError("cooldown_sec 不能为负")
        if self.prefilter_sources < 0:
            raise ConfigError("prefilter_sources 不能为负")
        if self.fetch_min_interval_sec < 0:
            raise ConfigError("fetch_min_interval_sec 不能为负")
        if self.degraded_mode not in _VALID_DEGRADED:
            raise ConfigError(f"degraded_mode 必须是 {','.join(_VALID_DEGRADED)}")


def proxy_url(entry: str) -> str:
    """把代理条目规范成 requests 可用的 URL：裸 ``ip:port`` 补 ``http://`` 前缀。

    显式 schema 或带认证的原样返回——``https://`` 表示"到代理本身的连接走 TLS"，
    与目标站点是否 HTTPS 无关。
    """
    return entry if "://" in entry else f"http://{entry}"


def fetch_proxies(
    settings: ProxySettings, session: ExplicitProxySession, url: str | None = None
) -> list[str]:
    """从代理源取一批 'ip:port'；采购失败返回空列表，路由决定如何处理。

    ``url`` 缺省取 ``settings.api`` 首个源（多源逗号分隔，主源在前）。
    返回全部解析条目供交付统计，调用方去重与截断。
    """
    url = url or settings.api.split(",")[0].strip()
    try:
        text = session.get(
            url, timeout=budget.timeouts(_PROXY_API_CONNECT_TIMEOUT_SEC, settings.timeout_sec)
        ).text.strip()
    except requests.RequestException as exc:
        log.debug("获取代理失败: %s", type(exc).__name__)
        return []
    budget.remaining()
    lines = [ln.strip() for ln in text.splitlines() if _is_valid_entry(ln.strip())]
    if not lines and text:
        log.warning("代理源返回非预期格式，本轮未获取代理")
    return lines


class ProxyPool:
    """短效动态代理池。``enabled=False`` 时 ``acquire`` 返回 None（走直连）。

    ``prober`` 为可选的回源预筛回调（``ip -> bool``，True=可用）：死 IP 高发时段
    在进池前并发探测，判死的直接记黑名单，避免死 IP 的识别成本由业务请求承担。
    渠道无关：探测目标由调用方（应用层）注入，``None`` 时完全不预筛。
    """

    # 预筛并发度与超时由探测回调自持，池内仅控制并发线程上限。
    # 需 >= EM_PROXY_NUM（默认 5）：单波并发探测整批，两波串行会倍增单飞锁持有时间
    _PREFILTER_WORKERS = 6
    # 预筛降级窗口：整批筛死时进入降级，窗口过后自动恢复严格探测。
    # adopt 模式窗口内完全不探测（直接进池，由业务自然淘汰）；lenient 模式窗口内
    # 改用短超时快筛继续过滤——实测放行未验证 IP 的代价（每个 hang 撞 2 次业务超时
    # ≈3.5s）远高于一次快筛（≈1.5s），因此 lenient 窗口可以更短
    _PREFILTER_OFF_WINDOW_SEC = 10.0
    _PREFILTER_LENIENT_WINDOW_SEC = 5.0
    # 连败熔断：某源连续若干批"整批不可用"后冷却一段时间，不再回源。
    # 实测全死窗口里一次运行可买 45 个 IP 只为 2 个有产出（且占住单飞锁 34s），
    # 而连续 3 批全死的概率已很低；阈值 2 让它尽早停手，60s 冷却给源恢复时间
    _ALL_DEAD_LIMIT = 2
    _SOURCE_DEAD_COOLDOWN_SEC = 60.0
    # 多源降级：主源（如免费源）空返回/异常时备用源顶 60s；主源回源慢但已交付 IP 时只短降级 15s，
    # 避免免费主源偶发慢 3~5s 就被关掉 60s 去烧付费备用；降级窗口内跳过主源，窗口后自动试探恢复
    _PRIMARY_SLOW_SEC = 3.0
    _PRIMARY_FAILOVER_SEC = 60.0
    _PRIMARY_SLOW_DELIVER_FAILOVER_SEC = 15.0
    # 软失败（读超时）容忍次数：一次读超时既可能是出口坏了，也可能是单页慢，
    # 换 IP 对后者只是再付一次握手并把好出口黑掉一个 TTL，因此连续两次才淘汰
    _SOFT_FAIL_LIMIT = 2
    # 续期提前量：回源 + 预筛实测 2.4~3.2s，提前 3s 触发才能保证新批次在旧 IP
    # 硬到期（TTL - 安全余量）之前就绪，把"全体 worker 停在回源锁上"的悬崖变成平滑交接
    _RENEW_LEAD_SEC = 3.0
    # 续期失败后的重试间隔：空返回已有 1s 负缓存，这里再退避一次避免每个 acquire 都起线程
    _RENEW_RETRY_SEC = 1.0
    _HISTORY_LIMIT = 8192
    # 并发溢出：在池 IP 的在飞数都超过它时，从预留里再探一个补进池
    _SPILL_IN_FLIGHT = 2

    def __init__(
        self,
        settings: ProxySettings,
        session: ExplicitProxySession,
        prober: Callable[[str], bool] | None = None,
        fallback_prober: Callable[[str], bool] | None = None,
        prefilter_target: int | None = None,
    ) -> None:
        # 预筛目标：探到这么多个活 IP 就停，其余不探测、留作预留（不进池）。
        # 代理按"经该 IP 发出过请求"计费（探测与连接失败都算），整批全探等于整批计费。
        # 池里只放已验证的 IP；在池 IP 失效或并发挤不下时，再从预留里按需探测补充。
        # None = 整批全探（旧行为）
        if prefilter_target is not None and prefilter_target < 1:
            raise ConfigError("prefilter_target 必须 >= 1")
        self._prefilter_target = prefilter_target
        self._settings = settings
        self._session = session
        self._prober = prober
        # 降级窗口内使用的快筛（读超时更短）；None 或非 lenient 模式时退回 adopt 行为
        self._fallback_prober = fallback_prober
        self._lenient = settings.degraded_mode == "lenient" and fallback_prober is not None
        # 多源：EM_PROXY_API 逗号分隔，首个为主源，其余为备用源
        self._apis: list[str] = [u.strip() for u in settings.api.split(",") if u.strip()]
        self._source_index = {url: i for i, url in enumerate(self._apis)}
        # 只有配了备用源，主源降级才有意义：单源时"跳过主源"等于禁用整个回源
        self._has_backup = len(self._apis) > 1
        self._primary_off_until = -float("inf")  # 主源降级截止时刻
        self._current: str | None = None
        # 逐 IP 采纳时刻：批内 IP 共享同一个时刻会让它们同时到期，
        # 5 个 worker 会在同一瞬间一起等回源；按 IP 记录才能分别续期与分别过期
        self._adopted_at: dict[str, float] = {}
        self._standby: list[str] = []
        self._renewing = False  # 后台续期在飞（单飞，避免每个 acquire 起一个线程）
        self._renew_thread: threading.Thread | None = None
        self._closed = False
        self._renew_after = 0.0  # 续期失败后的下次允许时刻
        self._batch_started_at = 0.0
        self._refill_blocked_until = 0.0
        self._failed_at: dict[str, float] = {}
        self._in_flight: dict[str, int] = {}  # 各 IP 当前在飞请求数（最少在飞优先分发依据）
        self._lock = threading.Lock()  # 仅保护上述内存状态，临界区内禁止网络调用
        self._refill_lock = threading.Lock()  # 回源单飞：并发缺 IP 时只发起一次代理 API 请求
        self._empty_at = -float("inf")  # 最近一次回源空返回时刻（负缓存哨兵，见模块常量）
        # 预筛降级截止时刻：整批筛死后进入窗口，窗口内按 degraded_mode 处置
        self._prefilter_degraded_until = -float("inf")
        self._strikes: dict[str, int] = {}  # 各 IP 连续软失败次数（读超时，两次才淘汰）
        # 连败熔断：某源连续"整批不可用"的次数与冷却截止时刻（逐源，避免拖累备用源）
        self._dead_streak: dict[str, int] = {}
        self._source_dead_until: dict[str, float] = {}
        self._last_fetch_at: dict[str, float] = {}  # 各源上次提取发起时刻（最小提取间隔控制）
        self._ips_unique: set[str] = set()
        self._ips_served: set[str] = set()  # 真正发出过业务请求的 IP
        self._ips_productive: set[str] = set()  # 至少成功过一次业务请求的 IP
        self._ips_touched: set[str] = set()  # 发出过请求的 IP（探测或业务，计费口径）
        # 预留：已提取但未探测的 IP（提取不计费）；与其批次的采购时刻、来源一并保存
        self._reserve: list[str] = []
        self._reserve_started = 0.0
        self._reserve_source: str | None = None
        self._history_truncated = False
        # 分源账本：主备顺序目前是静态配置，质量（淘汰率）只能靠分源统计判断
        self._source_labels = {
            url: f"src{i}:{urlparse(url).hostname or '?'}#{hashlib.sha1(url.encode()).hexdigest()[:6]}"
            for i, url in enumerate(self._apis)
        }
        self._source_stats: dict[str, dict[str, int]] = {
            label: {"calls": 0, "returned": 0, "rejected": 0, "adopted": 0}
            for label in self._source_labels.values()
        }
        # 健康指标（只读快照见 stats()）：回源调用/空返回/耗时、采纳 IP 数、失败上报次数
        self._stats = {
            "lifetime_filtered": 0,
            "lifetime_hold_rejected": 0,
            "lifetime_refill_suppressed": 0,
            "fetch_calls": 0,
            "fetch_empty": 0,
            "ips_returned": 0,
            "ips_adopted": 0,
            "ip_failures": 0,  # 淘汰（硬失败或连续两次软失败）
            "soft_failures": 0,  # 读超时次数（首次软失败不淘汰）
            "prefilter_rejected": 0,  # 预筛判死未进池的 IP 数
            "prefilter_skipped": 0,  # 已够用而未探测、转入预留的 IP 数
            "reserve_adopted": 0,  # 之后从预留里探活补进池的 IP 数
            "prefilter_lenient_rejected": 0,  # 其中由降级快筛判死的（用于评估降级策略）
            "degraded_adopted": 0,  # adopt 模式下未探测就进池的 IP 数（降级策略的暴露面）
            "degraded_events": 0,  # 整批全死进入降级窗口的次数（两种模式的共同触发口径）
            "source_breaker_trips": 0,  # 连续全死触发熔断的次数
            "refill_sec": 0.0,  # 代理 API 回源耗时累计（含在单飞锁内，并发线程等待会放大）
            "prefilter_sec": 0.0,  # 回源预筛探测的墙钟耗时累计（批次内并发）
        }
        if prober is not None and settings.prefilter_sources < len(self._apis):
            log.info(
                "预筛只作用于前 %d 个源（共 %d 个），其余源直接进池",
                settings.prefilter_sources,
                len(self._apis),
            )

    @property
    def enabled(self) -> bool:
        return self._settings.enabled

    @property
    def has_sources(self) -> bool:
        """是否配置了至少一个代理源；没有的话开着也换不出 IP。"""
        return bool(self._apis)

    def acquire(self, min_lifetime: float = 0.0) -> str | None:
        """取一个可用代理 'ip:port'；不可用或关闭时返回 None。

        快速路径（current/standby 命中）只瞬时持状态锁；需要回源时改用独立的
        ``_refill_lock`` 单飞——回源期间不阻塞其他线程的失败上报与状态读取，
        同样缺 IP 的线程在锁外等待同一批结果，避免并发打代理 API 浪费提取配额。
        ``min_lifetime`` 为本次请求期望的剩余秒数，准入最多预留半个有效租期。
        """
        if not self._settings.enabled or self._closed:
            return None
        proxy = self._take_live(min_lifetime)
        if proxy is not None:
            # 快路径命中后顺便触发后台续期：旧 IP 继续发放，业务线程不等回源；
            # 后台续期异常不得抛给前台（否则 _take_live 已加的在飞计数无人归还）
            try:
                self._maybe_renew(self.lifetime_requirement(min_lifetime))
            except Exception as exc:
                log.warning("代理池后台续期触发异常: %s", exc)
            return proxy
        with budget.acquire_lock(self._refill_lock):
            # double-check：等待回源期间可能已有其他线程填充
            proxy = self._take_live(min_lifetime)
            if proxy is not None:
                return proxy
            # 回源无产出不在此封锁：空返回有 1s 负缓存、整批不可用有熔断；
            # 只有"源重复交付在池 IP"才抑制回源到其到期（见 _refill_rounds）
            self._refill(min_lifetime)
            return self._take_live(min_lifetime)

    def lifetime_requirement(self, requested: float) -> float:
        """准入最多预留半个租期；实际 I/O 超时另受剩余租期限制。"""
        capacity = self._settings.ttl_sec - self._settings.safety_margin_sec
        return min(max(requested, 0.0), capacity / 2)

    def remaining_lifetime(self, proxy: str) -> float:
        with self._lock:
            return max(0.0, self._remaining_locked(proxy))

    def cooldown_remaining(self) -> float:
        """距下一次可回源的冷却剩余秒数（熔断冷却或空返回负缓存）；无冷却返回 0。

        空返回负缓存是所有源共用的闸门；若负缓存到期后已有未处于熔断冷却的源可回源，
        只需等负缓存剩余时间（不必陪其他仍在熔断的源等）；只有届时所有源仍在熔断冷却，
        才取最近熔断剩余与负缓存剩余的较大值。单源场景与取 max 完全等价。
        """
        now = time.monotonic()
        with self._lock:
            empty_rem = max(0.0, self._empty_at + _EMPTY_REFILL_COOLDOWN_SEC - now)
            future = now + empty_rem
            if any(self._source_dead_until.get(u, 0.0) <= future for u in self._apis):
                return empty_rem
            breaker_vals = [
                until - now for until in self._source_dead_until.values() if until > now
            ]
            breaker_rem = min(breaker_vals) if breaker_vals else 0.0
            return max(breaker_rem, empty_rem)

    def _remaining_locked(self, proxy: str) -> float:
        adopted = self._adopted_at.get(proxy)
        if adopted is None:
            return 0.0
        return (
            adopted + self._settings.ttl_sec - self._settings.safety_margin_sec - time.monotonic()
        )

    def _maybe_renew(self, need: float = 0.0) -> None:
        """在池 IP 即将满足不了 ``need`` 秒租期需求时起一个后台线程续期（单飞）。

        续期不占用业务线程：新批次就绪前旧 IP 照常发放，失败也只是不换血——
        已经证明有产出的旧 IP 比"退化到没 IP"更值钱。
        """
        now = time.monotonic()
        with self._lock:
            if (
                self._closed
                or self._renewing
                or now < self._renew_after
                or not (self._renew_due_locked(now, need) or self._expand_due_locked())
            ):
                return
            self._renew_after = now + self._RENEW_RETRY_SEC
            worker = threading.Thread(
                target=self._renew_worker, args=(need,), name="proxy-renew", daemon=True
            )
            worker.start()  # 启动失败时不置位，避免 _renewing 永久卡住
            self._renewing = True
            self._renew_thread = worker

    def close(self) -> None:
        with self._lock:
            self._closed = True
            worker = self._renew_thread
        if worker is not None:
            worker.join()

    def _renew_due_locked(self, now: float, need: float = 0.0) -> bool:
        """在池 IP 是否都已进入续期窗口（调用方持 ``_lock``）。

        窗口按"剩余租期 <= 请求的准入需求 + 回源提前量"计：准入要求剩余租期大于
        ``need``，若只在硬到期前才续期，IP 在不满足准入之后、续期之前这段时间
        对业务不可用，所有 worker 都会退回阻塞式回源。
        """
        capacity = self._settings.ttl_sec - self._settings.safety_margin_sec
        if capacity <= self._RENEW_LEAD_SEC:
            return False  # TTL 太短，提前量覆盖不了回源成本：退回阻塞式换血，避免连环续期
        threshold = need + self._RENEW_LEAD_SEC
        if threshold > capacity * 0.75:
            threshold = self._RENEW_LEAD_SEC  # 租期相对需求太短：提前续期等于刚买就再买
        pool = [
            entry
            for entry in ([self._current] if self._current else []) + self._standby
            if self._is_live(entry)
        ]
        return bool(pool) and all(self._remaining_locked(entry) <= threshold for entry in pool)

    def _renew_worker(self, need: float = 0.0) -> None:
        try:
            with self._refill_lock:
                # double-check：排队等锁期间可能已有别的线程完成续期
                if self._renew_due(need):
                    proxy = self._refill()
                    # 成功=已换血；失败=继续用旧批次到硬到期（不阻塞业务线程）
                    log.info("代理池后台续期：%s", "成功" if proxy else "失败，沿用旧批次")
                    if proxy is None:
                        # 续期窗口变长后，失败重试要相应放慢，避免窗口内每秒打一次代理 API
                        with self._lock:
                            self._renew_after = max(
                                self._renew_after, time.monotonic() + self._RENEW_LEAD_SEC
                            )
                elif self._expand_due():
                    self._adopt_from_reserve(1)
        except Exception as exc:
            log.warning("代理池后台续期异常: %s", exc)
            with self._lock:
                self._renew_after = max(self._renew_after, time.monotonic() + self._RENEW_RETRY_SEC)
        finally:
            with self._lock:
                self._renewing = False

    def _expand_due_locked(self) -> bool:
        """在池 IP 都已挤满且还有预留可探（调用方持 ``_lock``）。"""
        if not self._reserve:
            return False
        pool = [
            entry
            for entry in ([self._current] if self._current else []) + self._standby
            if self._is_live(entry)
        ]
        return bool(pool) and all(
            self._in_flight.get(entry, 0) > self._SPILL_IN_FLIGHT for entry in pool
        )

    def _expand_due(self) -> bool:
        with self._lock:
            return self._expand_due_locked()

    def _renew_due(self, need: float = 0.0) -> bool:
        with self._lock:
            return self._renew_due_locked(time.monotonic(), need)

    def available(self) -> int:
        """当前可分发（未到硬到期）的 IP 数。

        供上层按"每出口 N 个并发"收敛：实测把并发压到与出口数 1:1 会砍掉一半吞吐
        却降不下失败率，因此收敛只用来避免少数出口被打爆，不追求 1:1 对齐。
        """
        with self._lock:
            pool = ([self._current] if self._current else []) + self._standby
            return sum(1 for ip in pool if self._is_live(ip))

    def _take_live(self, min_lifetime: float = 0.0) -> str | None:
        """快速路径：在存活 IP 中选在飞请求数最少的分发，无可用返回 None。

        最少在飞优先（并列保序）：多 worker 并发不挤同一个 IP，
        单 IP 并发压平，降低上游限频概率；单个坏 IP 也只影响一个 worker。
        """
        with self._lock:
            if not self._is_live(self._current):
                self._current = None  # current 过期：同批 standby 一并过期
            self._standby = [p for p in self._standby if self._is_live(p)]
            pool_ips = ([self._current] if self._current else []) + self._standby
            live_enough = [
                entry
                for entry in pool_ips
                if self._remaining_locked(entry) > self.lifetime_requirement(min_lifetime)
            ]
            if len(live_enough) != len(pool_ips):
                self._stats["lifetime_filtered"] += 1
            if not live_enough:
                return None
            # 质量优先于纯在飞均衡：有未恢复软失败（读超时）记录的 IP 让位给健康 IP，
            # 避免刚超时的 IP 在飞归零后立刻又被平均分发选中；同质量内仍按最少在飞分发
            pick = min(
                live_enough,
                key=lambda entry: (self._strikes.get(entry, 0), self._in_flight.get(entry, 0)),
            )
            self._current = pick
            self._standby = [p for p in pool_ips if p != pick]
            self._in_flight[pick] = self._in_flight.get(pick, 0) + 1
            self._remember(self._ips_served, pick)
            self._remember(self._ips_touched, pick)
            return pick

    def release(self, proxy: str | None) -> None:
        """归还取用（与 acquire/refill 发出配对）：在飞计数减一，归零清除。"""
        if proxy is None:
            return
        with self._lock:
            count = self._in_flight.get(proxy, 0) - 1
            if count <= 0:
                # 不在这里 pop _adopted_at：被挤出池的在飞 IP 归零时仍保留原租期，
                # 防止源在其原租期内重复交付时被当成新 IP 重置租期；下次 _adopt 重建时统一清理。
                self._in_flight.pop(proxy, None)
            else:
                self._in_flight[proxy] = count

    def report_failure(self, proxy: str | None, hard: bool = True) -> None:
        """上报失败：``hard`` 立即淘汰；软失败（读超时）累计到阈值才淘汰。

        软失败第一次不把 IP 移出池子，也不动在飞计数——留给同 IP 重试行消化。
        这样"出口坏了"（连接失败）与"这一页慢了"（读超时）不再按同一力度惩罚，
        避免一次抖动就黑掉一个好 IP 一个 TTL、再回源买一批新 IP。
        """
        with self._lock:
            if proxy is None:
                return
            if not hard:
                strikes = self._strikes.get(proxy, 0) + 1
                self._strikes[proxy] = strikes
                self._stats["soft_failures"] += 1
                if strikes < self._SOFT_FAIL_LIMIT:
                    return
            if proxy == self._current:
                self._current = None
            self._standby = [p for p in self._standby if p != proxy]
            # 不动 _in_flight：同一 IP 可能还有别的 worker 在飞，整条 pop 会让计数
            # 凭空归零（该 IP 复采后分发把它当空闲，新请求全压上去）；
            # 本次占用由调用方 finally 里的 release 归还，那里才是唯一的减员点
            self._failed_at[proxy] = time.monotonic()
            self._strikes.pop(proxy, None)
            self._adopted_at.pop(proxy, None)
            self._stats["ip_failures"] += 1

    def report_success(self, proxy: str | None) -> None:
        """上报一次业务成功：计入"有产出"，并清空软失败计数（抖动已恢复）。"""
        if proxy is None:
            return
        with self._lock:
            self._remember(self._ips_productive, proxy)
            self._strikes.pop(proxy, None)

    def hold(self, proxy: str | None, min_lifetime: float = 0.0) -> bool:
        """软失败后继续占用同一 IP 重试（在飞计数 +1）；该 IP 已不可用返回 False。

        复用同一出口能省掉一次 TCP/TLS 握手（实测代理页均 0.87s 中握手占大头），
        也让"同 IP 重试一次"不必先归还再重新分发到别的出口。
        """
        if proxy is None:
            return False
        with self._lock:
            if self._closed:
                return False
            pool = ([self._current] if self._current else []) + self._standby
            if proxy not in pool or not self._is_live(proxy):
                return False
            if self._remaining_locked(proxy) <= self.lifetime_requirement(min_lifetime):
                self._stats["lifetime_hold_rejected"] += 1
                return False
            self._in_flight[proxy] = self._in_flight.get(proxy, 0) + 1
            self._remember(self._ips_served, proxy)
            self._remember(self._ips_touched, proxy)
            return True

    def _remember(self, history: set[str], proxy: str) -> None:
        if len(history) < self._HISTORY_LIMIT:
            history.add(proxy)
        elif proxy not in history:
            self._history_truncated = True

    def stats(self) -> dict[str, Any]:
        """健康、交付与业务利用率快照。"""
        with self._lock:
            out: dict[str, Any] = dict(self._stats)
            out["ips_unique"] = len(self._ips_unique)
            out["ips_served"] = len(self._ips_served)
            out["ips_productive"] = len(self._ips_productive)
            out["ips_touched"] = len(self._ips_touched)
            out["history_truncated"] = self._history_truncated
            out["source_stats"] = {k: dict(v) for k, v in self._source_stats.items()}
            # 哪些源参与预筛：未预筛的源"淘汰率恒为 0"是构造出来的，不能与预筛源比质量
            out["prefiltered"] = (
                [
                    self._source_labels[url]
                    for i, url in enumerate(self._apis)
                    if i < self._settings.prefilter_sources
                ]
                if self._prober is not None
                else []
            )
        return out

    def _has_qualifying_locked(self, min_lifetime: float) -> bool:
        """在池 IP 是否有满足本次租期准入的（调用方持 ``_lock``）。"""
        req = self.lifetime_requirement(min_lifetime)
        pool = ([self._current] if self._current else []) + self._standby
        return any(self._is_live(entry) and self._remaining_locked(entry) > req for entry in pool)

    def _is_live(self, proxy: str | None) -> bool:
        """按该 IP 自己的采纳时刻判断是否过期（调用方持 ``_lock``）。"""
        if not proxy:
            return False
        adopted = self._adopted_at.get(proxy)
        if adopted is None:
            return False
        expire_at = adopted + self._settings.ttl_sec - self._settings.safety_margin_sec
        return time.monotonic() < expire_at

    def _fetch_batch(self) -> tuple[list[str], str | None]:
        """按源顺序回源取一批 IP：主源空返回/异常降 60s、慢但有交付短降 15s → 窗口内优先用备用。

        单源配置行为与旧版一致；降级窗口内跳过主源。若降级跳过主源后其余候选源也无交付，
        立即解除主源降级并回探一次主源（不绕过主源熔断，也不重复再戳备用源）。
        回源调用计数、耗时与交付量在此累计（多源重试的时间全部计入 refill_sec）。
        返回值第二项是该批的源，供分源账本归因预筛淘汰与进池数。
        """
        if self._closed:
            return [], None
        primary = self._apis[0] if self._apis else ""
        retried_primary = False
        while True:
            now = time.monotonic()
            # 单源配置必须忽略降级窗口，否则窗口内 urls 为空、整段时间一个 IP 都拿不到
            primary_off = self._has_backup and now < self._primary_off_until
            with self._lock:
                urls: list[str] = []
                for url in self._apis:
                    if primary_off and url == primary:
                        continue
                    if url in self._source_dead_until:
                        if now < self._source_dead_until[url]:
                            continue
                        # 冷却到期：恢复该源，并给它一次全新的连败计数
                        self._source_dead_until.pop(url, None)
                        self._dead_streak.pop(url, None)
                    urls.append(url)
            if retried_primary:
                urls = [u for u in urls if u == primary]
            for url in urls:
                budget.remaining()
                min_gap = self._settings.fetch_min_interval_sec
                if min_gap > 0:
                    since_last = time.monotonic() - self._last_fetch_at.get(url, -float("inf"))
                    if since_last < min_gap:
                        time.sleep(min_gap - since_last)
                t0 = time.monotonic()
                self._last_fetch_at[url] = t0
                lines = fetch_proxies(self._settings, self._session, url)
                ips = list(dict.fromkeys(lines))[: self._settings.num]
                elapsed = time.monotonic() - t0
                with self._lock:
                    self._stats["fetch_calls"] += 1
                    self._stats["refill_sec"] += elapsed
                    self._record_purchase(url, lines)
                if ips:
                    self._batch_started_at = t0
                    if (
                        url == primary
                        and not primary_off
                        and self._has_backup
                        and elapsed > self._PRIMARY_SLOW_SEC
                    ):
                        with self._lock:
                            self._primary_off_until = (
                                time.monotonic() + self._PRIMARY_SLOW_DELIVER_FAILOVER_SEC
                            )
                        log.warning(
                            "主源回源 %.1fs 超过 %.0fs（慢响应但已交付），短降级备用源 %.0fs",
                            elapsed,
                            self._PRIMARY_SLOW_SEC,
                            self._PRIMARY_SLOW_DELIVER_FAILOVER_SEC,
                        )
                    return ips, url
                if url == primary and not primary_off and self._has_backup:
                    with self._lock:
                        self._primary_off_until = time.monotonic() + self._PRIMARY_FAILOVER_SEC
                    log.warning("主源回源空返回/异常，降级备用源 %.0fs", self._PRIMARY_FAILOVER_SEC)
            # 主源因降级窗口被跳过、但其余源无交付（空返回或均在熔断）：解除降级回探一次主源
            if not retried_primary and primary_off:
                with self._lock:
                    now_end = time.monotonic()
                    primary_in_breaker = (
                        primary in self._source_dead_until
                        and now_end < self._source_dead_until.get(primary, 0.0)
                    )
                    if not primary_in_breaker and now_end < self._primary_off_until:
                        self._primary_off_until = -float("inf")
                        retried_primary = True
                        log.info("降级窗口内其余源无交付，解除主源降级并回探一次主源")
                        continue
            log.debug("本轮回源候选源均无交付或处于冷却期，本轮不回源")
            return [], None

    def _record_purchase(self, url: str, lines: list[str]) -> None:
        """记录解析交付数（调用方持状态锁），不代表首次使用或实际扣费。"""
        self._stats["ips_returned"] += len(lines)
        for proxy in lines:
            self._remember(self._ips_unique, proxy)
        label = self._source_labels.get(url)
        if label is not None:
            stat = self._source_stats[label]
            stat["calls"] += 1
            stat["returned"] += len(lines)

    def _refill(self, min_lifetime: float = 0.0) -> str | None:
        """回源拉取，跳过近期失败 IP（最多重拉 3 次避免死循环）。

        ``min_lifetime`` 为本次请求的租期准入需求（默认 0 不改变后台续期口径）。
        调用方已持 ``_refill_lock``；网络请求在 ``_lock`` 外发起，
        回源慢/超时时不阻塞其他线程的状态读写与失败上报。

        回源与预筛脱离调用方预算、按自身固定超时执行：黑名单、熔断、降级窗口都是
        全池共享状态，不能由某个快到期的调用方用被压短的超时来写。调用方预算只决定
        "是否再开下一轮"——已开始的一轮跑完并照常入池，超期由调用方自己的下一次
        预算检查抛出。
        """
        caller_deadline = budget.deadline()
        with budget.detached():
            return self._refill_rounds(caller_deadline, min_lifetime)

    def _refill_rounds(
        self, caller_deadline: float | None, min_lifetime: float = 0.0
    ) -> str | None:
        with self._lock:
            if self._closed:
                return None
        # 先用预留：同批里还没探测过的 IP，不必再打一次代理源；
        # 预留探活若未产出满足本次租期准入的 IP，继续回源新批而不是提前返回
        proxy = self._adopt_from_reserve()
        if proxy is not None:
            with self._lock:
                if self._has_qualifying_locked(min_lifetime):
                    return proxy
        with self._lock:
            if time.monotonic() < self._refill_blocked_until:
                self._stats["lifetime_refill_suppressed"] += 1
                return None
            # 负缓存：上一轮回源刚拿到空返回，短时间内直接放弃，避免连环打 API
            if time.monotonic() - self._empty_at < _EMPTY_REFILL_COOLDOWN_SEC:
                return None
            self._purge_failures()
        fetched: list[str] = []
        source: str | None = None
        for round_no in range(3):
            if round_no and caller_deadline is not None and time.monotonic() >= caller_deadline:
                return None  # 调用方已超期：不再替它开新一轮，也不记空返回负缓存
            fetched, source = self._fetch_batch()
            if not fetched:
                with self._lock:
                    now = time.monotonic()
                    # 熔断跳过回源不算"源空返回"：不写 _empty_at 负缓存，避免冷却刚结束
                    # 后的第一次重试又被 1s 负缓存拦下而白耗一轮重试（降级中的主源本就被跳过）
                    primary_off = self._has_backup and now < self._primary_off_until
                    active = [u for u in self._apis if not (primary_off and u == self._apis[0])]
                    breaker_only = bool(active) and all(
                        now < self._source_dead_until.get(u, 0.0) for u in active
                    )
                    if not breaker_only:
                        self._empty_at = now
                        self._stats["fetch_empty"] += 1
                return None
            with self._lock:
                blacklist = set(self._failed_at)
                degraded = time.monotonic() < self._prefilter_degraded_until
            fresh = [ip for ip in fetched if ip not in blacklist]
            pre_sec = 0.0
            if fresh:
                with self._lock:
                    req_lt = self.lifetime_requirement(min_lifetime)
                    known = [entry for entry in fresh if self._is_live(entry)]
                    qualifying_known = [
                        entry for entry in known if self._remaining_locked(entry) > req_lt
                    ]
                if len(known) == len(fresh):
                    # 重复交付：源在这些 IP 到期前多半还给同一批，再回源只是重复采购。
                    # 抑制到其中最早的到期时刻；旧 IP 仍可服务租期需求更短的请求
                    with self._lock:
                        expiries = [
                            time.monotonic() + self._remaining_locked(entry)
                            for entry in known
                            if self._is_live(entry)
                        ]
                        if expiries:
                            self._refill_blocked_until = max(
                                self._refill_blocked_until, min(expiries)
                            )
                    self._reset_dead_streak(source)
                    return self._adopt(fresh, source)
                if not self._prefilter_enabled(source):
                    self._reset_dead_streak(source)
                    return self._adopt(fresh, source)
                if degraded and not self._lenient:
                    # adopt 模式：降级窗口内不探测，直接进池由业务自然淘汰。
                    # 未探测的放行没有质量结论，按"交付成功"中断连败——否则死/活交替
                    # 的源会每两轮被熔断，而 adopt 本来就靠业务侧兜底，不需要这层保护。
                    # 单独计数：这是"未验证就放行"的暴露面，评估降级策略时必须能看到
                    with self._lock:
                        self._stats["degraded_adopted"] += len(fresh)
                    self._reset_dead_streak(source)
                    return self._adopt(fresh, source)
                # lenient 模式在降级窗口内改用快筛，仍然过滤，只是判据更短
                # 已在池存活但未满足本次租期的 known 不重复探测，也不计入本次需求的已够数
                rest = [entry for entry in fresh if entry not in known]
                need = (
                    None
                    if self._prefilter_target is None
                    else self._prefilter_target - len(qualifying_known)
                )
                t_pre = time.monotonic()
                probed, unprobed = self._prefilter(rest, source, lenient=degraded, need=need)
                pre_sec = time.monotonic() - t_pre
                alive = qualifying_known + probed
                if alive:
                    with self._lock:
                        self._stats["prefilter_skipped"] += len(unprobed)
                        self._reserve = unprobed
                        self._reserve_started = self._batch_started_at
                        self._reserve_source = source
                    self._reset_dead_streak(source)
                    return self._adopt(alive, source)
            # 本批不可用（整批黑名单/筛死）：计入连败，短退避后再拉下一轮。
            # 源能交付 IP 只是被筛死，熔断用短冷却（8s）而非源故障的 60s，减少误伤恢复窗口
            if self._has_backup and source == self._apis[0] and pre_sec >= self._PRIMARY_SLOW_SEC:
                # 主源“慢死”：短页预算内攒不够 2 连败熔断，不设降级会让每次重试/补漏都先撞主源死批
                with self._lock:
                    self._primary_off_until = time.monotonic() + _PREFILTER_SLOW_FAILOVER_SEC
            self._note_dead_batch(source, _PREFILTER_DEAD_COOLDOWN_SEC)
            if round_no < 2:
                budget.pause(_REFILL_ROUND_BACKOFF_SEC)
        with self._lock:
            self._empty_at = time.monotonic()
            self._stats["fetch_empty"] += 1
        return None

    def _adopt_from_reserve(self, count: int | None = None) -> str | None:
        """从预留里探测并补进池（调用方持 ``_refill_lock``）；探到 ``count`` 个活的即停。

        预留只在批次租期的前半段有效：再晚探到的 IP 剩余租期已不满足准入，白付一次计费。
        预留探完全死不算"整批不可用"——该批已经交付过活 IP，不触发降级窗口与熔断。
        """
        if self._prober is None or self._prefilter_target is None:
            return None
        with self._lock:
            now = time.monotonic()
            capacity = self._settings.ttl_sec - self._settings.safety_margin_sec
            if now >= self._reserve_started + capacity / 2:
                self._reserve = []
            candidates = [
                ip for ip in self._reserve if ip not in self._failed_at and not self._is_live(ip)
            ]
            self._reserve = []
            source, started = self._reserve_source, self._reserve_started
            degraded = now < self._prefilter_degraded_until
        if not candidates:
            return None
        alive, rest = self._prefilter(
            candidates,
            source,
            lenient=degraded,
            need=count or self._prefilter_target,
            remnant=True,
        )
        with self._lock:
            self._reserve = rest
            self._stats["reserve_adopted"] += len(alive)
        if not alive:
            return None
        self._batch_started_at = started
        return self._adopt(alive, source)

    def _note_dead_batch(
        self, source: str | None, cooldown_sec: float = _SOURCE_DEAD_COOLDOWN_SEC
    ) -> None:
        """记一轮"整批不可用"；连续到阈值即熔断该源，冷却期内不再回源。

        全死窗口里每一轮回源都是纯支出：实测一次运行可买 45 个 IP 只换来 2 个有产出，
        还把单飞锁占住 34s。熔断把"继续买"换成"停手冷却"，让代价从 O(轮数) 收敛到 O(阈值)。
        """
        if source is None:
            return
        now = time.monotonic()
        with self._lock:
            streak = self._dead_streak.get(source, 0) + 1
            self._dead_streak[source] = streak
            if streak < self._ALL_DEAD_LIMIT:
                return
            self._source_dead_until[source] = now + cooldown_sec
            self._dead_streak.pop(source, None)
            self._stats["source_breaker_trips"] += 1
        log.warning(
            "源连续 %d 批全死，熔断 %.0fs",
            self._ALL_DEAD_LIMIT,
            cooldown_sec,
        )

    def _reset_dead_streak(self, source: str | None) -> None:
        """该源产出了可用 IP：连败计数清零。"""
        if source is None:
            return
        with self._lock:
            self._dead_streak.pop(source, None)

    def _prefilter_enabled(self, source: str | None) -> bool:
        """该源是否参与预筛：``prefilter_sources`` 限定前 N 个源（书写顺序）。"""
        if self._prober is None:
            return False
        return self._source_index.get(source or "", 0) < self._settings.prefilter_sources

    def _prefilter(
        self,
        ips: list[str],
        source: str | None = None,
        lenient: bool = False,
        need: int | None = None,
        remnant: bool = False,
    ) -> tuple[list[str], list[str]]:
        """回源预筛：探测批次 IP，判死的记黑名单不进池；返回 ``(探活通过, 未探测)``。

        ``need`` 为还需要的活 IP 数：按"还差几个就并发探几个"分波探测，够数即停，
        剩余 IP 不探测（不产生计费）原样返回；``None`` 表示整批全探。无 prober 时
        全部按通过返回。

        判死即等同一次失败上报（黑名单 TTL 内不再取用）。整批全死时进入降级窗口：
        ``adopt`` 模式窗口内完全不探测，``lenient`` 模式窗口内改用快筛继续过滤——
        后者用 1.5s 左右的读预算仍能卡住"连上但不响应"的 hang，而放行这类 IP
        的代价是业务侧两次超时（≈3.5s），远高于一次快筛（≈1.5s）。
        ``source`` 只用于分源账本：淘汰率是判断"哪个源的 IP 更值钱"的直接依据。
        """
        use_fallback = lenient and self._fallback_prober is not None
        prober = self._fallback_prober if use_fallback else self._prober
        if prober is None:
            return ips, []
        if need is not None and need <= 0:
            return [], ips

        def probe(proxy: str) -> bool | None:
            budget.remaining()
            try:
                return prober(proxy)
            except ProxyUnavailableError:
                return None

        t0 = time.monotonic()
        pending = list(ips)
        alive: list[str] = []
        dead: list[str] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=self._PREFILTER_WORKERS) as ex:
            while pending and (need is None or len(alive) < need):
                with self._lock:
                    if self._closed:
                        break  # 关闭后不再发起新波探测，避免关闭后继续触碰计费 IP
                size = len(pending) if need is None else need - len(alive)
                wave, pending = pending[:size], pending[size:]
                with self._lock:
                    for ip in wave:
                        self._remember(self._ips_touched, ip)
                futures = [ex.submit(copy_context().run, probe, ip) for ip in wave]
                for ip, future in zip(wave, futures, strict=True):
                    ok = future.result()
                    if ok:
                        alive.append(ip)
                    elif ok is False:
                        dead.append(ip)
        budget.remaining()
        probed = len(ips) - len(pending)
        if dead:
            now = time.monotonic()
            with self._lock:
                for ip in dead:
                    self._failed_at[ip] = now
                self._stats["prefilter_rejected"] += len(dead)
                if lenient:
                    self._stats["prefilter_lenient_rejected"] += len(dead)
                label = self._source_labels.get(source) if source else None
                if label is not None:
                    self._source_stats[label]["rejected"] += len(dead)
                if not alive and not remnant:
                    # 整批全死：进入降级窗口，窗口长度按处置方式区分
                    window = (
                        self._PREFILTER_LENIENT_WINDOW_SEC
                        if self._lenient
                        else self._PREFILTER_OFF_WINDOW_SEC
                    )
                    self._prefilter_degraded_until = now + window
                    self._stats["degraded_events"] += 1
                    log.info(
                        "预筛整批全死，%s %.0fs",
                        "降级为快筛" if self._lenient else "暂停预筛由业务请求自然淘汰",
                        window,
                    )
            log.info(
                "预筛%s淘汰 %d/%d 个死 IP（本批存活 %d）",
                "(快筛)" if lenient else "",
                len(dead),
                probed,
                len(alive),
            )
        with self._lock:
            self._stats["prefilter_sec"] += time.monotonic() - t0
        return alive, pending

    def _adopt(self, ips: list[str], source: str | None = None) -> str | None:
        """安装批次；有效期从采购开始计，业务领取另行计入占用。"""
        with self._lock:
            if self._closed:
                return None
            if time.monotonic() >= (
                self._batch_started_at + self._settings.ttl_sec - self._settings.safety_margin_sec
            ):
                return None
            ips = [ip for ip in ips if ip not in self._failed_at]
            if not ips:
                return None
            if all(self._is_live(entry) for entry in ips):
                remaining = min(self._remaining_locked(entry) for entry in ips)
                if remaining <= self._RENEW_LEAD_SEC:
                    self._refill_blocked_until = max(
                        self._refill_blocked_until, time.monotonic() + remaining
                    )
            old_pool = ([self._current] if self._current else []) + self._standby
            retained = [entry for entry in old_pool if entry not in ips and self._is_live(entry)]
            installed = (ips + retained)[: self._settings.num * 2]
            adopted_at = {
                ip: self._adopted_at[ip] if self._is_live(ip) else self._batch_started_at
                for ip in installed
            }
            adopted_at.update(
                {
                    entry: value
                    for entry, value in self._adopted_at.items()
                    if entry not in adopted_at and self._in_flight.get(entry, 0)
                }
            )
            self._current = installed[0]
            self._standby = installed[1:]
            self._adopted_at = adopted_at
            self._stats["ips_adopted"] += len(ips)
            label = self._source_labels.get(source) if source else None
            if label is not None:
                self._source_stats[label]["adopted"] += len(ips)
        return ips[0]

    def _purge_failures(self) -> None:
        """清除过期失败记录：超过一个 TTL 的 IP 视为可重新尝试（调用方持锁）。"""
        cutoff = time.monotonic() - self._settings.ttl_sec
        self._failed_at = {ip: t for ip, t in self._failed_at.items() if t > cutoff}
        self._strikes = {
            ip: count
            for ip, count in self._strikes.items()
            if self._is_live(ip) or self._in_flight.get(ip, 0)
        }


@dataclass
class HostState:
    """单个上游 host 的代理路由状态机。"""

    host: str
    mode: Literal["direct", "proxy", "probe"] = "direct"
    direct_fails: int = 0
    proxy_successes: int = 0
    proxy_since: float = 0.0
    probe_in_flight: bool = False  # probe 态下是否已放行一个直连探测请求
    generation: int = 0


class ProxyRouter:
    """按 host 维度的智能代理路由。

    - ``never``：全程直连；
    - ``always``：全程代理（等价旧行为）；
    - ``auto``：默认直连，某 host 连续失败达阈值后切代理，代理下稳定后周期探测回退直连。
    """

    def __init__(
        self,
        pool: ProxyPool,
        settings: ProxySettings,
        direct_ban: dict[str, float] | None = None,
    ) -> None:
        self._pool = pool
        self._settings = settings
        # 可选的跨客户端直连封禁记忆（host -> 截止 monotonic）：仅 auto 模式使用；
        # None 时完全独立，保持单实例隔离语义
        self._direct_ban = direct_ban
        self._hosts: dict[str, HostState] = {}
        self._lock = threading.Lock()  # 保护 host 状态机（并发请求共享路由）
        self._local = threading.local()
        self._stats = {"switches_to_proxy": 0, "probes_issued": 0, "probe_failures": 0}

    @property
    def enabled(self) -> bool:
        return self._pool.enabled

    @property
    def can_rotate(self) -> bool:
        """失败后是否有 IP 可换：代理开着、模式不是 never、且配置了代理源。"""
        return self._effective_mode() != "never" and self._pool.has_sources

    def available(self, host: str) -> int:
        """该 host 当前可用的代理数；直连态为 0（上层据此保持原并发）。

        必须按 host 判断：``auto`` 模式下 pool 里可能存着别的 host 换来的 IP，
        但对本 host 尚未切代理——按池子计数会把直连并发也压下去。
        """
        mode = self._effective_mode()
        if mode == "never":
            return 0
        if mode == "always":
            return self._pool.available()
        with self._lock:
            state = self._hosts.get(host)
            on_proxy = state is not None and state.mode in ("proxy", "probe")
        return self._pool.available() if on_proxy else 0

    def _effective_mode(self) -> ProxyMode:
        if not self._settings.enabled:
            return "never"
        return self._settings.mode

    def acquire(self, host: str, min_lifetime: float = 0.0) -> str | None:
        """取该 host 当前应使用的代理；None 表示直连。"""
        mode = self._effective_mode()
        if mode == "never":
            return None
        if mode == "always":
            proxy = self._pool.acquire(min_lifetime)
            if proxy is None:
                raise ProxyUnavailableError("代理池暂无可用出口")
            return proxy
        # auto：锁内只判定模式（瞬时），实际取代理（可能触发回源等待）在锁外。
        # probe 态只放行一个直连探测请求，其余并发请求继续走代理，避免并发探测抖动。
        with self._lock:
            state = self._hosts.setdefault(host, HostState(host))
            if state.mode == "direct":
                use_proxy = False
                if self._direct_ban is not None:
                    until = self._direct_ban.get(host, 0.0)
                    if until > time.monotonic():
                        use_proxy = True
                    else:
                        self._direct_ban.pop(host, None)
            elif state.mode == "proxy" or state.probe_in_flight:
                use_proxy = True
            else:
                state.probe_in_flight = True
                self._stats["probes_issued"] += 1
                use_proxy = False
            self._local.route = (host, state.generation, state.mode == "probe" and not use_proxy)
        if use_proxy:
            proxy = self._pool.acquire(min_lifetime)
            if proxy is not None:
                return proxy
            # 池空（回源空返回/负缓存窗口）：短暂等待回源产出后再取一次，
            # 不静默退化直连——切到代理意味着直连已被封，退化只会白烧重试预算
            budget.pause(_POOL_EMPTY_RETRY_SEC)
            proxy = self._pool.acquire(min_lifetime)
            if proxy is not None:
                return proxy
            if self._starved_probe(host):
                return None
            raise ProxyUnavailableError("代理池暂无可用出口")
        return None

    def _starved_probe(self, host: str) -> bool:
        """代理态拿不到出口且冷却期已过：放行一个直连探测（单飞）。

        常规探测由"代理成功数达标"触发；代理源失效/余额耗尽/熔断时成功数永远为 0，
        该 host 会永久卡在代理态，即使直连早已恢复。此处补上"饿死"时的回退入口：
        探测成功回直连，失败则重置冷却（``_switch_to_proxy``），不会连环直连。
        """
        with self._lock:
            state = self._hosts.get(host)
            if (
                state is None
                or state.mode != "proxy"
                or time.monotonic() - state.proxy_since < self._settings.cooldown_sec
            ):
                return False
            state.mode = "probe"
            state.generation += 1
            state.probe_in_flight = True
            self._stats["probes_issued"] += 1
            self._local.route = (host, state.generation, True)
            log.info("host %s 代理池无出口且冷却期已过，放行一次直连探测", host)
            return True

    def report_result(
        self,
        host: str,
        proxy: str | None,
        success: bool,
        banned: bool = False,
        soft: bool = False,
    ) -> None:
        """上报本次请求结果，驱动状态机。

        ``banned`` 表示确定封禁（403/429）；``soft`` 表示读超时这类"可能是慢页"
        的失败——出口先留在池里（首次不淘汰），由传输层同 IP 重试一次消化。
        """
        with self._lock:
            mode = self._effective_mode()
            if mode == "never":
                return
            if mode == "always":
                if success:
                    self._pool.report_success(proxy)
                elif proxy is not None:
                    self._report_pool_failure(proxy, soft)
                return
            # auto
            state = self._hosts.setdefault(host, HostState(host))
            route = getattr(self._local, "route", None)
            self._local.route = None
            if route is not None and route[0] == host:
                if route[1] != state.generation:
                    if proxy is not None:
                        if success:
                            self._pool.report_success(proxy)
                        else:
                            self._report_pool_failure(proxy, soft)
                    return
                if state.mode == "probe" and proxy is None and not route[2]:
                    return
            if state.mode == "direct":
                if proxy is None:
                    self._on_direct(state, success, banned, soft)
                elif success:
                    self._pool.report_success(proxy)
                else:
                    self._report_pool_failure(proxy, soft)
            elif state.mode == "proxy":
                self._on_proxy(state, proxy, success, soft)
            elif proxy is not None:
                # probe 态下在途代理请求的结果：按代理逻辑处理，
                # 不得冒充探测结果（探测一定走直连，proxy 为 None）
                self._on_proxy(state, proxy, success, soft)
            else:  # 探测请求归来，解除单飞并据结果切换
                state.probe_in_flight = False
                if not success:
                    self._stats["probe_failures"] += 1
                self._on_probe(state, success)

    def _report_pool_failure(self, proxy: str | None, soft: bool) -> None:
        """把失败交给池子：硬失败按原样上报，软失败走降档（首次不淘汰）。"""
        if soft:
            self._pool.report_failure(proxy, hard=False)
        else:
            self._pool.report_failure(proxy)

    def report_proxy_failure(self, proxy: str | None) -> None:
        """仅淘汰代理 IP，不改路由状态机。

        供应用层发现的坏 IP 使用（如代理节点返回旧快照）：请求本身"成功"，
        但该 IP 不该继续用，下次 acquire 换新 IP。
        """
        if proxy is not None:
            self._pool.report_failure(proxy)

    def abandon(self, host: str, proxy: str | None) -> None:
        """请求因非渠道异常中断、没有成败结论时的兜底：仅解除 probe 单飞。

        ``report_result`` 只覆盖成功与 ``ChannelError`` 路径；探测请求若抛出
        其他异常（如协议校验回调自身 bug），``probe_in_flight`` 会永久卡在
        True，该 host 再无自动回退直连的机会。此处不淘汰 IP、不累计失败
        （原因可能在本地）；探测无结论时保守退回代理态，冷却后重新探测。
        probe 态在途代理请求（``proxy`` 非空）不触碰单飞——单飞属于另一条
        尚未归来的直连探测请求。
        """
        with self._lock:
            if self._effective_mode() != "auto":
                return
            state = self._hosts.get(host)
            if state is None or state.mode != "probe" or proxy is not None:
                return
            route = getattr(self._local, "route", None)
            if route is not None and route[0] == host:
                self._local.route = None
            if route is None or route[0] != host or route[1] != state.generation or not route[2]:
                return
            state.probe_in_flight = False
            self._switch_to_proxy(state)

    def release(self, proxy: str | None) -> None:
        """归还取用的代理（配合 acquire 的在飞计数）；直连/never 为空操作。"""
        if proxy is not None:
            self._pool.release(proxy)

    def close(self) -> None:
        self._pool.close()

    def hold(self, proxy: str | None, min_lifetime: float = 0.0) -> bool:
        """软失败后继续占用同一出口重试（在飞计数 +1）；不可用返回 False。

        供传输层"同一 IP 重试一次"使用：省一次 TCP/TLS 握手，也避免重试被
        最少在飞分发到另一个出口、把本轮软失败当成无发生。
        """
        return self._pool.hold(proxy, min_lifetime)

    def lifetime_requirement(self, requested: float) -> float:
        return self._pool.lifetime_requirement(requested)

    def remaining_lifetime(self, proxy: str) -> float:
        return self._pool.remaining_lifetime(proxy)

    def cooldown_remaining(self) -> float:
        """代理池回源冷却剩余秒数（熔断或负缓存）；无冷却、池不支持或返回非数值时返回 0。"""
        getter = getattr(self._pool, "cooldown_remaining", None)
        value = getter() if callable(getter) else 0.0
        return float(value) if isinstance(value, (int, float)) else 0.0

    def _remember_direct_ban(self, host: str) -> None:
        """写入共享直连封禁短期记忆（有界 128 个 host）。"""
        if self._direct_ban is None:
            return
        if len(self._direct_ban) >= 128 and host not in self._direct_ban:
            oldest = next(iter(self._direct_ban), None)
            if oldest is not None:
                self._direct_ban.pop(oldest, None)
        self._direct_ban[host] = time.monotonic() + _DIRECT_BAN_TTL_SEC

    def _on_direct(self, state: HostState, success: bool, banned: bool, soft: bool = False) -> None:
        if success:
            state.direct_fails = 0
            if self._direct_ban is not None:
                self._direct_ban.pop(state.host, None)
            return
        if soft and not banned:
            # 直连读超时是慢页/带宽抖动（非 403/429 封禁、非连接失败），不应据此把 host
            # 切去代理白烧额度；与代理池读超时软失败容忍口径一致
            return
        state.direct_fails += 1
        if self.can_rotate and (banned or state.direct_fails >= self._settings.direct_fails):
            self._remember_direct_ban(state.host)
            self._switch_to_proxy(state)

    def _on_proxy(
        self, state: HostState, proxy: str | None, success: bool, soft: bool = False
    ) -> None:
        if proxy is None:
            return  # 代理池不可用退化直连，不改变状态
        if success:
            self._pool.report_success(proxy)
            state.proxy_successes += 1
            if self._should_probe(state) and state.mode != "probe":
                state.mode = "probe"
                state.generation += 1
        else:
            state.proxy_successes = 0
            self._report_pool_failure(proxy, soft)

    def _on_probe(self, state: HostState, success: bool) -> None:
        if success:
            state.mode = "direct"
            state.generation += 1
            state.direct_fails = 0
            state.proxy_successes = 0
            if self._direct_ban is not None:
                self._direct_ban.pop(state.host, None)
        else:
            self._switch_to_proxy(state)

    def _should_probe(self, state: HostState) -> bool:
        cooldown_passed = time.monotonic() - state.proxy_since >= self._settings.cooldown_sec
        return cooldown_passed and state.proxy_successes >= self._settings.proxy_successes

    def _switch_to_proxy(self, state: HostState) -> None:
        if state.mode != "proxy":
            log.info("host %s 切换到代理模式", state.host)
            self._stats["switches_to_proxy"] += 1
        state.mode = "proxy"
        state.generation += 1
        state.direct_fails = 0
        state.proxy_successes = 0
        state.probe_in_flight = False
        state.proxy_since = time.monotonic()

    def host_state(self, host: str) -> HostState | None:
        """测试/观测用：取某 host 当前状态。"""
        return self._hosts.get(host)

    def stats(self) -> dict[str, Any]:
        """只读健康指标：路由计数 + 各 host 状态 + 代理池指标。"""
        with self._lock:
            hosts = {
                h: {"mode": s.mode, "probe_in_flight": s.probe_in_flight}
                for h, s in self._hosts.items()
            }
            out: dict[str, Any] = dict(self._stats)
        out["hosts"] = hosts
        out["pool"] = self._pool.stats()
        return out
