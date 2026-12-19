"""接口文档骨架生成器单测。"""

from __future__ import annotations

import importlib.util
import json
from dataclasses import replace as dataclass_replace
from pathlib import Path
from types import ModuleType

import pytest

from em.application.catalog import interface_info
from em.channels.eastmoney.ashare_shareholders.shareholder_behavior.shareholder_behavior_em import (
    ActionInConcertRequest,
    parse_action_in_concert_page,
)
from em.domain.models import DataRecordPage

ROOT = Path(__file__).resolve().parents[2]
MODULE = (
    ROOT / "src/em/channels/eastmoney/ashare_shareholders/shareholder_data/shareholder_data_em.py"
)


def _load_tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "_gen_interface_doc", ROOT / "tools" / "gen_interface_doc.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tool = _load_tool()


def test_build_doc_contains_mechanical_sections() -> None:
    content = tool.build_doc(interface_info("shareholder_data_em"), MODULE)

    assert "## 目标地址" in content
    assert "https://data.eastmoney.com/gdhs/" in content
    assert "## 限量 / 参数规则" in content
    assert "## 输入参数 `ShareholderQuery`" in content
    assert "| `dataset` |" in content
    assert "## 输出参数" in content
    assert "| `fields` |" in content
    assert "## 接口示例（领域模型）" in content
    assert "TODO：填入真实响应片段。" not in content
    assert "某机构" not in content


def test_output_block_renders_container_and_item_tables() -> None:
    block = tool.render_output_block(interface_info("stock_trends_em"), unified=False)
    assert "`Trend` 字段：" in block
    assert any(line.startswith("| `code` | `str` | — | 证券代码 |") for line in block)
    assert any(line.startswith("| `time` | `str` | — |") for line in block)


def test_no_param_input_block_has_no_table() -> None:
    block = tool.render_input_block(interface_info("board_changes_em"))
    assert len(block) == 1 and "无参数" in block[0]


def test_dataframe_example_omits_query_import_when_unused() -> None:
    lines = tool.render_dataframe_example(interface_info("board_changes_em"))
    assert not any("from em.domain.queries" in line for line in lines)


def test_output_block_renders_source_annotations() -> None:
    block = tool.render_output_block(interface_info("block_trade_detail_em"), unified=False)
    assert any("证券代码（`SECURITY_CODE`）" in line for line in block)
    assert any("成交价（`DEAL_PRICE`）" in line for line in block)


def test_output_block_renders_scope_column() -> None:
    block = tool.render_output_block(interface_info("stock_limit_pool_em"), unified=False)
    assert "| 名称 | 类型 | 单位 | 适用股池 | 描述 |" in block
    assert any("`stat_days`" in line and "除跌停外" in line for line in block)


def test_compact_output_block_renders_three_column_page_table() -> None:
    block = tool.render_output_block(interface_info("billboard_detail_em"), unified=False)
    assert block[0] == "| 名称 | 类型 | 描述 |"
    assert "`BillboardEntry` 字段：" in block
    assert block[-1].startswith("| `change_after_10d` |")


def test_missing_provenance_is_rejected(tmp_path: Path) -> None:
    module = tmp_path / "missing.py"
    module.write_text('"""没有溯源头的模块。"""\n', encoding="utf-8")
    with pytest.raises(ValueError, match="缺少溯源四行头"):
        tool.build_doc(interface_info("shareholder_data_em"), module)


def test_write_refuses_existing_document(tmp_path: Path) -> None:
    output = tmp_path / "doc.md"
    output.write_text("已有内容", encoding="utf-8")
    with pytest.raises(FileExistsError, match="拒绝覆盖"):
        tool.write_doc(output, "新内容")


