# 发布流程

先通过 TestPyPI 验收，再发布正式 GitHub Release。正式发布工作流只复用同一提交上已经通过 TestPyPI 验收的 wheel / sdist，不重新构建。

## 首次配置 TestPyPI

在 [TestPyPI 的 emshare 发布设置](https://test.pypi.org/manage/project/emshare/settings/publishing/) 添加 GitHub Trusted Publisher：

| 字段 | 值 |
| --- | --- |
| Owner | `emshare` |
| Repository | `emshare` |
| Workflow filename | `testpypi.yml` |
| Environment | `testpypi` |

GitHub 仓库使用 `testpypi` 环境；正式 PyPI 继续使用现有 `publish.yml` / `pypi` 发布身份。两套服务的 Trusted Publisher 分别配置，不共享 API token。

## 测试发布

1. 更新 `pyproject.toml` 的版本、`uv.lock` 和 `CHANGELOG.md`。版本在 TestPyPI 与 PyPI 均不可覆盖，失败后有代码变更时需使用新版本。
2. 通过 PR 合并到 `main`，确认必过 CI 全绿。
3. 在 GitHub Actions 手动运行 [TestPyPI acceptance](https://github.com/emshare/emshare/actions/workflows/testpypi.yml)，选择 `main`。
4. 工作流执行完整质量检查，构建并检查两个分发文件，上传 TestPyPI，再在 Python 3.10～3.13 下分别安装 wheel 和 sdist。依赖从正式 PyPI 获取，只有指定版本的 `emshare` 来自 TestPyPI。
5. 八组安装验证在仓库目录外检查实际安装位置、包版本、CLI、`py.typed` / `env.example`，使用已保存的真实响应重放 46 组完整分页查询，并运行代理层离线回归测试（池生命周期、路由、熔断与重试预算）。回放与代理回归均不调用实时上游，也不冒充新一轮联网采集。

构建检查会核对 wheel 完整源码与资源、版本元数据，以及 sdist 中所有真实 JSON / 压缩 JSON fixture 和接口验收记录。测试产物在 Actions 保留 90 天；过期后不可直接正式发布，需重新完成相同提交的测试发布。

## 正式发布

TestPyPI 工作流全部通过后，为**通过验收的同一个提交**创建 `v<版本>` 标签与正式 GitHub Release。`publish.yml` 检查标签与包版本一致，从成功的 TestPyPI 运行下载同批文件，再通过现有 PyPI Trusted Publishing 上传正式 PyPI。GitHub 预发布不会触发正式上传。

正式 Release 触发后，仍需确认 `Publish to PyPI` 工作流完成，并从正式 PyPI 安装指定版本验证。TestPyPI 未通过、产物已过期或标签指向了不同提交时，正式发布会停止。

## 对外发布说明

GitHub Release、PyPI 包描述、README 和公开 CHANGELOG 只说明使用者可见的功能、修复、用法、兼容性与限制。Release 正文保持简短，可以按新增功能、行为修复列出要点。

不得附加“发布验证”、CI 状态、测试数量、TestPyPI 安装矩阵、响应回放统计、产物哈希、验收链接或“完整更新日志”尾注。这些内容保留在 Actions、PR 和维护者验收记录中。创建 Release 前单独审阅正文，不直接复制内部验收报告或 PR 的验证段落。