def test_cli_dry_run_does_not_write(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    output = tmp_path / "dry-run.md"
    code = tool.main(
        [
            "shareholder_data_em",
            "--module",
            str(MODULE),
            "--output",
            str(output),
        ]
    )
    assert code == 0
    assert not output.exists()
    assert "未写入" in capsys.readouterr().err


def test_cli_write_and_refuse_overwrite(tmp_path: Path) -> None:
    output = tmp_path / "draft.md"
    args = [
        "shareholder_data_em",
        "--module",
        str(MODULE),
        "--output",
        str(output),
        "--write",
    ]
    assert tool.main(args) == 0
    assert output.is_file()
    assert tool.main(args) == 1


def test_check_valid_doc_passes() -> None:
    doc = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    assert tool.check_doc(interface_info("shareholder_data_em"), MODULE, doc) == []


def test_check_registry_passes() -> None:
    assert tool.check_registry() == {name: [] for name in tool._DOC_REGISTRY}


def test_sync_field_table_is_idempotent() -> None:
    doc = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    text = doc.read_text(encoding="utf-8")
    count = next(
        dataset for dataset in tool.DATASETS["shareholder_data_em"] if dataset.name == "count"
    )
    assert tool.sync_field_table(text, count) == text


def test_sync_field_table_restores_stale_row() -> None:
    doc = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    text = doc.read_text(encoding="utf-8")
    count = next(
        dataset for dataset in tool.DATASETS["shareholder_data_em"] if dataset.name == "count"
    )
    stale = text.replace("| `HOLDER_NUM` | 户 | 股东户数 |", "| `HOLDER_NUM` | 户 | 旧描述 |")
    assert stale != text
    assert tool.sync_field_table(stale, count) == text


def test_check_detects_field_table_drift(tmp_path: Path) -> None:
    source = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    doc = tmp_path / "fields.md"
    doc.write_text(
        source.read_text(encoding="utf-8").replace(
            "| `HOLDER_NUM` | 户 | 股东户数 |", "| `HOLDER_NUM` | 户 | 旧描述 |"
        ),
        encoding="utf-8",
    )
    errors = tool.check_doc(interface_info("shareholder_data_em"), MODULE, doc)
    assert any("字段表与 DATASETS 不一致" in error for error in errors)


def test_check_detects_input_drift(tmp_path: Path) -> None:
    source = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    doc = tmp_path / "drift.md"
    doc.write_text(
        source.read_text(encoding="utf-8").replace("| `dataset` |", "| `unexpected` |"),
        encoding="utf-8",
    )
    errors = tool.check_doc(interface_info("shareholder_data_em"), MODULE, doc)
    assert any("输入参数" in error for error in errors)


@pytest.mark.parametrize("name", sorted(tool._DOC_REGISTRY))
def test_sync_doc_is_idempotent(name: str) -> None:
    module_relative, doc_relative = tool._DOC_REGISTRY[name]
    text = (ROOT / doc_relative).read_text(encoding="utf-8")
    info = interface_info(name)
    assert tool.sync_doc(text, info, tool.provenance(ROOT / module_relative, name)) == text


def test_sync_doc_restores_mechanical_sections() -> None:
    doc = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    text = doc.read_text(encoding="utf-8")
    info = interface_info("shareholder_data_em")
    stale = text.replace("- <https://data.eastmoney.com/gdfx/>\n", "").replace(
        "翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取",
        "旧的分页说明",
    )
    assert stale != text
    assert tool.sync_doc(stale, info, tool.provenance(MODULE)) == text


@pytest.mark.parametrize("name", sorted(tool._SAMPLE_SPECS))
def test_generate_sample_is_deterministic(name: str) -> None:
    domain, frame = tool._generate_sample(name)
    assert domain and frame
    assert (domain, frame) == tool._generate_sample(name)


def test_check_detects_data_sample_drift(tmp_path: Path) -> None:
    source = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    doc = tmp_path / "sample.md"
    doc.write_text(
        source.read_text(encoding="utf-8").replace("2026-09-30", "2020-01-01"),
        encoding="utf-8",
    )
    errors = tool.check_doc(interface_info("shareholder_data_em"), MODULE, doc)
    assert any("数据示例与 fixture 不一致" in error for error in errors)


def test_live_sample_is_captured_upstream_data() -> None:
    domain, frame = tool._generate_sample("stock_valuation_em")
    assert domain[:2] == ["历史估值", "total: 1869"]
    note = "\n".join(tool.render_sample_note("stock_valuation_em"))
    assert "东方财富" in note and "采集于" in note
    assert "captured_at=" not in "\n".join(domain + frame)
    assert "2026-12-04" in "\n".join(domain)
    assert "19.37" in "\n".join(frame)
    assert "TODO" not in "\n".join(domain + frame)


def test_live_sample_rejects_request_drift() -> None:
    fixture = json.loads((ROOT / "tests/fixtures/eastmoney/corporate_actions.json").read_text())
    fixture["valuation"]["request"]["params"]["filter"] = '(SECURITY_CODE="000001")'
    with pytest.raises(ValueError, match="查询条件与实际上游请求不一致"):
        tool._live_report_sample("stock_valuation_em", fixture, "valuation", 1)


def test_live_sample_rejects_response_tampering() -> None:
    fixture = json.loads((ROOT / "tests/fixtures/eastmoney/corporate_actions.json").read_text())
    fixture["valuation"]["response"]["result"]["data"][0]["CLOSE_PRICE"] = 1.0
    with pytest.raises(ValueError, match="响应哈希不匹配"):
        tool._live_report_sample("stock_valuation_em", fixture, "valuation", 1)


def test_check_detects_target_drift(tmp_path: Path) -> None:
    source = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    doc = tmp_path / "target.md"
    doc.write_text(
        source.read_text(encoding="utf-8").replace("- <https://data.eastmoney.com/gdfx/>\n", ""),
        encoding="utf-8",
    )
    errors = tool.check_doc(interface_info("shareholder_data_em"), MODULE, doc)
    assert any("目标地址" in error for error in errors)


def test_check_detects_output_table_drift(tmp_path: Path) -> None:
    source = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    doc = tmp_path / "output.md"
    doc.write_text(
        source.read_text(encoding="utf-8").replace(
            "翻完全部页的记录，保留上游排序；每项可用 as_dict() 读取",
            "旧的分页说明",
        ),
        encoding="utf-8",
    )
    errors = tool.check_doc(interface_info("shareholder_data_em"), MODULE, doc)
    assert any("输出参数表" in error for error in errors)


def test_check_detects_report_drift(tmp_path: Path) -> None:
    source = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    doc = tmp_path / "report.md"
    doc.write_text(
        source.read_text(encoding="utf-8").replace("RPT_DMSK_HOLDERS", "RPT_OLD_REPORT"),
        encoding="utf-8",
    )
    errors = tool.check_doc(interface_info("shareholder_data_em"), MODULE, doc)
    assert any("报表明细" in error for error in errors)


def test_check_detects_missing_paired_data_example(tmp_path: Path) -> None:
    module_relative, doc_relative = tool._DOC_REGISTRY["stock_info_em"]
    source = ROOT / doc_relative
    doc = tmp_path / "paired.md"
    doc.write_text(
        source.read_text(encoding="utf-8").replace("## 数据示例（DataFrame）", "## 其他示例"),
        encoding="utf-8",
    )
    errors = tool.check_doc(interface_info("stock_info_em"), ROOT / module_relative, doc)
    assert any("一一对应" in error for error in errors)


def test_check_detects_example_drift(tmp_path: Path) -> None:
    source = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    doc = tmp_path / "example.md"
    doc.write_text(
        source.read_text(encoding="utf-8").replace(
            "for item in page.items[:2]:", "for item in page.items[:3]:"
        ),
        encoding="utf-8",
    )
    errors = tool.check_doc(interface_info("shareholder_data_em"), MODULE, doc)
    assert any("领域模型示例" in error for error in errors)


def test_replay_sample_groups_every_registered_case() -> None:
    """多 dataset 的 replay 样例按中文标题分组，并保留各组的真实总数与前两条记录。"""
    domain, frame = tool._generate_sample("shareholder_data_em")
    count_title = tool._sample_title("shareholder_count")
    history_title = tool._sample_title("shareholder_count_history")
    assert domain[:2] == [count_title, "total: 5414"]
    assert domain.count(history_title) == 1
    assert "total: 136" in domain
    first = next(line for line in domain if line.startswith("{'code': '688981'"))
    assert "'name': '中芯国际'" in first and "'holder_count': 267691.0" in first
    history = next(line for line in domain if line.startswith("{'code': '002631'"))
    assert "'secucode': '002631.SZ'" in history and "'close_price': 8.69" in history
    assert frame.count(count_title) == 1 and frame.count(history_title) == 1
    assert any("002631.SZ" in line for line in frame) and not any("..." in line for line in frame)


@pytest.mark.parametrize("field", ["captured_at", "source", "capture_tool", "transport"])
def test_live_sample_rejects_missing_provenance(field: str) -> None:
    fixture = json.loads((ROOT / "tests/fixtures/eastmoney/corporate_actions.json").read_text())
    del fixture["_provenance"][field]
    with pytest.raises(ValueError, match="在线样例缺少"):
        tool._live_report_sample("stock_valuation_em", fixture, "valuation", 1)


def test_live_sample_rejects_reordered_positional_columns() -> None:
    fixture = json.loads((ROOT / "tests/fixtures/eastmoney/corporate_actions.json").read_text())
    rows = fixture["dividend_report"]["response"]["result"]["data"]
    rows[0] = dict(reversed(list(rows[0].items())))
    with pytest.raises(ValueError, match="响应哈希不匹配"):
        tool._live_report_sample("stock_dividend_em", fixture, "dividend_report", 1)


def test_build_doc_rejects_missing_sample(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delitem(tool._SAMPLE_SPECS, "shareholder_data_em")
    with pytest.raises(ValueError, match="缺少真实上游响应 fixture"):
        tool.build_doc(interface_info("shareholder_data_em"), MODULE)


def test_check_doc_rejects_missing_sample(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delitem(tool._SAMPLE_SPECS, "shareholder_data_em")
    doc = ROOT / "docs/interfaces/eastmoney/ashare_shareholders/shareholder_data_em.md"
    errors = tool.check_doc(interface_info("shareholder_data_em"), MODULE, doc)
    assert any("缺少有来源记录的固定数据样例 fixture" in error for error in errors)


@pytest.mark.parametrize(
    "name",
    [
        name
        for name, spec in tool._SAMPLE_SPECS.items()
        if spec[0] in {"live_report", "live_research", "live_fund_flow"}
    ],
)
def test_printed_examples_match_displayed_samples(
    name: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """读者粘贴简短调用后的完整默认输出必须与文档一致。"""
    from em.application import market_data

    kind, fixture, keys, _ = tool._SAMPLE_SPECS[name]
    data = json.loads((tool._FIXTURE_DIR / fixture).read_text())
    if name in tool._SERIES_LIVE_NAMES:
        sample = data[keys]
        query = getattr(tool.query_models, tool._LIVE_QUERY_TYPES[name])(**sample["query"])
        request = getattr(tool.registry, f"{name.removesuffix('_em')}_request")(query)
        if name == "stock_hsgt_sh_hk_spot_em":
            fltt = str(sample["request"]["params"].get("fltt", "1"))
            pages = {
                index + 1: tool.to_hk_stock_list_page(page["response"], fltt)
                for index, page in enumerate(sample["pages"])
            }

            class PagedSource:
                def __init__(self, _client):
                    pass

                def fetch_hk_stock_list(self, actual_request):
                    return pages[actual_request.page]

            monkeypatch.setattr(market_data, "_build_client", lambda _: object())
            monkeypatch.setattr(market_data.registry, "EastMoneySource", PagedSource)
        else:

            class FixtureClient:
                def get_text(
                    self, actual_url, actual_params, _headers, validator=None, *, read_timeout=None
                ):
                    assert actual_url == request.url()
                    assert actual_params == request.params()
                    body = json.dumps(sample["response"], ensure_ascii=False)
                    assert validator is None or validator(body)
                    return body

            monkeypatch.setattr(market_data, "_build_client", lambda _: FixtureClient())
        info = interface_info(name)
        domain, frame = tool._generate_sample(name)
        for code, expected in (
            (tool.render_domain_example(info), domain),
            (tool.render_dataframe_example(info), frame),
        ):
            exec("\n".join(code), {})
            actual = "\n".join(line.rstrip() for line in capsys.readouterr().out.splitlines())
            assert actual == "\n".join(expected)
        return
    if kind == "live_fund_flow":
        sample = tool._sample_case(data, keys, kind)
        expected_request = sample["request"]

        class FixtureClient:
            def get_text(self, url, params, _headers, validator=None, *, read_timeout=None):
                assert url == expected_request["url"]
                sent = {key: value for key, value in params.items() if key != "_"}
                expected = {
                    key: value for key, value in expected_request["params"].items() if key != "_"
                }
                assert sent == expected
                body = sample["response_text"]
                assert validator is None or validator(body)
                return body

        monkeypatch.setattr(market_data, "_build_client", lambda _: FixtureClient())
        info = interface_info(name)
        domain, frame = tool._generate_sample(name)
        for code, expected in (
            (tool.render_domain_example(info), domain),
            (tool.render_dataframe_example(info), frame),
        ):
            exec("\n".join(code), {})
            actual = "\n".join(line.rstrip() for line in capsys.readouterr().out.splitlines())
            assert actual == "\n".join(expected)
        return
    request_builder = getattr(tool.registry, f"{name.removesuffix('_em')}_request")
    cases = []
    for key in keys.split(","):
        sample = data[key]
        query_type = getattr(tool.query_models, tool._LIVE_QUERY_TYPES[name])
        request = request_builder(query_type(**sample["query"]))
        cases.append((request, sample))

    client = object()
    if name == "stock_cash_flow_statement_em":
        legacy = data["cashflow_quarterly"]

        class LegacyClient:
            def get_text(self, url, params, _headers, validator=None, *, read_timeout=None):
                if url.endswith("xjllbDateAjaxNew"):
                    return json.dumps(legacy["dates_response"], ensure_ascii=False)
                dates = set(params["dates"].split(","))
                rows = [
                    row for row in legacy["response"]["data"] if row["REPORT_DATE"][:10] in dates
                ]
                return json.dumps({"data": rows}, ensure_ascii=False)

        client = LegacyClient()
    monkeypatch.setattr(market_data, "_build_client", lambda _: client)

    if name == "stock_business_composition_em":
        sample = data["business_composition"]

        def replay_composition(actual_client, request):
            assert actual_client is client
            assert request.url() == sample["request"]["url"]
            assert request.params() == sample["request"]["params"]
            return tool.parse_business_composition_page(sample["response"])

        monkeypatch.setattr(market_data, "fetch_business_composition", replay_composition)
        info = interface_info(name)
        domain, frame = tool._generate_sample(name)
        for code, expected in (
            (tool.render_domain_example(info), domain),
            (tool.render_dataframe_example(info), frame),
        ):
            exec("\n".join(code), {})
            actual = "\n".join(line.rstrip() for line in capsys.readouterr().out.splitlines())
            assert actual == "\n".join(expected)
        return

    if kind == "live_research":
        from em.channels.eastmoney.ashare_research.stock_research_report.stock_research_report_em import (
            fetch_research_report_page,
        )

        def replay_forecast(actual_client, request):
            assert actual_client is client
            sample = data["profit_forecast"]
            assert request.url() == sample["request"]["url"]
            assert dataclass_replace(request, page_size=2).params() == sample["request"]["params"]
            chunk = tool.to_report_chunk(
                sample["response"], request.mapper, request.identity_columns
            )
            return DataRecordPage(request.result_fields, chunk.total, chunk.items)

        def replay_research(actual_client, request):
            assert actual_client is client
            sample = data["research_report"]

            class FixtureClient:
                def get_text(self, url, params, _headers, validator=None, *, read_timeout=None):
                    assert url == sample["request"]["url"]
                    assert params == sample["request"]["params"]
                    body = json.dumps(sample["response"], ensure_ascii=False)
                    assert validator is None or validator(body)
                    return body

            return fetch_research_report_page(
                FixtureClient(), dataclass_replace(request, page=1, page_size=2)
            )

        monkeypatch.setattr(market_data, "fetch_data_records", replay_forecast)
        monkeypatch.setattr(market_data, "fetch_profit_forecast_page", replay_forecast)
        monkeypatch.setattr(market_data, "fetch_research_reports", replay_research)
        monkeypatch.setattr(market_data, "fetch_research_report_page", replay_research)
        info = interface_info(name)
        domain, frame = tool._generate_sample(name)
        for code, expected in (
            (tool.render_domain_example(info), domain),
            (tool.render_dataframe_example(info), frame),
        ):
            exec("\n".join(code), {})
            actual = "\n".join(line.rstrip() for line in capsys.readouterr().out.splitlines())
            assert actual == "\n".join(expected)
        return

    def replay(actual_client, request):
        assert actual_client is client
        matches = [
            sample
            for expected, sample in cases
            if request.url() == expected.url()
            and request.params() == expected.params()
            and request.result_fields == expected.result_fields
            and request.latest_of == expected.latest_of
        ]
        assert len(matches) == 1, "公开入口生成的请求必须与该案例一致"
        sample = matches[0]
        if isinstance(request, tool.FundMarketRequest):
            first_request = dataclass_replace(request, page=1, page_size=2)
            first = tool.parse_fund_market_page(sample["response"], first_request)
            last_sample = sample["last_page"]
            last_request = dataclass_replace(first_request, page=first.pages)
            last = tool.parse_fund_market_page(last_sample["response"], last_request)
            total = (first.pages - 1) * first_request.page_size + len(last.items)
            assert total == sample["resolved_total"]
            return tool.DataRecordPage(request.result_fields, total, first.items)
        if isinstance(request, ActionInConcertRequest):
            chunk = parse_action_in_concert_page(sample["response"], request)
        else:
            chunk = tool.to_report_chunk(
                sample["response"], request.mapper, request.identity_columns
            )
        if isinstance(request, tool.ApplyMergeRequest) and request.primary_is_bj:
            merge = sample["merge"]
            secondary = dataclass_replace(request.secondary, page_size=2)
            assert merge["request"] == {"url": secondary.url(), "params": secondary.params()}
            secondary_chunk = tool.to_report_chunk(
                merge["response"], secondary.mapper, secondary.identity_columns
            )
            return tool.merge_apply_pages(
                tool.DataRecordPage(request.result_fields, chunk.total, chunk.items),
                tool.DataRecordPage(
                    secondary.result_fields, secondary_chunk.total, secondary_chunk.items
                ),
                primary_is_bj=True,
            )
        if request.result_fields:
            return tool.DataRecordPage(request.result_fields, chunk.total, chunk.items)
        return tool.ReportPage(chunk.total, chunk.items)

    # 只替换联网取数，公开入口、请求构造、正式映射与 DataFrame 转换均正常执行。
    monkeypatch.setattr(market_data, "fetch_data_records", replay)
    monkeypatch.setattr(market_data, "fetch_report", replay)
    info = interface_info(name)
    domain, frame = tool._generate_sample(name)
    for code, expected in (
        (tool.render_domain_example(info), domain),
        (tool.render_dataframe_example(info), frame),
    ):
        exec("\n".join(code), {})
        actual = "\n".join(line.rstrip() for line in capsys.readouterr().out.splitlines())
        assert actual == "\n".join(expected)


def test_check_rejects_metadata_in_displayed_output(tmp_path: Path) -> None:
    module, doc = tool._DOC_REGISTRY["stock_valuation_em"]
    text = (ROOT / doc).read_text()
    domain, _ = tool._generate_sample("stock_valuation_em")
    domain[0] = "query={} | " + domain[0]
    text = tool._replace_data_example(text, "领域模型", domain)
    target = tmp_path / "noisy.md"
    target.write_text(text)
    errors = tool.check_doc(interface_info("stock_valuation_em"), ROOT / module, target)
    assert any("含采集元数据或字段列表" in error for error in errors)


@pytest.mark.parametrize(
    "name",
    [
        name
        for name, spec in tool._SAMPLE_SPECS.items()
        if spec[0] in {"live_report", "live_research", "live_fund_flow"}
    ],
)
def test_new_examples_keep_native_complete_output(name: str) -> None:
    info = interface_info(name)
    code = "\n".join(tool.render_dataframe_example(info))
    assert "columns =" not in code
    assert "rename(" not in code
    assert "preview" not in code
    assert "option_context" not in code
    assert "import pandas" not in code
    domain_code = "\n".join(tool.render_domain_example(info))
    assert "pprint" not in domain_code
    if name in {
        "institution_research_em",
        "fund_holdings_em",
        "shareholder_behavior_em",
        "stock_issuance_em",
        "stock_company_event_em",
        "stock_goodwill_em",
        "stock_peer_comparison_em",
        "stock_account_em",
        "stock_comment_em",
    }:
        assert "for item in page.items:" in domain_code
        assert 'print(df.to_string(na_rep="None"))' in code
        assert "head(" not in code
        assert "line_width" not in code
    elif name == "index_fund_flow_em":
        assert "for item in page.items[-2:]" in domain_code
    else:
        assert "for item in page.items[:2]" in domain_code


def test_kline_reference_is_accepted_without_column_or_line_limits() -> None:
    domain, frame = tool._generate_sample("stock_kline_em")
    assert (
        len(
            tool.to_kline_dataframe(
                tool.to_kline_series(
                    json.loads((tool._FIXTURE_DIR / "kline_daily.json").read_text()), "day", "qfq"
                )
            ).columns
        )
        == 11
    )
    assert tool._sample_readability_errors(domain + frame) == []


@pytest.mark.parametrize("placeholder", ["TODO", "TBD", "<真实返回片段>", "动态字段见 page.fields"])
def test_formal_doc_rejects_placeholders_in_any_section(tmp_path: Path, placeholder: str) -> None:
    module, doc = tool._DOC_REGISTRY["stock_valuation_em"]
    text = (ROOT / doc).read_text()
    text = text.replace("## 描述\n", f"## 描述\n\n{placeholder}\n", 1)
    target = tmp_path / "unfinished.md"
    target.write_text(text)
    errors = tool.check_doc(interface_info("stock_valuation_em"), ROOT / module, target)
    assert any("正式文档仍含占位内容" in error for error in errors)


@pytest.mark.parametrize("field", ["captured_at", "response_sha256", "request", "response"])
def test_live_sample_rejects_missing_default_lookup_evidence(field: str) -> None:
    fixture = json.loads((ROOT / "tests/fixtures/eastmoney/corporate_actions.json").read_text())
    lookup = fixture["restricted_summary"]["date_lookup"]
    if field == "captured_at":
        lookup[field] = "invalid timestamp"
    else:
        del lookup[field]
    with pytest.raises(ValueError):
        tool._live_report_sample("stock_restricted_release_em", fixture, "restricted_summary", 2)


def test_live_sample_rejects_a_wrong_default_lookup_date() -> None:
    fixture = json.loads((ROOT / "tests/fixtures/eastmoney/corporate_actions.json").read_text())
    fixture["restricted_summary"]["resolved_date"] = "2035-10-29"
    with pytest.raises(ValueError, match="默认日期与真实查找响应不一致"):
        tool._live_report_sample("stock_restricted_release_em", fixture, "restricted_summary", 2)


def test_live_sample_rejects_a_removed_default_date_upper_bound(monkeypatch) -> None:
    from dataclasses import replace

    fixture = json.loads((ROOT / "tests/fixtures/eastmoney/corporate_actions.json").read_text())
    original = tool.registry.stock_restricted_release_request

    def unbounded(query):
        request = original(query)
        return replace(request, latest_filter=request.filter)

    monkeypatch.setattr(tool.registry, "stock_restricted_release_request", unbounded)
    with pytest.raises(ValueError, match="默认日期查找请求与实现不一致"):
        tool._live_report_sample("stock_restricted_release_em", fixture, "restricted_summary", 2)


def test_live_samples_replay_the_capture_day_in_a_future_process(monkeypatch) -> None:
    from datetime import datetime, timezone

    class FutureDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2040, 1, 1, tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr("em.channels.eastmoney.datacenter.datetime", FutureDatetime)
    domain, _ = tool._generate_sample("stock_restricted_release_em")
    fixture = json.loads((ROOT / "tests/fixtures/eastmoney/corporate_actions.json").read_text())
    rendered = "\n".join(domain)
    for key in ("restricted_summary", "restricted_detail"):
        assert (
            fixture[key]["date_lookup"]["response"]["result"]["data"][0]["FREE_DATE"][:10]
            in rendered
        )
    assert "2040-01-01" not in rendered
