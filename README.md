# RepoPilot

RepoPilot 当前是一个基于 FastAPI 的 Python 后端，支持健康检查、提交 Python 源码审查、GitHub 公开仓库元数据查询、公开仓库默认分支单个 Python 文件的静态审查、公开 PR 的只读概览、单页变更文件列表，以及 PR 头提交中指定 Python 文件的单文件或少量批量静态审查。PR（Pull Request，合并请求）用于提议将一组提交合入目标分支；概览和文件列表只返回元数据，PR 文件审查另按已验证的来源仓库与完整提交 SHA 读取文件，批量接口最多接收三个路径。源码审查使用 Python 标准库 AST（抽象语法树，即代码的结构化表示），GitHub 查询和文件读取使用 HTTPX。

项目的长期目标是发展为面向 GitHub 的 AI 代码审查助手。当前尚未接入 AI；默认分支单文件、PR 头提交单文件和 PR 头提交批量文件审查是三个独立接口，均按受限路径读取完整 Python 文件，不扫描整个仓库、不审查 diff。批量接口对同一个固定提交中的 1–3 个文件分别执行既有规则，不分析跨文件关系。PR 文件审查不检查路径是否属于变更文件列表，也不判断可合并性或发布评论。源码只作为 AST 分析的数据，不执行、导入或保存。

**Day 49 在 Windows 上直接启动 Uvicorn，分批验证了四个公开 PR 接口。** 文件列表首轮通过。概览、单文件审查和批量审查在 GitHub 匿名配额重置后通过。此前网络超时的根因仍未确定，详见 [Day 49 Windows 原生实网验收](#day-49-windows-原生实网验收)。

**Day 48 在本机 Docker 容器中用公开 PR 验证了四个接口。** 概览、变更文件列表、单文件审查和批量审查均返回 200。Windows 原生服务的两次概览请求均超时，详见 [Day 48 容器实网验收](#day-48-容器实网验收)。

**Day 47 的 PR 校验重构已推送并通过 [Backend CI #87](https://github.com/tiezhi7/RepoPilot/actions/runs/51639483392)。** 客户端在查询 PR 概览或审查 PR 文件时，对每份 PR 详情只校验一次 `head`。Windows、Debian 和 Ubuntu CI 各通过 3446 项测试，`app` 行覆盖率均为 100%。本机容器和 CI 容器各通过 46 项 HTTP 检查。详见 [Day 47 本地验收记录](#day-47-本地验收记录)和[远程 CI 记录](#day-47-远程-ci-记录)。

仓库已提供 GitHub Actions 持续集成配置。此前已核实：Day 5 提交已推送，Backend CI #4 成功，并在 2026-10-30 完成最小应用实网验收，详见下文历史记录。Day 6 已分离依赖声明、生成四份平台锁、完成 Windows 与 Debian Linux 全新环境验收，相关变更已提交并推送，Ubuntu 开发环境的 Backend CI #5 也已成功。Day 7 第一批在全新 Windows 运行环境中完成本机 HTTP 监听验收；Day 8 第一、第二批进一步完成 Docker 本地构建和容器端口映射链路验收，均覆盖健康检查、文档和源码审查。Day 9 新增独立 Docker checks job 和标准库真实 HTTP 冒烟脚本，保留原有 Backend checks；相关变更已提交并推送，两个 job 已在提交 `130d64ff90caf7dac2e7e78f4731f07f6d757315` 的 Backend CI #9 中通过。

Day 10 已实现 PR 请求/响应模型、受限客户端、同步路由及离线测试，将业务路由扩展为五个，冒烟脚本扩展为十项。此前已完成两平台锁定开发环境全量检查和本地运行镜像验收，随后修复 PR 链接的 ASCII 身份核对并完成定向回归。**Day 10 已随提交 `9ca16fe01532966fd1ce3dc44639b9272ca49c53` 推送，Backend CI #11 的 Backend checks 和 Docker checks 均成功。** 后续以文档提交 `81cd1be97979dc29ec1bddf5cf26ffef4776405b` 为基线，完成 `psf/requests#4` 的有效 PR 最小实网验收。各次结果按下文记录的版本和环境保留。

**Day 11 单页 PR 文件列表已随提交 `7d570a64dc159de0553034143efc1c48920a1efb` 推送，Backend CI #14 的两个 job 均成功，当时有六个业务路由、十一项冒烟。** 此前 Windows 与 Debian 锁定开发环境均通过 1756 项测试，本地运行镜像通过十一项真实 HTTP；远程结果另按该完整 SHA 记录。2026-11-16 已通过真实应用依赖读取 `psf/requests#4` 第一页文件列表，返回 200，四个文件的全部响应字段与连接器对照一致。

**Day 12 已实现 PR 头提交单文件审查，当时有七个业务路由、十二项冒烟。** 功能提交为 `85273c9de67f22cdb799975b571a00e0bc8666b1`，此前连接器已确认远端分支包含该提交，Backend CI #16 的两个 job 均成功。Windows 与 Debian 全新锁定开发环境各通过 2099 项测试；该提交的 Ubuntu CI 同样通过 2099 项测试及十二项容器 HTTP。另已通过 Windows 进程内真实应用依赖读取 `psf/requests#4` 的 `requests/async.py`，返回 200，来源、SHA、文件哈希及静态审查结果核对一致。此前一次推送命令退出 1 的经过另节保留，不记为命令成功。本批只同步文档，没有重跑验收或查询远端。

**Day 13 批量文件审查已随提交 `14bf93ecf22216294ebd02bfbee402e699697012` 推送，Backend CI #18 的 Backend checks 和 Docker checks 均成功，当时有八个业务路由、十三项冒烟。** 此前 Windows 与 Debian 锁定开发环境各通过 2504 项测试，本地运行镜像通过十三项真实 HTTP；这些本地结果仍绑定当时 HEAD `9dc8e171db51520f024266743cf873b51b08ca67` 加十一项未提交改动，该旧 HEAD 本身不含 Day 13 功能。Windows 环境复用、Debian 新容器离线安装及镜像缓存情况保留在原记录中；远程结果另绑定上述功能提交。随后以文档提交 `53887cf56b07f27edf2dc58a00719ffab792366f` 为基线，完成 `psf/requests#4` 两个指定文件的 Windows 进程内有效批量审查实网验收，应用一次请求返回 200。该结果与当时十三项本机 HTTP、CI 分别记录，保留各自提交和环境，不自动覆盖后续版本。

**Day 14 可变默认参数规则 `PY_MUTABLE_DEFAULT` 已随提交 `e2e4a20325cd6df08dc6c56cd62d0ca892c01fd6` 推送，Backend CI #21 的 Backend checks 和 Docker checks 均成功，当时为八个业务路由、十四项冒烟。** 此前 Windows 复用锁定开发环境与 Debian 全新离线开发环境各通过 2571 项测试，本地运行镜像也通过十四项真实 HTTP；这些本地结果仍绑定 HEAD `8241d3e13335726ef9c55aad6dfee2816dbdfa79` 加当时七项未提交改动，该旧 HEAD 本身不含 Day 14 功能。远程结果另绑定上述功能提交：2571 项测试通过，app 行覆盖率为 896/897、约 99.89%，十四项容器 HTTP 及清理通过。该记录保留当时的提交和环境，不自动覆盖后续版本。

**Day 15 广泛捕获异常后仅 `pass` 的规则 `PY_BROAD_EXCEPT_PASS` 已随提交 `19c428b804f73a3e834a310e9174c55c6ae517db` 推送，Backend CI #23 的 Backend checks 和 Docker checks 均成功，当时为八个业务路由、十五项冒烟。** 此前 Windows 复用锁定开发环境与 Debian 全新离线开发环境各通过 2631 项测试，app 行覆盖率分别为 874/875 和 900/901，均约 99.89%；本地运行镜像通过十五项真实 HTTP。这些本地结果仍绑定 HEAD `874fabd6e06feb4762e7d7bbc23623f4ecb5b96d` 加当时七项未提交改动，该旧 HEAD 本身不含 Day 15 功能。远程结果另绑定上述功能提交：2631 项测试通过，app 行覆盖率 900/901、约 99.89%，唯一未覆盖行是 `github_client.py:328`，十五项容器 HTTP 及清理通过。详细记录见下文 Day 15 验收节。

**Day 16 新增 `PY_LITERAL_IDENTITY`，提示用 `is` 或 `is not` 比较字符串、字节串及数字字面量的风险。** 当时有八个业务路由和十六项 HTTP 冒烟。Windows 复用锁定开发环境和 Debian 新建离线开发环境各通过 2736 项测试，app 行覆盖率分别为 887/888 和 913/914。本地运行镜像通过十六项真实 HTTP 检查及清理。验收绑定到 HEAD `f6d0d2da95d0f813b48283f96d01e7a5d2f0be17` 加当时七项工作区改动。Day 16 功能已随提交 `68cc0f72f1686f88ef184f6803b7ce66edd987ee` 推送。Backend CI #25 的 Backend checks 和 Docker checks 均通过，详见下文远程验收记录。

**Day 17 新增 `PY_DUPLICATE_DICT_STRING_KEY`，提示同一个字典中后写的字符串键会覆盖前面的值。** 当时有八个业务路由和十七项 HTTP 冒烟。Windows 和 Debian 的锁定开发环境各通过 2769 项测试，app 行覆盖率分别为 900/901 和 926/927。本地运行镜像通过十七项真实 HTTP 及清理。验收绑定到 HEAD `f2840d44da9287d3b79e6b162844aa0880e77031` 加当时七项工作区改动。Day 17 功能已随提交 `d5302c8ec45509dc1c3bec9e7518cf4b45957450` 推送，通过 Backend CI #27 的两个 job。

**Day 18 新增 `PY_FINALLY_RETURN`，提示 `finally` 中直接 `return` 可能覆盖原返回值或抑制异常。** 当时有八个业务路由和十八项 HTTP 冒烟。Windows 与 Debian 锁定开发环境各通过 2789 项测试，本地运行镜像通过十八项 HTTP 检查及清理。功能提交 `e3ddd4dc51e1bf1913c7c23abcfda1ec4726d613` 已推送，Backend CI #29 的 Backend checks 和 Docker checks 均通过。

**Day 19 新增 `PY_FINALLY_LOOP_CONTROL`，提示 `finally` 中直接 `break` 或 `continue` 可能阻断异常传播。** 当时有八个业务路由和十九项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 2806 项测试，本地运行镜像通过十九项 HTTP 检查及清理。功能提交 `3fc980bc4895110329df15f24f68db5c3e7352ef` 已推送，Backend CI #31 的 Backend checks 和 Docker checks 均通过。

**Day 20 新增异常捕获规则 `PY_EXCEPT_BOOLEAN_OPERATOR`。** 当 `except` 或 `except*` 的异常类型直接使用 `and`、`or` 时，提醒用元组捕获多个类型。当时有八个业务路由和二十项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 2825 项测试，本地 Docker 通过二十项真实 HTTP 检查及清理。功能提交 `034fa78bc083f9478cbcb24ca69d26a15f5cd435` 已推送，Backend CI #33 的 Backend checks 和 Docker checks 均通过。

**Day 21 新增断言元组规则 `PY_ASSERT_TUPLE`。** 把非空元组直接用作断言条件会掩盖失败，规则在 `assert` 起始行提示。当时有八个业务路由和二十一项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 2846 项测试，本地 Docker 通过二十一项真实 HTTP 检查及清理。功能提交 `cfc1a06de1cf8601dec402954a8303ba61b9b2f7` 已推送，Backend CI #35 的 Backend checks 和 Docker checks 均通过。

**Day 22 新增 `PY_RAISE_LITERAL`。** 直接抛出字符串、数字或 `None` 等常量时，规则在 `raise` 起始行报告错误。当时有八个业务路由和二十二项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 2869 项测试，本地 Docker 通过二十二项真实 HTTP 检查及清理。功能提交 `aae7ddd61b93b00587efaec4b9df19bdfa857631` 已推送，Backend CI #37 的 Backend checks 和 Docker checks 均通过。

**Day 23 新增 `PY_RAISE_CAUSE_LITERAL`。** 当 `from` 后直接写出 `None` 以外的常量时，规则在原因字面量所在行报告错误。当时有八个业务路由和二十三项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 2892 项测试，本地 Docker 通过二十三项真实 HTTP 检查及清理。Day 23 功能已随提交 `ffebf0ee47490b36b04e16b8f46798a8210c7aaf` 推送，Backend CI #39 的两个 job 及全部步骤均成功。

**Day 24 新增 `PY_EXCEPT_LITERAL`。** 当 `except` 或 `except*` 的异常类型直接为常量时，规则在字面量所在行报告错误。当时有八个业务路由和二十四项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 2924 项测试，本地 Docker 通过二十四项真实 HTTP 检查及清理。Day 24 功能已随提交 `c97e0bde05b5a6a12ed4b148308581a6a7cfc97b` 推送，Backend CI #41 的两个 job 及全部步骤均成功。

**Day 25 扩展 `PY_EXCEPT_LITERAL`。** 异常类型元组最外层的每个非法常量各报告一条错误，定位到对应元素。当时有八个业务路由和二十五项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 2935 项测试，本地 Docker 通过二十五项真实 HTTP 检查及清理。Day 25 功能已随提交 `df953fa7dddea6b98c64cbf8d5da572ae82e5aaf` 推送，Backend CI #43 的两个 job 及全部步骤均成功。

**Day 26 新增 `PY_EXCEPT_CONTAINER_LITERAL`。** 当 `except` 或 `except*` 直接使用列表、字典或集合时，规则在容器起始行报告错误。当时有八个业务路由和二十六项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 2960 项测试，本地 Docker 通过二十六项真实 HTTP 检查及清理。Day 26 功能已随提交 `379d8eadbd312c8d53640b617c72e707b4615b3b` 推送，并通过 [Backend CI #45](https://github.com/tiezhi7/RepoPilot/actions/runs/47777157801) 的两个 job。

**Day 27 新增 `PY_RAISE_CONTAINER_LITERAL`。** 当 `raise` 直接抛出列表、元组、字典或集合字面量时，规则在容器起始行报告错误。当时有八个业务路由和二十七项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 2983 项测试，本地 Docker 的二十七项真实 HTTP 检查和清理通过。Day 27 功能已随提交 `74a8fa101054260b7e5fd585e9d68c86210333b4` 推送，并通过 [Backend CI #47](https://github.com/tiezhi7/RepoPilot/actions/runs/47836799270) 的两个 job。

**Day 28 新增 `PY_RAISE_CAUSE_CONTAINER_LITERAL`。** 当 `raise ... from` 直接使用列表、元组、字典或集合字面量时，规则在原因容器起始行报告错误。当时有八个业务路由和二十八项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 3006 项测试，本地 Docker 的二十八项 HTTP 检查和清理通过。Day 28 功能已随提交 `66ea47446ad86c317032dbc74e0ebb2e20bb3063` 推送，并通过 [Backend CI #49](https://github.com/tiezhi7/RepoPilot/actions/runs/48118884370) 的两个 job。

**Day 29 扩展 `PY_MUTABLE_DEFAULT`。** 函数参数直接使用列表、字典或集合推导式作默认值时，规则也会在表达式起始行发出警告。当时有八个业务路由和二十九项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 3025 项测试，本机容器的二十九项 HTTP 检查和清理通过。Day 29 功能已随提交 `69f251c3fe6c464d456a64bcf990ff02aff93bbe` 推送，[Backend CI #51](https://github.com/tiezhi7/RepoPilot/actions/runs/48265318650) 的两个 job 均成功。

**Day 30 扩展 `PY_EXCEPT_CONTAINER_LITERAL`。** `except` 或 `except*` 直接使用列表、字典或集合推导式作为异常类型时，规则在表达式起始行报告错误。当时有八个业务路由和三十项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 3039 项测试，本机容器的三十项 HTTP 检查及清理通过。Day 30 功能已随提交 `abac04f5fabbc9533b16df6346311d6c12a24a8d` 推送，[Backend CI #53](https://github.com/tiezhi7/RepoPilot/actions/runs/48360917147) 的两个 job 均成功。

**Day 31 扩展 `PY_RAISE_CONTAINER_LITERAL`。** `raise` 直接抛出列表、字典或集合推导式时，规则在表达式起始行报告错误。当时有八个业务路由和三十一项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 3052 项测试，本机容器通过三十一项 HTTP 检查及清理验证。Day 31 功能已随提交 `9f13cc02d658a5d513de42acf116c9b3c97242a2` 推送，[Backend CI #55](https://github.com/tiezhi7/RepoPilot/actions/runs/48515924373) 的两个 job 均成功。

**Day 32 扩展 `PY_RAISE_CAUSE_CONTAINER_LITERAL`。** `raise ... from` 直接使用列表、字典或集合推导式时，规则在原因表达式起始行报告错误。当时有八个业务路由和三十二项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 3064 项测试，本机容器通过全部三十二项 HTTP 检查并正常清理。Day 32 功能已随提交 `7dd1fa0cd4d7f2386890befc9c129fa21071b3d7` 推送，[Backend CI #57](https://github.com/tiezhi7/RepoPilot/actions/runs/48541762441) 的两个 job 均成功。

**Day 33 新增 `PY_EXCEPT_GENERATOR_EXPRESSION`。** `except` 或 `except*` 直接使用生成器表达式作为异常类型时，规则在表达式起始行报告错误。当时有十九种规则编号、八个业务路由和三十三项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 3085 项测试，本机容器通过全部三十三项 HTTP 检查并正常清理。Day 33 功能提交 `c962d2e2d3f0a4e93e052a53c6ff8bb117bba3dd` 已推送，[Backend CI #59](https://github.com/tiezhi7/RepoPilot/actions/runs/48622815397) 的两个 job 均成功。

**Day 34 新增 `PY_RAISE_GENERATOR_EXPRESSION`。** `raise` 直接抛出生成器表达式时，规则在表达式起始行报告错误。当时有二十种规则编号、八个业务路由和三十四项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 3103 项测试，本机运行镜像通过全部三十四项 HTTP 检查并正常清理。本地结果对应提交前工作区。功能提交 `c6b3f9b3ab46b459b8c9b9499129a9f87f1f6f96` 已推送，[Backend CI #61](https://github.com/tiezhi7/RepoPilot/actions/runs/48829681445) 的两个 job 均成功。

**Day 35 新增 `PY_RAISE_CAUSE_GENERATOR_EXPRESSION`。** `from` 后直接使用生成器表达式时，规则在表达式起始行报告错误。当时有二十一种规则编号、八个业务路由和三十五项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 3121 项测试，本机运行镜像通过全部三十五项回环 HTTP 检查。这些结果对应提交前工作区。功能提交 `92ac04db67f22271cb3ea5aa1d59577ed186754e` 已推送，[Backend CI #63](https://github.com/tiezhi7/RepoPilot/actions/runs/49142117528) 的两个 job 均成功。

**Day 36 新增 `PY_RAISE_FSTRING`。** `raise` 直接抛出 f-string 时，规则在表达式起始行报告错误。当时有二十二种规则编号、八个业务路由和三十六项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 3138 项测试，本机运行镜像通过全部三十六项回环 HTTP 检查。这些结果对应提交前工作区。功能提交 `4217ec1d4309db2db459f36eaa52578508f2ff77` 已推送，[Backend CI #65](https://github.com/tiezhi7/RepoPilot/actions/runs/49258812942) 的两个 job 均成功。

**Day 37 新增 `PY_RAISE_CAUSE_FSTRING`。** `from` 后直接使用 f-string 时，规则在表达式起始行报告错误。当时有二十三种规则编号、八个业务路由和三十七项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 3156 项测试，本机运行镜像通过全部三十七项回环 HTTP 检查。这些结果对应提交前工作区。功能提交 `4b2be9e738c11f3e8a3cee1e6131a98f3b761da4` 已推送，[Backend CI #67](https://github.com/tiezhi7/RepoPilot/actions/runs/49445913071) 的两个 job 均成功。

**Day 38 新增 `PY_EXCEPT_FSTRING`。** `except` 或 `except*` 直接使用 f-string 时，规则在表达式起始行报告错误。当时有二十四种规则编号、八个业务路由和三十八项 HTTP 冒烟。Windows 和 Debian 锁定开发环境各通过 3181 项测试，本机运行镜像通过全部三十八项回环 HTTP 检查。这些结果对应提交前工作区。功能提交 `1ecd2635e42360338fa9957b45ce36546db72007` 已推送，两个远程 CI 任务均通过。[Backend CI #69](https://github.com/tiezhi7/RepoPilot/actions/runs/49561848494)

**Day 39 扩展 `PY_EXCEPT_FSTRING`。** 审查器现在会逐个检查异常类型元组最外层的 f-string。规则编号仍有 24 种，业务路由仍有 8 个。Windows 和 Debian 锁定开发环境各通过 3206 项测试，运行镜像通过本机 39 项 HTTP 冒烟检查。功能提交 `108be83a97f1eb5134cc3a1642511f461964b336` 已推送，[Backend CI #71](https://github.com/tiezhi7/RepoPilot/actions/runs/49764595093) 的两个任务均通过。

**Day 40 扩展 `PY_EXCEPT_CONTAINER_LITERAL`。** `except (ValueError, [TypeError]):` 里的列表现在也会被标出。规则编号仍有 24 种，业务路由仍有 8 个。Windows 和 Debian 锁定开发环境各通过 3235 项测试，本机容器通过 40 项真实 HTTP 检查。功能提交 `cb3101d3f116e03caaf4f9bd897146688a3bb47a` 已推送，[Backend CI #73](https://github.com/tiezhi7/RepoPilot/actions/runs/50056957404) 的两个任务均通过。

**Day 41 扩展 `PY_EXCEPT_GENERATOR_EXPRESSION`。** 审查器现在能识别 `except (ValueError, (kind for kind in kinds)):` 中的生成器表达式。规则编号仍有 24 种，业务路由仍有 8 个。Windows 和 Debian 各通过 3259 项测试，本机容器通过 41 项真实 HTTP 检查。功能提交 `bab43e3f078f110148388e5b664691cbf44e7d04` 已推送，[Backend CI #75](https://github.com/tiezhi7/RepoPilot/actions/runs/50246903652) 的两个任务均通过。

**Day 42 扩展 `PY_EXCEPT_BOOLEAN_OPERATOR`。** `except (ValueError or TypeError, OSError):` 会漏掉 `TypeError`。审查器现在会标出元组中的 `or` 表达式，提示用逗号分隔异常类。规则编号仍有 24 种，业务路由仍有 8 个。提交前，Windows 和 Debian 各通过 3286 项测试，本机容器通过 42 项真实 HTTP 检查。功能提交 `ab22b57b044c622aaf02ff52aa6b000fe0c686fd` 已推送，[Backend CI #77](https://github.com/tiezhi7/RepoPilot/actions/runs/50364259017) 的两个任务均通过。

**Day 43 扩展 `PY_EXCEPT_LITERAL`。** 审查器现在能标出 `except -1:` 和 `except (ValueError, +2):` 中误用的数字。规则编号仍有 24 种，业务路由仍有 8 个。提交前，Windows 和 Debian 各通过 3329 项测试，本机容器通过 43 项真实 HTTP 检查。[功能提交 `0cecf0584c0f3aac8cc27691d2d64234286cbbe7`](https://github.com/tiezhi7/RepoPilot/commit/0cecf0584c0f3aac8cc27691d2d64234286cbbe7) 已推送，[Backend CI #79](https://github.com/tiezhi7/RepoPilot/actions/runs/50498643253) 的两个任务均通过。

**Day 44 扩展 `PY_RAISE_LITERAL`。** `raise -1`、`raise +2.5` 和 `raise -3j` 现在会在 `raise` 所在行报告错误。`raise ValueError(-1)` 中的数字只是异常的参数，不会触发这条规则。规则编号仍有 24 种，业务路由仍有 8 个。提交前，Windows 和 Debian 各通过 3359 项测试，本机容器通过 44 项真实 HTTP 检查。[功能提交 `74f42bef912d218d707b22652b311e90a99108d4`](https://github.com/tiezhi7/RepoPilot/commit/74f42bef912d218d707b22652b311e90a99108d4) 已推送，[Backend CI #81](https://github.com/tiezhi7/RepoPilot/actions/runs/50642295384) 的两个任务均通过。

**Day 45 扩展 `PY_RAISE_CAUSE_LITERAL`。** 审查器现在能识别 `raise ValueError() from -1` 这类把带符号数字用作异常原因的写法。规则编号仍有 24 种，业务路由仍有 8 个。Windows 和 Debian 各通过 3391 项测试，本机容器通过 45 项真实 HTTP 检查。[功能提交 `08177244bea4c2cc19e86dd389c7d65bb2dbf9ba`](https://github.com/tiezhi7/RepoPilot/commit/08177244bea4c2cc19e86dd389c7d65bb2dbf9ba) 已推送，[Backend CI #83](https://github.com/tiezhi7/RepoPilot/actions/runs/51082495325) 的两个任务均通过。

**Day 46 扩展 `PY_BROAD_EXCEPT_PASS`。** 例如，`except (ValueError, Exception): pass` 会把许多预期之外的错误一起忽略。审查器现在会在这个分支的起始行提醒一次。规则编号仍有 24 种，业务路由仍有 8 个。Windows 和 Debian 各通过 3428 项测试，本机容器通过 46 项真实 HTTP 检查。[功能提交 `2bfec01627d7dacb1095fb9b76ee2cd715d0746f`](https://github.com/tiezhi7/RepoPilot/commit/2bfec01627d7dacb1095fb9b76ee2cd715d0746f) 已推送，[Backend CI #85](https://github.com/tiezhi7/RepoPilot/actions/runs/51550744144) 的两个任务均通过。

本页按各次验收的提交和环境记录结果。Day 10 第八批当时只更新文档，其整理的修复前本地验收基于 `27d0bdc4842c37a2bf735ad629ca77016667ff89` 加当时八项未提交改动，该旧 HEAD 本身不包含 Day 10 功能。Day 4—Day 9 的历史提交绑定、数字、失败和警告分别保留。有效 PR 的真实上游请求另见下文最小实网验收记录。

## 已实现功能

### Day 1：最小可运行 API

- `GET /health`：返回服务健康状态。
- `POST /api/v1/reviews`：接收 Python 源码，返回结构化审查结果。
- 定义请求、问题和响应模型；要求 `code` 为长度 1–20000 的字符串。
- 支持 `PY_EVAL`、`PY_PRINT`、`PY_BARE_EXCEPT` 和 `PY_SYNTAX`。
- 对错误请求返回 HTTP 422，对源码解析错误返回 `PY_SYNTAX` 审查结果。
- 使用 pytest 和 FastAPI `TestClient` 验证接口行为及输入边界。

### Day 2：规则拆分、测试补充与工具配置

- 将三个 AST 节点规则拆为独立函数，命中时返回 `ReviewIssue`，不匹配时返回 `None`。
- 使用统一收集器遍历一次 AST，审查器负责解析、处理解析错误及按行号排序；API 格式保持不变。
- 增加直接调用审查器的测试，验证打印规则、同一行问题的顺序、语法错误行号，以及源码不会实际写文件。
- 增加超长源码的独立接口测试，确认长度超过上限时返回 422。
- 添加 `requirements-dev.txt` 和 `pyproject.toml`，配置 Ruff 与 pytest。

### Day 3：类型检查、覆盖率与持续集成

- 在开发依赖中引入 mypy、pytest-cov，保留已有 Ruff 和 pytest 配置。
- mypy 按 Python 3.12 的类型规则检查 `app`，要求函数类型注解并提醒不明确的返回类型；当前不检查测试目录。
- 使用 pytest-cov 测量 `app` 的覆盖率，补充解析失败、缺失行号、语法错误不返回部分结果，以及无效输入不进入审查器的测试。
- 新增 `.github/workflows/backend-ci.yml`，在 `push` 和 `pull_request` 事件下运行后端检查，使用 Python 3.12 和只读仓库权限。
- 开发依赖增加 `httpx2`，让 Starlette `TestClient` 使用当前推荐的客户端；原有 `httpx` 保留，未通过过滤警告掩盖弃用提示。
- `.gitignore` 忽略 mypy 缓存及覆盖率生成文件。

### Day 4：公开仓库元数据查询

- 新增 `GitHubRepositoryRequest`、`GitHubRepositoryResponse` 和纯 URL 解析函数，保留原有审查模型。
- 新增同步 `GitHubRepositoryClient`，复用原有 HTTPX 依赖，固定请求 `api.github.com`，配置超时并禁止跟随重定向。
- 将 GitHub 的 `stargazers_count` 映射为 `stars`，只返回约定的七个字段，并严格校验类型及必填字段。
- 新增 `POST /api/v1/github/repository`，通过 FastAPI `Depends` 注入客户端；每次请求结束时关闭客户端，异常路径也会清理资源。
- 区分不存在、明确限流、普通拒绝访问、重定向、无效响应、超时和网络错误，向调用方返回固定错误说明。
- 增加模型、客户端和 API 集成测试，使用 `MockTransport` 模拟 GitHub，并阻断真实网络访问；包含旧接口回归和资源关闭检查。

### Day 5：单个公开 Python 文件审查

- 新增 `GitHubFileReviewRequest`、`GitHubFileReviewResponse` 和纯文件路径校验函数，复用仓库 URL 验证和原有 `ReviewResponse`。
- 扩展同步客户端的 `fetch_python_file`，只请求固定 Contents API（GitHub 的仓库文件内容接口），读取默认分支指定文件，不接受 `ref`、`branch` 或 `commit` 参数。
- 流式检查文件响应体大小，验证文件身份、类型、编码、声明大小和实际大小，严格解码 Base64 与 UTF-8；允许空文件。
- 新增 `POST /api/v1/github/file-review`，将读取的完整字符串原样交给现有审查器一次，返回文件身份和嵌套审查结果，不返回完整源码。
- 区分请求字段验证、文件业务限制、上游数据异常及网络错误；保留已有接口的行为、问题行号和排序。
- 新增路径与模型测试、文件客户端测试、API 集成测试，离线验证安全边界、不执行源码、错误说明及成功和异常时的资源释放。

### Day 6：依赖分离、平台锁与环境复现

- `requirements.txt` 仅声明 FastAPI、Uvicorn 和 HTTPX；pytest 的原声明移入 `requirements-dev.txt`，版本范围不变。
- 开发清单继续通过 `-r requirements.txt` 引入运行依赖，保留原有工具声明；开发清单合并后的直接依赖声明集合不变。
- 第一批当时只调整声明归属；第二至第五批随后生成 Windows / CPython 3.14 和 Linux / CPython 3.12 的运行锁、开发锁，并分别完成全新环境实际安装、版本核对、`pip check`、运行冒烟及开发检查。
- 锁文件固定完整依赖版本及 SHA-256 哈希；两平台的条件依赖分别由实际目标环境解析，开发锁包含同平台运行锁的全部包且共有版本一致。
- 第六批将后端 CI 配置为 Ubuntu 24.04 / Python 3.12.16，在独立虚拟环境中严格安装 Linux 开发锁，再执行依赖兼容性和原四项质量检查。其后相关变更已提交、推送，并由 Backend CI #5 验证指定提交的 39 包开发环境；Ubuntu 纯运行环境尚未单独验证。

### Day 7：Windows 本机 HTTP 监听验收

- 使用 Windows 运行锁安装全新 CPython 3.14.6 运行环境，核对 22 个包版本并通过 `pip check`。
- 启动独立、单进程 Uvicorn，仅监听 `127.0.0.1`，由操作系统分配端口；普通 HTTPX 客户端经真实 TCP 完成九项响应断言。
- 验证健康、Swagger UI HTML、四个业务路由的 OpenAPI 声明和源码审查；未调用两个 GitHub 业务接口。
- 第一批已关闭客户端、停止该批服务并确认原监听释放；首次临时脚本 PID 核对失败及修正经过保留在下文记录中。
- 第二批仅整理启动说明和既有验收记录，没有增加业务功能或重跑验收。

### Day 8：Docker 运行镜像与容器 HTTP 验收

- 新增 `backend/Dockerfile` 和允许列表形式的 `backend/.dockerignore`，以 `backend` 为构建上下文，固定基础镜像和 Linux 运行锁。
- 镜像使用 `/opt/venv`、非 root 用户 `10001:10001` 和复制进镜像的应用源码，不含开发专用依赖；主机代码修改后需重新构建。
- 第一批完成实际构建上下文、镜像内容及依赖检查；保留下载超时、最小参数调整和非 root pip 缓存警告记录。
- 第二批通过 Windows 宿主机动态端口完成九项真实容器 HTTP 断言，验证日志、SIGTERM 停止、状态、端口释放和本批容器删除。
- 第三批当时仅同步 README，未重跑构建或验收。验收时两个 Docker 配置尚未提交，当时的 CI 只检查 Python 依赖与代码质量，没有 Docker 构建或容器 HTTP 步骤；两个配置后来随 Day 8 提交纳入仓库。

### Day 9：Docker CI 配置、本地流程与远程 CI 验收

- `.github/workflows/backend-ci.yml` 保留原 Backend checks，新增独立 Docker checks；两个 job 没有 `needs` 依赖。
- 当时新增 `backend/scripts/smoke_http.py`，仅用 Python 标准库请求固定的 `127.0.0.1` 端口，验证九项 HTTP 行为；不导入应用或使用模拟传输，当时不调用 GitHub 业务接口。Day 10 另增加非法 PR 编号检查，Day 11 再增加非法文件页码检查，Day 12 增加 PR 文件审查的非法路径检查。
- Docker job 从 `backend` 构建，按实际镜像 ID 启动默认服务，核对容器归属、配置及动态端口，再运行冒烟脚本；由有时限的 `always()` 步骤收集日志、停止和普通删除本批容器。
- 已有本地记录包括一次缓存构建、Entrypoint 键缺失失败及单行修复、九项真实 HTTP 检查、退出码 23 的普通失败收尾，以及 HTTP 500 反例。
- 原反例收尾的端口探测超时，验收器最终退出 1；后续独立补查仅确认补查时无监听，不改写原退出码或推断超时原因。详细顺序和结果见下文 Day 9 记录。
- 工作流、脚本和前一批 README 已随提交 `130d64ff90caf7dac2e7e78f4731f07f6d757315` 推送至 `day4/github-api`，Backend CI #9 的 Backend checks 和 Docker checks 均成功；本地与远程的环境和结果分别记录，不混写。本批只依据已核实结果整理文档。

### Day 10：公开 PR 只读概览与十项冒烟

- 新增严格的 `GitHubPullRequestRequest`、`GitHubPullRequestResponse` 和纯 PR 编号验证函数，复用仓库主页 URL 规则，不改旧模型。
- 客户端新增 `fetch_pull_request`：输入验证后，仅一次 GET 固定的 GitHub PR API；有界读取原始正文，验证编码、字段和 PR 身份，显式映射十四个字段，不执行 AST 审查。
- 新增同步 `POST /api/v1/github/pull-request`，复用每次请求独立创建、关闭客户端的依赖，只转换七类明确查询异常；原四个业务路由保持兼容。
- 三份 PR 测试覆盖模型、客户端及 API；新增 `test_smoke_http.py`，通过临时回环 HTTP 服务和真实脚本子进程验证冒烟成功与失败，不导入应用或访问 GitHub。
- 当时冒烟检查五个业务路由，并新增 PR 编号 `0` 返回 422 且错误位置精确为 `["body","pull_number"]` 的检查，共十项；不执行有效上游 GitHub 查询。
- Windows / CPython 3.14.6 与 Debian / CPython 3.12.16 的 1309 项全量验收及本地运行镜像属于 ASCII 修复前记录。修复后完成定向回归，并随上述提交推送，由 Backend CI #11 验证两个 job，详见下文。
- 随后复用 Windows 锁定开发环境，经现有应用路由实际读取公开 PR `psf/requests#4`，返回 200，十四个字段与连接器参考结果一致，前后健康检查均通过。

### Day 11：PR 变更文件列表与十一项冒烟

- 新增 `GitHubPullRequestFilesRequest`、`GitHubPullRequestFile`、`GitHubPullRequestFilesResponse` 和严格页码验证，复用仓库 URL、PR 编号规则；页码默认 1，范围 1–100，每页固定 30 项。
- 新增 `fetch_pull_request_files`，只发一次固定 GET，流式限制全部正文为 1 MiB，显式映射文件元数据，不自动翻页、不查询概览、不访问下载或分页链接。
- 新增同步 `POST /api/v1/github/pull-request/files`，只转换七类明确查询异常；旧五个路由保持兼容，既有 OpenAPI 精确断言同步为六个路由。
- 新增模型、客户端、API 三份离线测试，分别为 208、160、65 项。标准库冒烟扩展为十一项，对应脚本测试扩展为 26 项，包含页码 0 的精确 422 位置及 `python -O` 反例。
- 两平台锁定开发环境均通过 1756 项测试；Windows app 为 599 条语句，Debian 为 617 条语句，均为 100% 行覆盖率，未收集分支覆盖率。运行镜像的十一项本机 HTTP 检查通过，详见 Day 11 记录。
- 以上改动已提交并推送，由 Backend CI #14 验证 Backend checks 和 Docker checks；随后完成有效 PR 文件列表的最小实网验收。提交前本地记录、远程 CI 与进程内实网结果分别保留，本批仅同步 README。

### Day 12：PR 头提交单文件审查与十二项冒烟

- 新增严格的 `GitHubPullRequestFileReviewRequest` 和六字段 `GitHubPullRequestFileReviewResponse`，复用仓库 URL、PR 编号、相对 Python 路径及 `ReviewResponse`。
- 新增 `fetch_pull_request_python_file`：先查询 PR，验证身份、来源仓库和头提交 SHA，再按完整 SHA 读取来源仓库中的指定文件。成功路径只发两次固定 GitHub API GET，不查询文件列表或访问下载链接，不回退到默认分支。
- 新增同步 `POST /api/v1/github/pull-request/file-review`，只转换下载阶段的十类具体异常；完整源码原样交给既有 AST 审查器一次，不回显源码。
- 新增模型、客户端、API 三份离线测试，分别为 160、106、63 项；两份旧 API 测试仅同步精确 OpenAPI 断言为七路由。冒烟扩展为十二项，对应脚本测试为 40 项，新增非法路径的精确 422 位置及 `python -O` 反例。
- 两平台全新锁定开发环境均通过 2099 项测试；Windows 为 744/745 条语句覆盖，Debian 为 765/766，均约 99.87% 行覆盖率。唯一未覆盖位置为 `backend/app/github_client.py:310`，未收集分支覆盖率，也未为提高数字修改代码。
- 本地运行镜像内容核对及十二项真实 HTTP 通过；下载截断、TLS 中断、离线安装方式和 pip 缓存警告均在下文保留。功能现已提交，远端已确认包含该完整 SHA，CI #16 的两个 job 与有效 PR 文件进程内实网验收随后分别通过，不改写提交前的本地记录。

### Day 13：PR 头提交少量批量文件审查与十三项冒烟

- 新增严格的三字段请求、五字段响应和文件结果项模型；`file_paths` 必须是 1–3 个不同 Python 路径组成的列表，保留顺序及大小写，不接受额外字段。
- 新增 `fetch_pull_request_python_files`：网络请求前验证全部输入，只查询一次 PR，再按同一个来源仓库和完整头提交 SHA 顺序下载指定文件，成功时共 `1 + N` 次 GET，最多四次。
- 新增同步 `POST /api/v1/github/pull-request/batch-file-review`。任一下载失败立即停止，不请求后续文件、不返回部分结果，且不调用审查器；整批下载成功后才按输入顺序逐文件静态审查。
- 复用 PR 单文件读取的大小、编码、来源身份、安全配置和十类固定错误。三个旧 API 测试仅同步 OpenAPI 精确断言为八路由；旧七个路由保持兼容。
- 新增模型、客户端、API 离线用例分别为 151、149、90 项。冒烟扩展为十三项，模拟服务测试从 40 项扩展为 55 项，新增空路径列表的精确 422 位置及 `python -O` 场景。
- 已完成 Windows、Debian 锁定开发环境全量检查及本地运行镜像十三项真实 HTTP；随后功能与此前 README 随提交 `14bf93ecf22216294ebd02bfbee402e699697012` 推送，并由 Backend CI #18 验证两个 job。随后在文档提交 `53887cf56b07f27edf2dc58a00719ffab792366f` 上完成有效批量 PR 的 Windows 进程内最小实网验收；两个指定文件来自同一来源与固定 SHA，应用三次上游 GET 后返回 200。本批只整理保存的结果，没有重新验收。

### Day 14：可变默认参数规则与十四项冒烟

- `ReviewIssue.rule_id` 的固定枚举追加 `PY_MUTABLE_DEFAULT`，原四个编号和响应字段结构保留；新规则以 warning 返回。
- 检查普通函数、异步函数和 lambda 的位置参数及仅限关键字参数默认值，只匹配直接的列表、字典、集合字面量；每个匹配项各报一条，定位到默认表达式所在行。
- 新规则只读取当前函数的默认表达式，保留统一收集器的一次 AST 遍历、旧规则相对顺序和既有行号排序；不执行、导入或保存提交的源码。
- 新增 46 项规则用例，补充源码 API 与 PR 批量 API 集成断言。批量接口仍先完成整批下载并关闭响应，再各审查一次；没有新增路由、依赖或更改客户端。
- 冒烟脚本扩展为十四项，新增第 2 行可变默认值样例，要求恰好一个 warning；模拟服务测试为 69 项，保留失败时非零退出、`python -O`、线程关闭和端口释放检查。
- 两平台各通过 2571 项全量测试，本地运行镜像通过十四项真实 HTTP。Windows 环境复用、Debian 全新离线安装、构建缓存、失败及警告按下文历史记录分别说明。
- 功能已随提交 `e2e4a20325cd6df08dc6c56cd62d0ca892c01fd6` 推送，Backend CI #21 的两个 job 均成功；本地与远程结果分别绑定各自版本和环境，本次仅同步 README。

### Day 15：广泛捕获后仅 pass 与十五项冒烟

- 固定编号枚举追加 `PY_BROAD_EXCEPT_PASS`，以 warning 提醒广泛捕获后直接忽略异常的风险；当时共有六种编号，包含解析失败时的 `PY_SYNTAX`。
- 只匹配异常类型直接为名称 `Exception` 或 `BaseException`、处理体恰好只有一条 `pass` 的异常处理器；支持 `except`、`except*`、`as error` 和多行类型写法，定位到处理器的 `except` 行。
- 不匹配裸 `except:`、具体异常、元组、属性或别名，也不匹配带日志、`raise`、省略号或多条语句的处理体；不推断名称绑定或实际运行行为。裸 except 仍只返回旧编号。
- 新增 37 项规则测试；源码 API 为 50 项、批量 API 为 92 项，后者明确验证全部四个上游响应已完成并关闭后，才各审查一次。旧规则、收集器的一次 AST 遍历、路由和客户端流程保持原样。
- 冒烟扩展为十五项，新增恰好一个 warning、处理器第 3 行的多行样例；模拟服务测试为 84 项，包含错误数量、编号、级别、行号及 `python -O` 反例。
- 两平台锁定开发环境各通过 2631 项全量测试，本地运行镜像通过十五项真实 HTTP。环境复用、离线新安装、构建缓存、超时及警告分别保留在下文记录中。功能已随提交 `19c428b804f73a3e834a310e9174c55c6ae517db` 推送并通过 Backend CI #23 的两个 job；本地与远程结果保留各自版本绑定。

### Day 16：字面量身份比较与十六项冒烟

- 固定规则编号追加 `PY_LITERAL_IDENTITY`，总计七种。规则逐对检查 `is` 和 `is not`，支持字符串、字节串、整数、浮点数、虚数及带单层正负号的数字。
- 每个比较节点最多返回一条 warning，定位到比较表达式起始行。链式比较只检查每个运算符相邻的两侧。嵌套比较各自检查，源码只作静态分析。
- 新增 77 项规则测试。源码 API 共 62 项，批量 API 共 93 项，模拟服务测试共 99 项。新增冒烟样例校验字面量身份比较的编号、级别、问题数和第 2 行定位。
- Windows 和 Debian 开发环境各通过 2736 项测试，本地容器通过十六项真实 HTTP。随后的 CI #25 在该功能提交上通过 2736 项测试和十六项容器 HTTP 检查，各次验收的环境与版本详见下文。

### Day 17：重复字典字符串键与十七项冒烟

- 固定规则编号追加 `PY_DUPLICATE_DICT_STRING_KEY`，总计八种。每个字典独立比较直接字符串键，键第二次及以后出现时各报告一条 warning，定位到重复键的起始行。
- 新增 21 项规则测试。源码 API 共 63 项，PR 批量 API 共 94 项，模拟服务测试共 109 项。新增冒烟场景校验一条警告、正确的编号及第 3 行定位。
- 两平台各通过 2769 项测试，本地容器通过十七项真实 HTTP。随后的 CI #27 在该功能提交上同样通过 2769 项测试和十七项容器 HTTP 检查。

### Day 18：`finally` 中直接 `return` 与十八项冒烟

- 固定规则编号共九种。`PY_FINALLY_RETURN` 检查普通 `try` 和含 `except*` 的语句，按每个直接 `return` 报告一条 warning，定位到实际的 `return` 行。
- 新增 14 项规则用例。源码 API 检查精确响应和 OpenAPI 编号，PR 批量 API 分别验证普通 `try`、`except*` 与条件内的 `return`。新增冒烟要求 HTTP 200，并校验第 5 行恰好有一条指定警告。
- 本地全量测试和镜像验收绑定到 HEAD `1c1aa33186da7a857cbead74c7c676e09b11f4ff` 加当时七项工作区改动。
- Backend CI #29 在功能提交上通过 2789 项测试、十八项容器 HTTP 及清理。完整 SHA 和实际结果见下文远程验收记录。

### Day 19：`finally` 中直接循环跳转与十九项冒烟

- 固定规则编号共十种。`PY_FINALLY_LOOP_CONTROL` 检查普通 `try` 和含 `except*` 的 `try`。每条直接写在当前 `finally` 块里的 `break` 或 `continue` 各产生一条 `warning`，行号指向该语句。
- 新增 11 项规则用例。源码 API 验证完整响应和 OpenAPI 编号。PR 批量 API 分别验证直接 `break`、直接 `continue` 和 `finally` 内部循环的跳转。新增冒烟样例用直接 `continue` 校验第 5 行的警告。
- 全量与镜像验收绑定到 HEAD `070ae873bee9d3a56049c052ecf2f160dc61a839` 加当时七项工作区改动。详细结果见下文 Day 19 本地验收记录。
- 功能提交的 Backend CI #31 通过 2806 项测试、十九项容器 HTTP 检查及清理。完整 SHA 和实际结果见下文远程验收记录。

### Day 20 · 异常类型中的布尔表达式与二十项冒烟

- 固定规则编号增至十一种。`PY_EXCEPT_BOOLEAN_OPERATOR` 在异常处理器的起始行报告一条 `warning`，包括多行写法。
- 新增 13 项规则用例，覆盖 `except`、`except*`、匹配边界和源码不执行。源码 API 与 PR 批量 API 核对精确响应，新增冒烟样例验证多行异常类型的警告。
- 本地验收绑定到 HEAD `1a5fbe8344296912af70be846762f52b6a827eb8` 加当时七项工作区改动。Backend CI #33 的结果另绑定 Day 20 功能提交，详见远程验收记录。

### Day 21 · 断言元组与二十一项冒烟

- 固定规则编号增至十二种。`PY_ASSERT_TUPLE` 检查能确定非空的直接元组，按每条匹配的 `assert` 报告一条 `warning`。
- 新增 15 项规则用例。源码 API 核对精确响应和 OpenAPI 编号。PR 批量 API 检查逐文件的警告和行号，冒烟新增多行断言样例。
- 本地验收绑定到 HEAD `3134471f5c28b1932ee82374244f68e2524da1bf` 加当时七项工作区改动。Backend CI #35 的结果另绑定 Day 21 功能提交，详见远程验收记录。


### Day 22 · 抛出常量字面量与二十二项冒烟

- 固定规则编号增至十三种。`PY_RAISE_LITERAL` 每条匹配的 `raise` 报告一条 `error`，包括多行写法。
- 新增 17 项规则用例。源码 API 核对完整响应和 OpenAPI 规则编号，PR 批量 API 核对逐文件结果，新增冒烟检查第 2 行的错误。
- 本地验收绑定到 HEAD `44915c0db65b5599c985a1b08e9c8c39d496e7ca` 加当时七项工作区改动。Backend CI #37 的结果另绑定 Day 22 功能提交，详见远程验收记录。


### Day 23 · 异常原因字面量与二十三项冒烟

- 固定规则编号增至十四种。`PY_RAISE_CAUSE_LITERAL` 针对 `from` 后的非法常量，报告一条 `error`，保留合法的 `from None`。
- 新增 17 项规则用例。源码 API 核对完整响应和 OpenAPI 编号。PR 批量 API 验证逐文件定位，并检查抛出值和原因都无效时的两条结果。冒烟样例验证原因所在的第 3 行。
- 本地验收绑定到 HEAD `393c97368822743adc109a69f5bae53db7bf98f2` 加当时八项工作区改动。功能提交的 Backend CI #39 两个 job 均通过，详见下文远程记录。


### Day 24 · 异常类型字面量与二十四项冒烟

- 固定规则编号增至十五种。`PY_EXCEPT_LITERAL` 检查 `except` 和 `except*` 直接写出的常量，在字面量所在行报告 `error`。
- 新增 26 项规则用例，源码 API 核对完整响应与 OpenAPI 编号，PR 批量 API 验证逐文件定位。冒烟样例要求异常类型所在的第 4 行报告一条错误。
- 本地验收绑定到 HEAD `6fc49aa0b9a4159fed696cf6ea9b4dfc2b33dc78` 加当时七项工作区改动。功能提交的 Backend CI #41 两个 job 均通过，详见下文远程记录。


### Day 25 · 异常类型元组与二十五项冒烟

- `except` 和 `except*` 的异常类型元组最外层出现多个常量时，分别报告每个元素。响应模型继续使用已有的 `PY_EXCEPT_LITERAL`。
- 源码 API 和 PR 批量测试核对一个文件中两条结果的行号。新增冒烟场景要求第 5、6 行按顺序各返回一条 `error`。
- 本地验收绑定到 HEAD `85d9e557e94c55a55979b6a0efaea61ee211df58` 加当时七项工作区改动。功能提交的 Backend CI #43 两个 job 均通过，详见下文远程记录。

### Day 26 · 异常类型容器字面量与二十六项冒烟

- 固定规则编号增至十六种。`PY_EXCEPT_CONTAINER_LITERAL` 检查异常类型位置的直接容器字面量，报告 `error`。
- 新增 19 项规则用例。源码 API 验证完整响应与 OpenAPI 编号，PR 批量 API 验证逐文件定位。冒烟样例要求列表起始的第 4 行报告一条错误。
- 本地验收绑定到 HEAD `318d4077e076eb61c65d88368e6706ed855667d8` 加当时八项工作区改动。功能提交的 Backend CI #45 两个 job 均通过，详见下文远程记录。

### Day 27 · 抛出容器字面量与二十七项冒烟

- 固定规则编号增至十七种。`PY_RAISE_CONTAINER_LITERAL` 在 `raise` 直接抛出容器字面量时报告 `error`。
- 新增 17 项规则用例。源码 API 核对完整响应，PR 批量 API 核对每个文件的结果，冒烟脚本要求多行列表样例在第 3 行报告一条错误。
- 本地验收绑定到 HEAD `51a42564240f282fbdd7df591ec5a2240cf68f3b` 加当时七项工作区改动。功能提交的 Backend CI #47 两个 job 均通过，详见下文远程记录。

### Day 28 · 异常原因容器字面量与二十八项冒烟

- 固定规则编号增至十八种。`PY_RAISE_CAUSE_CONTAINER_LITERAL` 在 `from` 后直接出现容器字面量时报告 `error`。
- 新增 17 项规则用例。源码 API 核对完整响应，PR 批量 API 核对逐文件结果，冒烟脚本要求多行字典样例在第 3 行报告一条错误。
- 本地验收绑定到 HEAD `8dca21e704088d25748c912829bd76efac73236d` 加当时八项工作区改动。功能提交的 Backend CI #49 两个 job 均通过，详见下文远程记录。

### Day 29 · 可变默认参数推导式与二十九项冒烟

- 扩展已有的 `PY_MUTABLE_DEFAULT`，覆盖直接作为默认值的列表、字典和集合推导式。每个匹配的参数各报告一条 `warning`，定位到默认表达式的起始行。
- 新增 13 项规则用例。源码 API 验证三类推导式的完整响应及生成器表达式的排除边界，PR 批量 API 验证逐文件结果。
- 原字面量样例继续检查第 2 行。新增的多行集合推导式样例检查第 3 行。四个模拟响应反例验证 `python -O` 下也会拒绝漏报和错误的编号、级别或行号。
- 此前本地验收绑定到提交前工作区。功能提交通过 CI #51，详见下文远程记录。

### Day 30 · 异常捕获推导式与三十项冒烟

- 扩展 `PY_EXCEPT_CONTAINER_LITERAL`。`except` 和 `except*` 中直接写出的列表、字典和集合推导式各报告一条 `error`，定位到推导式起始行。原有字面量提示保持原样。
- 规则测试新增 8 项。源码 API 验证三类推导式的完整响应，PR 批量 API 验证逐文件定位和资源释放。
- 保留原有字面量冒烟样例，新增多行字典推导式样例，要求第 4 行报告一条错误。四个反例验证 `python -O` 下脚本也会拒绝漏报和错误的编号、级别或行号。
- 此前本地验收绑定提交前工作区。功能提交通过 CI #53，详见下文远程记录。

### Day 31 · 抛出容器推导式与三十一项冒烟

- 扩展 `PY_RAISE_CONTAINER_LITERAL`，识别 `raise` 直接抛出的列表、字典和集合推导式，在推导式起始行报告 `error`。
- 规则测试新增 7 项。源码 API 验证同一条 `raise` 可同时报告被抛出的推导式和 `from` 后的非法常量。PR 批量 API 验证逐文件结果和资源释放。
- 容器冒烟新增多行集合推导式样例，要求在第 3 行报告一条错误。四个反例核对 `python -O` 下对漏报和错误的编号、级别或行号的检查。
- 本地验收对应提交前工作区。功能提交通过 CI #55，详见下文远程记录。

### Day 32 · 异常原因容器推导式与三十二项冒烟

- 扩展 `PY_RAISE_CAUSE_CONTAINER_LITERAL`，识别 `raise ... from` 后直接使用的列表、字典和集合推导式，在原因表达式起始行报告 `error`。
- 规则测试核对三类推导式的定位、合法异常原因，以及抛出的值和原因同时有问题时的独立报告。源码 API 核对完整响应，PR 批量 API 核对逐文件结果及资源关闭。
- 容器冒烟新增多行字典推导式样例，要求第 3 行报告一条错误。四个反例验证 `python -O` 下仍能拒绝漏报和错误的编号、级别或行号。
- 本地验收对应提交前工作区。功能提交通过 CI #57，详见下文远程记录。

### Day 33 · 异常类型生成器表达式与三十三项冒烟

- 新增 `PY_EXCEPT_GENERATOR_EXPRESSION`。直接写在 `except` 或 `except*` 后的生成器表达式会在其起始行报告 `error`。响应模型和 OpenAPI 枚举包含该规则编号。
- 新增 15 项规则测试，核对两种捕获语法、定位、匹配边界、与其他规则共存及源码不执行。源码 API 核对完整响应，PR 批量 API 核对逐文件结果和资源关闭。
- HTTP 冒烟新增多行 `except*` 样例，要求第 4 行报告一条错误。四个反例验证 `python -O` 下对漏报、错误编号、级别和行号的处理。
- 本地验收对应提交前工作区。功能提交通过 CI #59，详见下文远程记录。

### Day 34 · 抛出生成器表达式与三十四项冒烟

- 新增 `PY_RAISE_GENERATOR_EXPRESSION`。直接传给 `raise` 的生成器表达式在起始行报告 `error`，响应模型和 OpenAPI 枚举也包含该编号。
- 规则测试覆盖单行和多行定位、异常构造器参数、裸 `raise`、`from` 的匹配边界及源码不执行。源码 API 核对完整响应，PR 批量 API 核对逐文件结果与资源关闭。
- HTTP 冒烟新增多行 `raise` 样例，要求在第 3 行报告一条错误。四个反例核对 `python -O` 下对漏报、错误编号、级别和行号的处理。
- Windows、Debian 和本机运行镜像已完成验收。功能提交通过 CI #61，详见远程记录。

### Day 35 · 异常原因使用生成器表达式与三十五项冒烟

- 新增 `PY_RAISE_CAUSE_GENERATOR_EXPRESSION`，识别 `raise ... from` 后直接出现的生成器表达式。响应模型和 OpenAPI 枚举包含该编号。
- 规则测试覆盖单行与多行定位、构造器参数和 `from None` 的边界，并核对抛出值和异常原因同时命中时各自报告。源码 API 和 PR 批量 API 验证完整响应。
- HTTP 冒烟新增多行异常原因样例，要求在第 3 行报告一条 `error`。四个反例核对 `python -O` 下对漏报、错误编号、级别和行号的处理。
- Windows、Debian 和本机运行镜像均已完成验收。功能提交通过 CI #63，详见下文的远程记录。

### Day 36 · 直接抛出 f-string 与三十六项冒烟

- 新增 `PY_RAISE_FSTRING`，识别 `raise` 直接抛出的 f-string。响应模型和 OpenAPI 枚举包含该编号。
- 规则和 API 测试核对单行、多行的完整响应、合法异常构造器及与既有规则的组合。PR 批量测试同时核对逐文件结果和响应关闭。
- 本机容器冒烟新增多行 f-string 样例，要求在第 3 行报告一条 `error`。四个反例核对 `python -O` 下对漏报、错误编号、错误级别和错误行号的处理。
- Windows、Debian 和本机运行镜像验收均通过。功能提交通过 CI #65，详见下文远程记录。

### Day 37 · 异常原因使用 f-string 与三十七项冒烟

- 新增 `PY_RAISE_CAUSE_FSTRING`，检查 `from` 后直接使用的 f-string。响应模型和 OpenAPI 枚举包含该编号。
- 规则和 API 测试核对多行定位、合法异常原因，以及同一条语句的抛出值和原因同时命中时的结果。PR 批量测试逐文件核对响应和资源释放。
- HTTP 冒烟新增多行异常原因样例，要求在第 3 行报告一条 `error`。四个反例覆盖 `python -O` 下的漏报、错误编号、错误级别和错误行号。
- Windows、Debian 和本机容器的验收结果见提交前记录。功能提交通过 CI #67，详见下文远程记录。

### Day 38 · 异常类型使用 f-string 与三十八项冒烟

- 新增 `PY_EXCEPT_FSTRING`，检查直接作为 `except` 或 `except*` 异常类型的 f-string。响应模型和 OpenAPI 枚举包含该编号。
- 源码 API 覆盖普通与星号处理器的完整响应，PR 批量 API 核对三个文件的独立结果和上游响应关闭。
- 冒烟新增多行 `except*` 样例，要求在第 4 行报告一条 `error`。Windows、Debian 和本机运行镜像均已通过验收。功能提交通过 CI #69，详见下文远程记录。

### Day 39 · 异常类型元组中的 f-string 与三十九项冒烟

- `except` 和 `except*` 都会检查元组最外层的每个元素。多个 f-string 即使写在同一行，也会分别报告。
- 源码审查接口保留混合出现的常量和 f-string 各自的规则编号。PR 批量审查按文件返回问题，行号从各文件开头算起。
- 新增的 HTTP 检查要求第 5、6 行各返回一条 `PY_EXCEPT_FSTRING` 错误。原有 38 项的顺序和检查条件保持不变。本机容器和 CI #71 均通过全部 39 项检查。

### Day 40 · 异常类型元组中的容器与四十项冒烟

- `except` 和 `except*` 现在也检查异常类型元组最外层的列表、字典和集合，包括字面量和推导式。每个命中的元素单独报告，行号指向该元素的起始行。
- 当容器、常量和 f-string 写在同一个元组的同一行时，审查结果按这些元素的书写顺序排列，保留各自的规则编号。
- 新增第 16 项 HTTP 检查，验证列表字面量和多行集合推导式分别在第 5、6 行报告错误。原有 39 项检查的相对顺序和断言保持不变。本机容器和 CI #73 均通过全部 40 项检查。

### Day 41 · 异常类型元组中的生成器表达式与四十一项冒烟

- `except` 和 `except*` 都会检查异常类型元组的最外层元素。每个直接出现的生成器表达式各报告一条 `error`，包括同一行出现多次的情况。
- 当生成器表达式与常量、f-string 或容器写在同一行时，审查器按元组中的书写顺序报告这些元素。PR 批量审查分别计算每个文件的问题数和行号。
- 新增第 18 项 HTTP 检查，验证两个生成器表达式的起始行。原有 40 项检查的相对顺序和断言保持不变。本机容器和 CI #75 均通过全部 41 项检查。

### Day 42 · 异常类型元组中的布尔表达式与四十二项冒烟

- `except` 和 `except*` 都会检查异常类型元组的最外层元素。每个直接使用 `and` 或 `or` 的元素各报告一条 `warning`，定位到该表达式的起始行。
- 同一行有多个问题时，按元组元素的书写顺序报告。直接把布尔表达式用作整个异常类型时，仍只报告一次，行号指向 `except` 或 `except*`。
- 第 10 项 HTTP 检查验证元组中的两个表达式分别定位到第 5、7 行。原有 41 项检查保留原来的相对顺序和断言。本机容器和 CI #77 均通过全部 42 项检查。

### Day 43 · 异常类型中的带符号数字与四十三项冒烟

- 在 `except` 和 `except*` 中，单个 `+` 或 `-` 直接作用于整数、浮点数或虚数时，审查器会报告一条 `PY_EXCEPT_LITERAL` 错误。异常类型元组的最外层元素也适用这条规则。
- 数字与符号分行书写时，行号指向符号。同一行有多个问题时，按元组元素的书写顺序报告。
- 新增的第 13 项 HTTP 检查要求第 3、8、9 行各有一条错误。原有 42 项检查的相对顺序和断言保持不变。本机容器和 CI #79 均通过全部 43 项检查。

### Day 44 · 直接抛出带符号数字与四十四项冒烟

- `PY_RAISE_LITERAL` 现在也检查带一个正号或负号的整数、浮点数和虚数。即使符号、数字与 `raise` 分行书写，错误也定位到 `raise` 所在行。
- 抛出的值和 `from` 后的异常原因分开检查。`raise +2 from "cause"` 会先报告数字错误，再报告异常原因错误。`from None` 合法。
- 新增的第 23 项 HTTP 检查要求恰好三条错误，行号依次为 2、6、7。原有 43 项检查的相对顺序和断言保持不变。本机容器和 CI #81 均通过全部 44 项检查。

### Day 45 · 异常原因中的带符号数字与四十五项冒烟

- `PY_RAISE_CAUSE_LITERAL` 也检查 `from` 后带一个正号或负号的整数、浮点数和虚数。符号和数字分行时，错误定位到符号所在行。
- `raise -2 from +2.5` 会依次报告 `PY_RAISE_LITERAL` 和 `PY_RAISE_CAUSE_LITERAL`。合法的 `from None` 和 `from LookupError(-1)` 不触发异常原因常量规则。
- 新增的第 29 项 HTTP 检查同时验证三处错误和三处不应命中的写法。原有 44 项检查的相对顺序和断言保持不变。本机容器和 CI #83 均通过全部 45 项检查。

### Day 46 · 异常元组中的广泛捕获与四十六项冒烟

- Day 15 已支持直接捕获 `Exception` 或 `BaseException` 后仅执行 `pass`。现在也检查异常类型元组的最外层元素，适用于 `except` 和 `except*`。
- 每个符合条件的分支只报告一条警告。即使元组里有两个 `Exception`，也只标出该分支开始的那一行。其他规则仍可独立报告问题。
- 新增的第 9 项 HTTP 检查要求恰好两条警告，分别在第 5、11 行。原有 45 项检查保留相对顺序和断言，原第 9 至 45 项顺延为第 10 至 46 项。本机容器和 CI #85 均通过全部 46 项检查。

### Day 47 · 复用 PR 来源分支信息的校验结果

- GitHub 返回的 `head` 描述 PR 的来源分支和提交。客户端检查其中的分支名 `ref` 和提交标识 `sha`。概览仍只返回原有 14 个字段。
- 单文件和批量审查还要确认来源仓库 `head.repo` 可公开读取。校验失败就关闭 PR 响应，不再请求文件。成功时，读取 N 个文件仍需 1 次 PR 查询和 N 次文件请求。

### Day 48 · 通过容器端口验证公开 PR

- 使用同一个公开 PR 核对四个接口的完整响应。概览、单文件和批量审查返回的头提交 SHA 一致。
- 这次实网验收独立于日常的 46 项 HTTP 冒烟检查，未改动接口、脚本或 CI 工作流。

### Day 49 · 验证 Windows 原生服务访问 GitHub

- 通过本机回环地址请求与 Day 48 相同的公开 PR，核对概览、文件列表、单文件审查和批量审查的响应。
- 分别记录网络超时和匿名限流。应用保持直连、证书校验和原有超时设置，未改动接口或 CI。

以上为已有功能、配置与已完成的验收。后面的“下一阶段计划”尚未实施。

## 项目结构

```text
RepoPilot/
├── .github/
│   └── workflows/
│       └── backend-ci.yml
├── AGENTS.md
├── .gitignore
├── README.md
└── backend/
    ├── Dockerfile
    ├── .dockerignore
    ├── requirements.txt
    ├── requirements-dev.txt
    ├── pyproject.toml
    ├── locks/
    │   ├── windows-py314-runtime.txt
    │   ├── windows-py314-dev.txt
    │   ├── linux-py312-runtime.txt
    │   └── linux-py312-dev.txt
    ├── app/
    │   ├── __init__.py
    │   ├── main.py
    │   ├── schemas.py
    │   ├── github_client.py
    │   ├── reviewer.py
    │   └── rules.py
    ├── scripts/
    │   └── smoke_http.py
    └── tests/
        ├── test_api.py
        ├── test_github_schemas.py
        ├── test_github_client.py
        ├── test_github_api.py
        ├── test_github_file_schemas.py
        ├── test_github_file_client.py
        ├── test_github_file_api.py
        ├── test_github_pull_request_schemas.py
        ├── test_github_pull_request_client.py
        ├── test_github_pull_request_api.py
        ├── test_github_pull_request_files_schemas.py
        ├── test_github_pull_request_files_client.py
        ├── test_github_pull_request_files_api.py
        ├── test_github_pull_request_file_review_schemas.py
        ├── test_github_pull_request_file_review_client.py
        ├── test_github_pull_request_file_review_api.py
        ├── test_github_pull_request_batch_file_review_schemas.py
        ├── test_github_pull_request_batch_file_review_client.py
        ├── test_github_pull_request_batch_file_review_api.py
        ├── test_smoke_http.py
        ├── test_mutable_default_rule.py
        ├── test_broad_except_pass_rule.py
        ├── test_except_boolean_operator_rule.py
        ├── test_except_literal_rule.py
        ├── test_except_fstring_rule.py
        ├── test_except_container_literal_rule.py
        ├── test_except_generator_expression_rule.py
        ├── test_assert_tuple_rule.py
        ├── test_raise_literal_rule.py
        ├── test_raise_fstring_rule.py
        ├── test_raise_container_literal_rule.py
        ├── test_raise_generator_expression_rule.py
        ├── test_raise_cause_literal_rule.py
        ├── test_raise_cause_fstring_rule.py
        ├── test_raise_cause_container_literal_rule.py
        ├── test_raise_cause_generator_expression_rule.py
        ├── test_literal_identity_rule.py
        ├── test_duplicate_dict_string_key_rule.py
        ├── test_finally_return_rule.py
        ├── test_finally_loop_control_rule.py
        └── test_reviewer.py
```

- `AGENTS.md`：记录项目范围和编程协作规则。
- `.gitignore`：告诉 Git 哪些文件不需要纳入版本管理。
- `README.md`：介绍项目、目录结构及使用方式。
- `.github/workflows/backend-ci.yml`：定义独立的 Backend checks 和 Docker checks，Day 9、Day 10 与 Day 11 的历史结果分别绑定 CI #9、CI #11 和 CI #14 的完整提交 SHA。后续提交运行其自身版本的脚本并单独验收。
- `backend/Dockerfile`：定义固定 Linux 基础镜像、严格运行锁安装、非 root 用户和默认 Uvicorn 启动命令。
- `backend/.dockerignore`：以允许列表限制 `backend` 构建上下文，排除虚拟环境、测试、缓存及其他无关输入。
- `backend/requirements.txt`：维护 FastAPI、Uvicorn 和 HTTPX 三项运行直接依赖的版本范围，是生成运行锁的输入。
- `backend/requirements-dev.txt`：通过 `-r requirements.txt` 引入运行声明，再维护 pytest、Ruff、mypy、pytest-cov 和测试客户端 httpx2 的版本范围，是生成开发锁的输入。
- `backend/locks/windows-py314-runtime.txt`、`windows-py314-dev.txt`：Windows AMD64 / CPython 3.14.6 的完整运行、开发依赖及哈希。
- `backend/locks/linux-py312-runtime.txt`、`linux-py312-dev.txt`：Debian 12 / x86_64 / CPython 3.12.16 的完整运行、开发依赖及哈希；其中开发锁也已作为 Backend CI #5 的 Ubuntu 安装入口通过验收。
- `backend/pyproject.toml`：保存 Ruff、pytest 和 mypy 配置；覆盖率通过 pytest 命令行参数启用。
- `backend/app/__init__.py`：将 `app` 目录标识为 Python 包，便于导入其中的模块。
- `backend/app/main.py`：FastAPI 应用入口，负责接收请求和组织响应。
- `backend/app/schemas.py`：请求和响应模型、仓库 URL、相对 Python 文件路径、严格 PR 编号、文件列表页码和批量路径列表验证；PR 文件审查响应记录来源仓库、提交 SHA 及嵌套审查结果。
- `backend/app/github_client.py`：GitHub 同步 HTTP 客户端、元数据七字段映射、受限文件读取与解码、受限 PR 概览及十四字段映射、单页 PR 文件元数据读取、按 PR 头提交读取单文件或 1–3 个批量文件、客户端异常和连接生命周期管理。
- `backend/app/reviewer.py`：解析源码、处理解析异常、调用规则收集器，并对结果排序。
- `backend/app/rules.py` 在一次 AST 遍历中收集问题。`check_except_type_elements` 按书写顺序检查异常类型中的布尔表达式、常量、带符号数字、f-string、容器和生成器表达式。异常类型、直接抛出的值、异常原因和字面量身份比较共用 `_is_signed_number_literal` 判断带符号数字。`reviewer.py` 在解析阶段处理语法错误。
- `backend/scripts/smoke_http.py` 仅用标准库从宿主机访问回环地址，等待服务就绪并检查 46 项 HTTP 行为，覆盖八个业务路由的 OpenAPI 定义、源码审查和四种非法 PR 输入。显式检查在 `python -O` 下仍会运行。
- `backend/tests/test_api.py` 的 99 项用例核对源码审查接口、24 种规则编号、输入边界和源码不执行，并检查同一行的多条问题是否按预期顺序完整返回。
- `backend/tests/test_github_schemas.py`：验证仓库 URL 安全规则及请求、响应模型。
- `backend/tests/test_github_client.py`：使用模拟响应验证请求目标、超时配置、上游错误、数据校验及连接关闭。
- `backend/tests/test_github_api.py`：验证仓库元数据路由、错误映射、依赖覆盖清理、实际依赖生命周期及原有接口兼容性。
- `backend/tests/test_github_file_schemas.py`：验证文件路径字符、长度、原始值保留，以及文件审查请求和嵌套响应模型。
- `backend/tests/test_github_file_client.py`：使用模拟传输和可追踪字节流验证文件读取、大小边界、Base64/UTF-8 解码、错误分类及流关闭。
- `backend/tests/test_github_file_api.py`：使用真实客户端和审查器搭配模拟上游，验证文件路由衔接、输入验证、错误映射、源码不执行、资源释放及旧接口回归。
- `backend/tests/test_github_pull_request_schemas.py`：离线验证严格编号、URL 原值保留、十四字段类型与必填约束、Unicode、SHA 和序列化。
- `backend/tests/test_github_pull_request_client.py`：用 MockTransport 和可追踪响应流验证单次固定请求、身份映射、1 MiB 边界、状态分类、编码和资源释放。
- `backend/tests/test_github_pull_request_api.py`：用真实应用、客户端及模拟上游验证 PR 路由、七类固定错误、422 脱敏、非预期异常、生产依赖生命周期和八路由 OpenAPI。
- `backend/tests/test_github_pull_request_files_schemas.py`：离线验证严格页码、默认值、单页长度、文件元数据类型与序列化。
- `backend/tests/test_github_pull_request_files_client.py`：用未预读的模拟流验证一次固定请求、1 MiB 限制、元数据映射、错误脱敏和响应关闭。
- `backend/tests/test_github_pull_request_files_api.py`：用真实应用、客户端及模拟上游验证文件列表路由、八路由 OpenAPI、七类错误、生产依赖关闭及非预期异常。
- `backend/tests/test_github_pull_request_file_review_schemas.py`：160 项离线用例验证三字段请求、六字段响应、严格类型、路径、SHA、必填字段及嵌套审查模型。
- `backend/tests/test_github_pull_request_file_review_client.py` 的 115 项离线用例验证两阶段固定请求、`head` 校验、公开来源仓库、固定提交、大小与解码限制、错误分类和响应关闭。
- `backend/tests/test_github_pull_request_file_review_api.py`：63 项离线用例验证真实客户端与审查器衔接、十类固定错误、源码不执行、生产依赖关闭及八路由 OpenAPI。
- `backend/tests/test_github_pull_request_batch_file_review_schemas.py`：151 项离线用例验证严格列表、数量、唯一性、顺序、三字段请求、五字段响应与嵌套文件结果。
- `backend/tests/test_github_pull_request_batch_file_review_client.py` 的 158 项离线用例验证一次 PR 查询、`head` 校验、同一来源与 SHA 的顺序读取、失败即停止、大小与解码边界、固定异常及资源关闭。
- `backend/tests/test_github_pull_request_batch_file_review_api.py` 的 123 项离线用例核对整批下载后才审查、逐文件问题数与行号、十类错误、源码不执行、依赖关闭和八路由兼容性。下载失败时不会调用审查器或返回部分结果。
- `backend/tests/test_smoke_http.py` 的 274 项测试使用标准库回环服务和真实脚本子进程，核对 46 项请求的顺序、错误响应、问题计数及多行定位。测试也覆盖 `python -O` 下的失败退出、服务线程退出和端口释放。
- `backend/tests/test_except_fstring_rule.py` 的 34 项用例覆盖直接使用的 f-string、元组最外层元素、同一行多次命中及插值不执行，也验证元组成员是包含 f-string 的列表时只报告该列表。
- `backend/tests/test_raise_cause_literal_rule.py` 的 33 项用例覆盖非法常量、带符号数字、跨行符号定位、合法的 `from None`、同一条 `raise` 的两种问题及源码不执行。
- `backend/tests/test_raise_cause_fstring_rule.py` 用 14 项用例核对 f-string 的起始行、合法原因、两处命中时的顺序及插值不执行。
- `backend/tests/test_raise_cause_container_literal_rule.py` 用 23 项用例验证原因容器的四类字面量和三类推导式、起始行、合法边界及抛出值和原因各自报告。
- `backend/tests/test_raise_cause_generator_expression_rule.py` 用 14 项用例核对匹配范围、起始行、两条生成器规则共存及源码不执行。
- `backend/tests/test_raise_literal_rule.py` 的 33 项用例覆盖直接常量、带符号数字、跨行定位、裸 `raise`、异常原因的独立检查和源码不执行。
- `backend/tests/test_raise_fstring_rule.py` 用 11 项用例核对表达式起始行、无插值写法、异常构造器边界、与既有规则共存以及插值不执行。
- `backend/tests/test_raise_container_literal_rule.py` 用 22 项用例验证抛出的容器字面量及推导式，覆盖匹配边界、起始行、异常原因的独立检查及源码不执行。
- `backend/tests/test_raise_generator_expression_rule.py` 用 12 项用例核对直接抛出生成器时的匹配边界、行号、独立的异常原因规则及源码不执行。
- `backend/tests/test_assert_tuple_rule.py`：15 项用例覆盖直接元组、多行定位、可能为空的星号展开、结果排序，以及元组元素不被执行。
- `backend/tests/test_except_literal_rule.py` 的 59 项用例验证两种异常捕获语法、直接常量、带符号数字、元组最外层元素、跨行定位、同一行的报告顺序和源码不执行。
- `backend/tests/test_except_container_literal_rule.py` 的 44 项用例覆盖直接使用的容器和异常类型元组最外层的容器，核对字面量与推导式的提示、行号、混合顺序、匹配边界及源码不执行。
- `backend/tests/test_except_generator_expression_rule.py` 的 28 项用例覆盖生成器表达式直接充当异常类型或元组元素的情况，核对两种捕获语法、多行定位、同一行的报告顺序、匹配边界和源码不执行。
- `backend/tests/test_except_boolean_operator_rule.py` 的 27 项用例覆盖 `except`、`except*` 的直接写法和元组写法，检查多行定位、同一行的报告顺序、嵌套表达式的边界及源码不执行。
- `backend/tests/test_mutable_default_rule.py`：59 项用例覆盖普通函数、异步函数和 lambda 中的列表、字典及集合字面量和推导式，并验证参数位置、匹配边界、行号、排序、序列化及默认表达式不被执行。
- `backend/tests/test_broad_except_pass_rule.py` 的 59 项用例覆盖直接名称、元组最外层名称、同一分支只提醒一次、多行定位、普通和星号处理器、名称遮蔽及排除项，也检查多条规则共存时的排序、严格模型、序列化和源码不执行。
- `backend/tests/test_literal_identity_rule.py`：77 项用例验证字面量类型、单层正负号、链式与嵌套比较、计数、排序、严格模型及源码不执行。
- `backend/tests/test_duplicate_dict_string_key_rule.py`：21 项用例验证重复次数、同值的不同写法、大小写、嵌套字典、行号和源码不执行。
- `backend/tests/test_finally_return_rule.py`：14 项用例验证普通和异步函数、`except*`、多条直接返回、嵌套边界、行号排序及源码不执行。
- `backend/tests/test_finally_loop_control_rule.py`：11 项用例验证两种直接跳转、`async for`、`except*`、嵌套边界、与返回规则共存及源码不执行。
- `backend/tests/test_reviewer.py`：直接验证审查器的输出顺序、行号及不执行源码的约定。

## 环境准备

依赖分为两层：`requirements.txt` / `requirements-dev.txt` 维护直接依赖的版本范围；`locks/` 中四份锁固定各目标环境的完整直接、间接依赖及哈希。**复现已验证环境时安装对应锁文件**，范围声明用于维护和重新解析，不作为当前 CI 的项目依赖安装入口。

| 文件（相对于 `backend`） | 职责与目标 |
| --- | --- |
| `requirements.txt` | 三项运行直接依赖的版本范围：`fastapi`、`uvicorn[standard]`、`httpx` |
| `requirements-dev.txt` | 引入运行声明，再添加 `pytest`、`ruff`、`mypy`、`pytest-cov`、`httpx2` 五项开发直接依赖 |
| `locks/windows-py314-runtime.txt` | Windows AMD64 / CPython 3.14.6，仅运行服务，22 个锁定包 |
| `locks/windows-py314-dev.txt` | 同一 Windows 目标，包含运行依赖和开发工具，39 个锁定包 |
| `locks/linux-py312-runtime.txt` | Debian 12 / x86_64 / glibc 2.36 / CPython 3.12.16，仅运行服务，23 个锁定包 |
| `locks/linux-py312-dev.txt` | 同一 Debian 目标，包含运行依赖和开发工具，39 个锁定包；同锁已通过 Backend CI #5 的 Ubuntu 24.04.5 / Python 3.12.16 x64 开发环境验收 |

Linux 锁在实际 Debian 容器中生成并验证。基础镜像完整摘要为：

```text
python@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
```

Ruff 和 mypy 的目标版本仍是 Python 3.12。静态检查配置不会自动切换解释器，也不代表任意 Python 版本或 Linux 发行版均已验证。安装前先确认解释器版本、架构与所选锁匹配。Ubuntu 24.04 / x64 / Python 3.12.16 开发环境已有独立的 Backend CI #5 结果，并非由 Debian 验收推导；该结果不覆盖 Ubuntu 纯运行锁的独立新环境。

### Windows PowerShell：CPython 3.14.6 / AMD64

从项目根目录进入 `backend`；已在该目录则不必再次进入。以下示例要求当前 `python` 已指向 **CPython 3.14.6 / AMD64**，先检查输出，版本或架构不符时不要继续按本示例安装。

```powershell
Set-Location backend
python --version
python -c "import platform; print(platform.machine())"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: --index-url https://pypi.org/simple pip==26.1.2
```

`.venv` 是独立虚拟环境。已有 `.venv` 时不要覆盖；要重新验证依赖分离，应另选干净目录创建环境。下面按用途**只选择一条安装命令**，运行环境与开发环境的隔离验收使用两个全新环境：

```powershell
# 开发：包含运行依赖、测试和质量工具
.\.venv\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: --index-url https://pypi.org/simple -r locks/windows-py314-dev.txt
```

```powershell
# 仅运行服务：在独立的全新环境中选择运行锁
.\.venv\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: --index-url https://pypi.org/simple -r locks/windows-py314-runtime.txt
```

这里是 `.\.venv`，不是 `..venv`。命令显式指定解释器，不需要激活；如需交互使用，可执行 `.\.venv\Scripts\Activate.ps1`，完成后用 `deactivate` 退出，无需为这些显式命令修改系统执行策略。

### Debian Linux：CPython 3.12.16 / x86_64

以下命令在上述 Debian 目标的 `backend` 目录执行，先确认 `python3.12` 实际为 **3.12.16 / x86_64**。与 Windows 一样，不覆盖已有 `.venv`，不同用途使用各自干净环境。

```bash
python3.12 --version
python3.12 -c 'import platform; print(platform.machine())'
python3.12 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: --index-url https://pypi.org/simple pip==26.1.2
```

按用途只选择以下一条安装命令：

```bash
# 开发环境
.venv/bin/python -m pip install --require-hashes --only-binary=:all: --index-url https://pypi.org/simple -r locks/linux-py312-dev.txt
```

```bash
# 独立的纯运行环境
.venv/bin/python -m pip install --require-hashes --only-binary=:all: --index-url https://pypi.org/simple -r locks/linux-py312-runtime.txt
```

`--require-hashes` 校验安装文件的哈希，`--only-binary=:all:` 要求使用 wheel（可直接安装的发行文件），不回退到源码构建。**向已有开发环境安装运行锁不会自动卸载开发包**，因此不能据此证明纯运行环境可用。安装后用对应虚拟环境的 `python -m pip check` 检查依赖兼容性。

HTTPX 用于生产 GitHub 客户端，保留在运行声明；pytest、Ruff、mypy、pytest-cov、httpx2 属于开发声明。安装开发锁会包含运行依赖，但不把开发工具变成服务的运行依赖。各环境实际安装记录见下文；本批文档同步未安装、升级或卸载任何包，也未创建虚拟环境。

### 锁文件维护

修改直接依赖时，先改对应范围声明，再在各自目标环境重新解析；先生成运行锁，再生成受运行锁约束的开发锁，并核对共有版本一致。保留 `uvicorn[standard]` 选中的平台依赖，使用哈希和仅 wheel 安装检查，再在全新环境实际安装、验证。不要把 Windows 锁直接用作 Linux 安装输入。

工具版本、生成约束、`pip-compile --generate-hashes --strip-extras` 和安装预演方式详见各锁文件头。文件头描述生成批次的条件，后续实际安装验收另列于下文。生成和预演不等于运行验收；维护时不在 CI 中重新生成锁，也不只修改版本而保留旧哈希。

各包的用途：

- `fastapi`：用于编写后端 HTTP 接口。
- `uvicorn`：用于运行 FastAPI 应用的服务器。
- `httpx`：GitHub 查询功能实际使用的同步 HTTP 客户端。
- `pytest`：用于发现和运行自动化测试。
- `ruff`：检查本项目源码的代码质量和格式，不参与 API 对提交源码的审查。
- `mypy`：在运行前检查参数、返回值等类型是否一致，不替代 API 收到请求时的输入校验。
- `pytest-cov`：为 pytest 提供覆盖率统计和报告。
- `httpx2`：Starlette `TestClient` 当前优先使用的客户端，安装后无需修改原有 `TestClient` 导入。参见 [Starlette 官方说明](https://starlette.dev/testclient/)。

## 运行后端

在 `backend` 目录执行。Windows PowerShell：

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Linux：

```bash
.venv/bin/python -m uvicorn app.main:app --reload
```

`app.main:app` 表示加载 `app/main.py` 中名为 `app` 的对象；`--reload` 用于开发时自动重新加载代码。按 `Ctrl+C` 停止服务。

启动成功后可访问：

- 健康检查：`http://127.0.0.1:8000/health`
- 可交互的接口文档：`http://127.0.0.1:8000/docs`

打开 `/docs` 不会自动请求 GitHub；在页面提交合法的仓库元数据、默认分支文件审查、PR 概览、PR 文件列表或 PR 头提交文件审查请求会触发真实上游请求。非法输入在验证阶段拒绝，例如 PR 编号 `0` 返回 422，不调用 PR 查询方法；这不表示框架一定不会先构造依赖客户端。上面是保留的开发启动说明，本批没有执行。Day 5 最小实网验收采用进程内接口流程，当时没有启动监听服务；后续本机及容器 HTTP 验收分别记录于下文。

### Windows 本地监听验收：手动复用示例

以下仅为手动启动参考，没有在本批执行，也不是第一批自动验收脚本的逐字重现。先使用版本已核实的 **Windows AMD64 / CPython 3.14.6** 创建独立新运行环境，按“环境准备”从 `locks/windows-py314-runtime.txt` 严格安装，固定 pip 26.1.2，并完成逐包核对和 `pip check`。已有开发环境不能代替纯运行环境。

把下面三个示例路径替换为实际存在的绝对路径：`$runtimePython` 指向新运行环境的解释器，`$backendDir` 指向真实项目的 `backend`，`$listenWorkDir` 是专用临时工作目录。不要依赖默认 `python`，也不要覆盖旧 `.venv`。

```powershell
# 以下均为路径占位示例，须先替换，不能直接照搬运行。
$runtimePython = 'C:\path\to\new-runtime\Scripts\python.exe'
$backendDir = 'C:\path\to\RepoPilot\backend'
$listenWorkDir = 'C:\path\to\http-check-workdir'

& $runtimePython -B -c "import sys, platform; print(sys.version); print(platform.machine())"
# 确认输出为 CPython 3.14.6 / AMD64 后再启动。
Set-Location -LiteralPath $listenWorkDir
& $runtimePython -B -m uvicorn app.main:app --app-dir $backendDir --host 127.0.0.1 --port 0 --workers 1
```

`-B` 避免生成 Python 字节码缓存；`--app-dir` 让 Uvicorn 从指定应用目录加载 `app.main:app`。此方式不启用 reload，使用一个服务进程。`--port 0` 由操作系统分配空闲端口，必须从 `Uvicorn running on http://127.0.0.1:<实际端口>` 日志读取，不能沿用某次历史端口。

保持启动窗口运行，可在另一个 PowerShell 窗口核对当前监听信息；下面也只是手动检查示例，本批未执行：

```powershell
$actualPort = [int](Read-Host '输入本次启动日志中的实际端口')
Get-NetTCPConnection -State Listen -LocalPort $actualPort |
    Select-Object LocalAddress, LocalPort, OwningProcess
```

确认地址为 `127.0.0.1`，并将 `OwningProcess` 与 Uvicorn 日志中的实际服务 PID 对照，再核对其进程路径及父子关系，确认属于本次启动。Windows 虚拟环境的启动器 PID 与实际监听 PID 可能不同，不能只比较启动器 PID。

手动前台启动可先尝试 `Ctrl+C` 关闭；这是操作说明，不是下文自动验收实际使用的停止方式。停止后仍需确认本次启动器和实际服务进程已退出，原监听不再由它们占用。必要时仅处理已确认归属本次启动的 PID，不按 Python/Uvicorn 名称批量结束进程，也不要求修改执行策略或防火墙。

旧项目 `.venv` 曾出现启动退出 `103`，原因仍未定位。Day 7 验收使用全新环境，没有通过修改配置修复旧环境；本示例也不要求使用或修复它。

## 使用 Docker 运行后端（PowerShell）

以下是可复用的手动示例，**本批只审阅文档，没有执行这些命令**。先确认 Docker Desktop 的 `desktop-linux` 引擎可用，在同一个 PowerShell 窗口按顺序操作，并替换路径占位符。镜像仅在本地构建和使用，本项目没有发布可供公共拉取的应用镜像。

构建上下文是 Docker 可以读取的输入目录，**必须使用 `backend`，不能使用仓库根目录**。Dockerfile 采用“环境准备”中记录的固定基础镜像摘要，目标为 Debian 12 / Linux AMD64 / CPython 3.12.16。它创建 `/opt/venv`，固定 pip 26.1.2，从官方 PyPI 以哈希校验、仅 wheel 的方式安装 `locks/linux-py312-runtime.txt` 并执行 `pip check`；不安装开发锁或 pip-tools。

`.dockerignore` 使用允许列表，只放行 Dockerfile、.dockerignore、Linux 运行锁和 `app` 中的 Python 源码及必要包目录，排除虚拟环境、测试、缓存、字节码、.env、Git 数据及其他锁文件。镜像只复制 `app` 源码，工作目录为 `/app`，运行用户为 `10001:10001`；依赖和服务均显式使用 `/opt/venv/bin/python`。**主机源码不会自动同步进镜像；修改后需要重新构建。**

### 构建本地镜像

```powershell
$repoDir = 'C:\path\to\RepoPilot'  # 替换为真实项目绝对路径
$backendDir = Join-Path $repoDir 'backend'
$imageTag = 'repopilot-local:day8-' + [guid]::NewGuid().ToString('N')
$containerName = 'repopilot-http-' + [guid]::NewGuid().ToString('N')

docker --context desktop-linux buildx build --platform linux/amd64 --load --progress plain `
    --tag $imageTag --file (Join-Path $backendDir 'Dockerfile') $backendDir
if ($LASTEXITCODE -ne 0) { throw '构建失败，先检查日志，不继续启动容器。' }

$imageId = docker --context desktop-linux image inspect --format '{{.Id}}' $imageTag
if ($LASTEXITCODE -ne 0) { throw '无法读取已构建的本地镜像。' }
$imageId = $imageId.Trim()
```

`--platform linux/amd64` 指定目标平台，`--load` 将 buildx 构建结果加载到本地镜像存储。示例使用唯一标签，避免覆盖其他镜像；`$imageId` 是本机镜像标识，不是可从公共仓库直接拉取的镜像地址。Dockerfile 两处安装命令的 `--timeout 60 --retries 2` 用于下载等待和内部重试，不是整个构建最多耗时 60 秒；保持官方 PyPI 和 TLS 校验。

### 启动默认服务并读取动态端口

```powershell
$containerId = docker --context desktop-linux run --pull=never --detach `
    --name $containerName --network bridge --publish 127.0.0.1::8000/tcp $imageId
if ($LASTEXITCODE -ne 0) { throw '启动失败，先按本次唯一名称核查容器和日志，不重复启动。' }
$containerId = $containerId.Trim()
if ($containerId -notmatch '^[a-f0-9]{64}$') { throw '未获得明确的本批容器 ID。' }

docker --context desktop-linux port $containerId 8000/tcp
$portJson = docker --context desktop-linux container inspect `
    --format '{{json .NetworkSettings.Ports}}' $containerId
if ($LASTEXITCODE -ne 0) { throw '端口核对失败，保留本批容器 ID 以便收集日志和清理。' }
$portMap = $portJson | ConvertFrom-Json
$bindings = @($portMap.'8000/tcp')
if ($bindings.Count -ne 1 -or $bindings[0].HostIp -ne '127.0.0.1') {
    throw '端口映射不符合预期，先收集日志并停止本批容器。'
}
$actualPort = [int]$bindings[0].HostPort
$baseUrl = 'http://127.0.0.1:' + $actualPort
$baseUrl
docker --context desktop-linux logs --timestamps $containerId
```

没有覆盖镜像的用户、工作目录或 CMD，也没有挂载项目。默认命令使用 `/opt/venv/bin/python -B -m uvicorn app.main:app`，在容器内监听 `0.0.0.0:8000`，仅一个 worker，不启用 reload。宿主机只发布到 `127.0.0.1`，空的宿主机端口部分由 Docker 动态分配；必须读取本次映射，不能固定使用历史端口。

`EXPOSE 8000` 只是镜像中的端口声明，**不等于发布宿主机端口**；实际发布由 `--publish` 决定。容器 ID 也不是进程 PID，容器内 PID 与 Docker Linux VM、Windows 客户端的 PID 不能混用。

### 请求健康接口

端口已分配不代表应用已就绪。先在日志中确认 `Application startup complete` 和 Uvicorn 监听信息；手动等待应有上限，例如 45 秒，超时先保存日志再停止本批容器。下面使用普通 .NET HTTP 客户端，只请求宿主机动态端口，不加载浏览器或外部 CDN：

```powershell
Add-Type -AssemblyName System.Net.Http
$handler = [System.Net.Http.HttpClientHandler]::new()
$handler.UseProxy = $false
$handler.AllowAutoRedirect = $false
$client = [System.Net.Http.HttpClient]::new($handler)
$client.Timeout = [TimeSpan]::FromSeconds(5)
$response = $null
try {
    $response = $client.GetAsync("$baseUrl/health").GetAwaiter().GetResult()
    $body = $response.Content.ReadAsStringAsync().GetAwaiter().GetResult() | ConvertFrom-Json
    if ([int]$response.StatusCode -ne 200 -or $body.status -ne 'ok') {
        throw '健康接口响应不符合预期。'
    }
    $body
} finally {
    if ($null -ne $response) { $response.Dispose() }
    $client.Dispose()
}
```

客户端明确设置超时、绕过代理并禁止自动重定向。请求失败时也会关闭客户端；仍需执行下面的容器日志与停止清理步骤。这个健康检查示例不调用 GitHub 业务路由。

### 执行当前四十六项 HTTP 冒烟（手动示例）

在本次容器仍运行时，可使用版本已核实的主机 Python 绝对路径，从真实 `backend` 目录运行仓库原版脚本。以下命令只作说明，本批没有执行；不加载外部 CDN，不提交有效 GitHub 查询：

```powershell
$hostPython = 'C:\path\to\verified-python\python.exe'  # 替换为已核实的主机解释器
Set-Location -LiteralPath $backendDir
& $hostPython -B scripts/smoke_http.py --port $actualPort
if ($LASTEXITCODE -ne 0) { throw '冒烟失败，保存输出后继续收集日志并清理本批容器。' }
```

脚本按下表顺序执行 46 项检查。启动时可以重试初始健康检查，就绪探测次数不计入检查项数。

| 顺序 | 检查内容 |
| --- | --- |
| 1–3 | 初始健康、Swagger HTML、八个业务路由的 OpenAPI 定义 |
| 4–8 | 正常源码、`print`、可变默认参数字面量和推导式、直接捕获宽泛异常后仅 `pass` |
| 9 | 元组捕获宽泛异常后仅 `pass`，同时检查只捕获具体类型和重新抛出异常的分支 |
| 10 | 直接用布尔表达式指定异常类型 |
| 11 | 异常类型元组含 `or` 和 `and` 两个表达式 |
| 12–13 | 异常类型直接使用常量、元组含常量 |
| 14 | `except` 直接使用带符号数字、`except*` 元组含带符号数字 |
| 15–16 | 异常类型直接使用 f-string、元组含 f-string |
| 17–18 | 异常类型直接使用容器字面量、容器推导式 |
| 19 | 异常类型元组同时包含列表字面量和集合推导式 |
| 20 | 异常类型直接使用生成器表达式 |
| 21 | 异常类型元组含两个生成器表达式 |
| 22 | 断言条件为元组 |
| 23 | 直接抛出常量字面量 |
| 24 | 直接抛出带符号数字，另用 `raise ValueError(-1)` 检查误报 |
| 25–28 | 直接抛出 f-string、容器字面量、容器推导式、生成器表达式 |
| 29 | `raise ... from` 的异常原因为常量字面量 |
| 30 | 异常原因为带符号数字，检查跨行负号、负整数和带正号的浮点数 |
| 31–34 | 异常原因依次为 f-string、容器字面量、容器推导式、生成器表达式 |
| 35–38 | 字面量身份比较、重复字典字符串键、`finally` 中直接 `return` 和直接 `continue` |
| 39–41 | 非法语法、空 `code`、源码不执行 |
| 42–45 | 非法 PR 编号、非法文件页码、非法文件路径、空批量文件路径列表 |
| 46 | 最后健康检查 |

第 8、9 项都要求 HTTP 200，规则编号为 `PY_BROAD_EXCEPT_PASS`，级别为 `warning`。第 8 项只报告第 3 行。第 9 项按分支报告，行号依次为 5 和 11。下文“广泛捕获后仅 pass 的匹配范围”给出两项的完整请求与响应。

第 10、11 项都要求 HTTP 200，规则编号为 `PY_EXCEPT_BOOLEAN_OPERATOR`，级别为 `warning`。第 10 项只报告第 3 行的 `except`。第 11 项要求恰好两条警告，行号依次为 5 和 7。第二个表达式从第 7 行的 `AttributeError` 开始，左括号在第 6 行，`and` 在第 8 行。

- 两个可变默认参数样例都要求一条 `PY_MUTABLE_DEFAULT` 警告，行号分别为 2 和 3。断言元组、字面量身份比较、重复字典字符串键和两个 `finally` 样例各要求一条 `warning`，行号依次为 2、2、3、5 和 5。
- 第 12、13 项检查 `PY_EXCEPT_LITERAL`。直接使用常量时报告第 4 行，元组含常量时分别报告第 5、6 行。
- 第 14 项要求 HTTP 200 和恰好三条 `PY_EXCEPT_LITERAL` 错误，行号依次为 3、8、9。最后一个负号在第 9 行，数字在第 10 行。第 4 行的 `recover(+4)` 不触发这条规则。
- 第 15、16 项检查 `PY_EXCEPT_FSTRING`。多行 `except*` 样例在第 4 行报告一条错误，`except` 元组样例在第 5、6 行各报告一条错误。
- 第 17–19 项都要求 HTTP 200 和级别为 `error` 的 `PY_EXCEPT_CONTAINER_LITERAL`。第 17、18 项各在第 4 行报告一条错误。第 19 项要求恰好两条错误，行号依次为 5 和 6。
- 第 20、21 项都要求 HTTP 200 和级别为 `error` 的 `PY_EXCEPT_GENERATOR_EXPRESSION`。第 20 项使用 `except*`，只报告第 4 行。第 21 项使用 `except` 元组，要求恰好两条错误，行号依次为 5 和 6。
- 第 23–34 项都要求 HTTP 200。第 23 项在第 2 行的 `raise` 报告一条 `PY_RAISE_LITERAL` 错误。第 24 项要求同一编号的三条 `error`，行号依次为 2、6、7。第 25–29 项和第 31–34 项各在第 3 行的表达式起始处报告一条错误。
- 第 30 项要求恰好三条 `PY_RAISE_CAUSE_LITERAL` 错误，行号依次为 3、6、7。第一处的 `raise` 在第 2 行，负号在第 3 行，`3j` 在第 4 行。

前三个 PR 请求及其错误位置为 `pull_number: 0` → `["body","pull_number"]`、`page: 0` → `["body","page"]`、`file_path: "../example.py"` → `["body","file_path"]`。批量无效输入请求提交 `{"repository_url":"https://github.com/example/repo","pull_number":1,"file_paths":[]}`，要求 422、非空错误数组，且位置精确为 `["body","file_paths"]`。四个无效 PR 请求在输入校验阶段即返回。

当前脚本成功时最后输出 `PASS 全部四十六项真实 HTTP 检查`。Day 47 沿用 Day 46 的脚本。这两个版本的本机容器和对应的 CI #85、CI #87 均通过 46 项检查，每次都有 41 项返回 200，空 `code` 和四项无效 PR 输入返回 422。

Day 45 的本机容器和功能提交对应的 CI #83 均通过 45 项检查。

Day 44 的本机容器和功能提交对应的 CI #81 均通过 44 项检查。Day 43 的本机容器和功能提交对应的 CI #79 均通过 43 项检查。Day 42 的本机容器和功能提交对应的 CI #77 均通过当时的 42 项检查。Day 41 的本机容器和功能提交对应的 CI #75 均通过当时的 41 项检查。

Day 40 的 40 项检查已在本机容器和功能提交的 CI #73 中通过。Day 39 的本机容器和 CI #71 均通过全部 39 项检查。Day 38 的 CI #69 对应当时的 38 项脚本。

### 保存日志、停止并核对后删除

把 `$dockerLogDir` 换为已准备好的本次专用可写目录。以下操作只针对前面记录的完整 `$containerId`，不要按名称前缀批量停止，也不执行全局 prune：

```powershell
$dockerLogDir = 'C:\path\to\new-docker-check-logs'  # 替换为本次日志目录

docker --context desktop-linux logs --timestamps $containerId 2>&1 |
    Tee-Object -FilePath (Join-Path $dockerLogDir 'service-before-stop.log')
docker --context desktop-linux container inspect $containerId |
    Set-Content -LiteralPath (Join-Path $dockerLogDir 'state-before-stop.json') -Encoding UTF8

docker --context desktop-linux stop -t 10 $containerId
$stopCommandExit = $LASTEXITCODE
"docker stop 退出码：$stopCommandExit"

$stoppedJson = docker --context desktop-linux container inspect $containerId
if ($LASTEXITCODE -ne 0) { throw '无法读取停止状态，先保留容器并排查。' }
$stoppedJson | Set-Content -LiteralPath (Join-Path $dockerLogDir 'state-after-stop.json') -Encoding UTF8
$stopped = @($stoppedJson | ConvertFrom-Json)[0]
$stopped.State | Format-List Running, Status, ExitCode, OOMKilled, StartedAt, FinishedAt
docker --context desktop-linux logs --timestamps $containerId 2>&1 |
    Tee-Object -FilePath (Join-Path $dockerLogDir 'service-after-stop.log')
```

分别核对 `docker stop` 命令退出码和 `State.ExitCode`，不能混为一谈，也不能只凭某个退出码断言正常关闭。确认 `Running=false`、`Status=exited`、没有 OOM，日志含 `Application shutdown complete` 和 `Finished server process`，并确认原宿主机端口不再提供该服务；必要时按此容器 ID 查询有时间边界的 Docker 事件，区分 SIGTERM 与 SIGKILL。若异常或日志缺失，保留记录并排查，不把强制清理写成正常停止通过。

确认状态和日志后，再单独删除这个已停止的容器：

```powershell
if ($stopCommandExit -ne 0 -or $stopped.State.Running -or $stopped.State.Status -ne 'exited') {
    throw '停止未确认，不执行删除。'
}
docker --context desktop-linux container rm $containerId
if ($LASTEXITCODE -ne 0) { throw '本批容器删除失败，先检查实际状态。' }
```

保留本地镜像供后续使用，不删除其他容器、镜像、卷或构建缓存。以上是手动使用步骤，不是自动验收脚本的逐字重现；已有构建、HTTP 与停止结果分别列于 Day 8、Day 10 和 Day 11 验收记录。

## 接口与审查规则

### GET /health

返回 HTTP 200 和 `{"status": "ok"}`。

### POST /api/v1/reviews

请求体是 JSON，只需提供 `code` 字符串，长度为 1–20000 个字符。当前仅按 Python 语法分析，不提供语言切换选项；空白字符也计入长度。

```json
{"code": "print(123)"}
```

响应示例：

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_PRINT",
      "severity": "info",
      "line": 1,
      "message": "发现 print() 调用；请确认是否需要保留调试输出。"
    }
  ]
}
```

| 规则 | 触发条件 | severity（级别） |
| --- | --- | --- |
| `PY_EVAL` | 直接调用 `eval(...)` | `error`：错误或高风险 |
| `PY_PRINT` | 直接调用 `print(...)` | `info`：提示 |
| `PY_BARE_EXCEPT` | 使用不指定异常类型的 `except:` | `warning`：警告 |
| `PY_SYNTAX` | `ast.parse` 解析源码失败 | `error`：错误 |
| `PY_MUTABLE_DEFAULT` | 函数或 lambda 的默认值直接为列表、字典或集合的字面量或推导式 | `warning`：警告 |
| `PY_BROAD_EXCEPT_PASS` | 直接捕获 `Exception` 或 `BaseException`，或异常类型元组最外层含这两个名称之一，且分支中只有一条 `pass` | `warning`：警告 |
| `PY_LITERAL_IDENTITY` | `is` 或 `is not` 的任一侧是直接的字符串、字节串、数字或带单层正负号的数字 | `warning`：警告 |
| `PY_DUPLICATE_DICT_STRING_KEY` | 同一字典内的直接字符串键再次出现 | `warning`：警告 |
| `PY_FINALLY_RETURN` | `finally` 代码块中直接写出 `return` | `warning`：警告 |
| `PY_FINALLY_LOOP_CONTROL` | `finally` 代码块中直接写出 `break` 或 `continue` | `warning`：警告 |
| `PY_EXCEPT_BOOLEAN_OPERATOR` | `except` 或 `except*` 的异常类型本身或异常类型元组的最外层元素为 `and` 或 `or` 表达式 | `warning`（警告） |
| `PY_ASSERT_TUPLE` | `assert` 的条件直接为含至少一个非展开元素的元组 | `warning`：警告 |
| `PY_RAISE_LITERAL` | `raise` 直接抛出常量字面量或带单层正负号的数字 | `error`（错误） |
| `PY_RAISE_FSTRING` | `raise` 直接抛出 f-string | `error`（错误） |
| `PY_RAISE_CONTAINER_LITERAL` | `raise` 直接抛出列表、元组、字典或集合字面量，或列表、字典、集合推导式 | `error`：错误 |
| `PY_RAISE_GENERATOR_EXPRESSION` | `raise` 直接抛出生成器表达式 | `error`（错误） |
| `PY_RAISE_CAUSE_LITERAL` | `raise ... from` 的原因直接为 `None` 以外的常量字面量，或带单层正负号的数字 | `error`（错误） |
| `PY_RAISE_CAUSE_FSTRING` | `raise ... from` 的原因直接为 f-string | `error`（错误） |
| `PY_RAISE_CAUSE_CONTAINER_LITERAL` | `raise ... from` 的原因直接为列表、元组、字典或集合字面量，或列表、字典、集合推导式 | `error`：错误 |
| `PY_RAISE_CAUSE_GENERATOR_EXPRESSION` | `raise ... from` 的原因直接为生成器表达式 | `error`（错误） |
| `PY_EXCEPT_LITERAL` | `except` 或 `except*` 的异常类型本身或异常类型元组的最外层元素是常量字面量或带单层正负号的数字 | `error`（错误） |
| `PY_EXCEPT_FSTRING` | `except` 或 `except*` 的异常类型本身或异常类型元组的最外层元素为 f-string | `error`（错误） |
| `PY_EXCEPT_CONTAINER_LITERAL` | `except` 或 `except*` 的异常类型本身或异常类型元组的最外层元素是列表、字典或集合的字面量或推导式 | `error`（错误） |
| `PY_EXCEPT_GENERATOR_EXPRESSION` | `except` 或 `except*` 的异常类型本身或异常类型元组的最外层元素为生成器表达式 | `error`（错误） |

`line` 从 1 开始，结果按行号升序排列，`issue_count` 等于 `issues` 的条数。没有匹配规则时返回空列表和计数 0。

同一行的问题保留原 AST 遍历顺序，不保证按列号排列。例如 `print(eval('1 + 1')); print('again')` 当前返回两个 `PY_PRINT`，再返回 `PY_EVAL`。

- 缺少 `code`、类型不是字符串、长度越界、无效 Unicode、请求体缺失或 JSON 格式错误：返回 HTTP 422，`detail` 中包含错误位置、类型和说明，不包含原始输入。
- 源码语法错误：返回 HTTP 200，包含一条 `PY_SYNTAX`；无法建立 AST 时不继续检查其他规则。
- 非法字符或表达式复杂度导致的解析失败也返回 `PY_SYNTAX`；解析器未提供行号时使用第 1 行作为定位起点。

审查流程是：请求校验 → 解析一次源码 → 遍历一次 AST 并检查节点规则 → 按行号排序 → 组织响应。解析失败时不会继续收集其他规则的问题。

#### 可变默认参数的匹配范围

函数默认值在创建函数对象时计算一次。列表、字典和集合的字面量或推导式都能创建可变对象，多次调用可能共用这个对象。`PY_MUTABLE_DEFAULT` 支持普通函数、异步函数和 lambda。每个匹配的默认值各返回一条 `warning`。使用 `None` 作默认值，再在函数内创建新对象，可以让每次调用使用自己的对象。

规则只匹配默认表达式最外层的写法。变量、`list()` 等调用、生成器表达式以及元组内部的可变对象都超出匹配范围。`line` 指向默认表达式的起始行。下面的字面量样例在第 2 行打开列表。

```json
{
  "code": "def add_item(\n    item, items=[],\n):\n    items.append(item)\n    return items\n"
}
```

预期响应：

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_MUTABLE_DEFAULT",
      "severity": "warning",
      "line": 2,
      "message": "可变默认参数可能在多次调用间共享状态；建议使用 None，并在函数内创建新对象。"
    }
  ]
}
```

新增的推导式冒烟样例使用下面这段源码，集合从第 3 行开始，也会返回一条 `PY_MUTABLE_DEFAULT` 警告。

```python
def collect(
    *,
    items={
        item for item in ()
    },
):
    return items
```

该编号也可出现在默认分支文件、PR 单文件或 PR 批量文件接口嵌套的 `review.issues` 中。行号按各接口审查的完整源码计算。

#### 广泛捕获后仅 pass 的匹配范围

假设你只想忽略输入格式错误。写成 `except (ValueError, Exception): pass` 后，连读取文件失败等意外错误也可能被忽略。`PY_BROAD_EXCEPT_PASS` 会提醒你确认需要捕获哪些异常，以及出错后是否应记录或重新抛出异常。

**匹配条件。** `except` 或 `except*` 分支的处理体恰好只有一条 `pass`，并且异常类型直接写作 `Exception` 或 `BaseException`，或元组最外层有这样的名称。`(Exception)` 仍是单个名称，`(Exception,)` 是只有一个元素的元组。两种写法都会触发提醒，`as caught`、换行和注释不影响匹配。

**报告位置。** 每个符合条件的分支只报告一条 `warning`。`line` 指向 `except` 或 `except*` 开始的那一行。其他规则仍单独检查元组元素。例如 `except (BaseException, None): pass` 在同一行先报告 `PY_BROAD_EXCEPT_PASS`，再为 `None` 报告 `PY_EXCEPT_LITERAL`。

**哪些写法不触发这条规则？**

- 只列出 `ValueError` 等具体异常，或只写 `ExceptionGroup`。裸 `except:` 由 `PY_BARE_EXCEPT` 检查。
- 宽泛类型只出现在嵌套元组、属性访问（如 `builtins.Exception`）、别名、函数返回值或 `*` 展开的内容中。审查器只看源码中的直接名称。若代码重新定义了 `Exception`，同名写法仍可能触发提醒。
- 处理体含日志调用、`raise`、`return`、省略号、嵌套 `if` 或多条 `pass`。

**第 8 项冒烟检查。** 下面是 Day 15 加入的多行样例。`POST /api/v1/reviews` 返回的 `line` 为 3，异常名称和 `pass` 分别在第 4、6 行。

```json
{
  "code": "try:\n    process_data()\nexcept (\n    Exception\n):\n    pass\n"
}
```

预期响应：

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_BROAD_EXCEPT_PASS",
      "severity": "warning",
      "line": 3,
      "message": "广泛捕获异常后直接忽略，可能掩盖错误；请确认是否需要处理或重新抛出异常。"
    }
  ]
}
```

**第 9 项冒烟检查。** Day 46 新增的请求向同一接口提交四个异常处理分支。

```json
{
  "code": "try:\n    work()\nexcept (ValueError, TypeError):\n    pass\nexcept (\n    OSError, Exception, Exception,\n) as caught:\n    pass\ntry:\n    work()\nexcept* (BaseException,):\n    pass\ntry:\n    work()\nexcept (OSError, Exception):\n    raise\n"
}
```

第 3 行只捕获两种具体异常。第 5 行开始的分支虽然列出了两次 `Exception`，仍只报告一次。第 11 行的 `except*` 捕获了 `BaseException`，也报告一次。第 15 行的分支执行 `raise` 重新抛出异常，不会触发提醒。预期 HTTP 200，响应如下。

```json
{
  "language": "python",
  "issue_count": 2,
  "issues": [
    {
      "rule_id": "PY_BROAD_EXCEPT_PASS",
      "severity": "warning",
      "line": 5,
      "message": "广泛捕获异常后直接忽略，可能掩盖错误；请确认是否需要处理或重新抛出异常。"
    },
    {
      "rule_id": "PY_BROAD_EXCEPT_PASS",
      "severity": "warning",
      "line": 11,
      "message": "广泛捕获异常后直接忽略，可能掩盖错误；请确认是否需要处理或重新抛出异常。"
    }
  ]
}
```

该编号同样可出现在默认分支文件、PR 单文件和 PR 批量文件接口嵌套的 `review.issues` 中；响应字段和八个业务路由不变。行号按各自完整文件计算，不是 diff 行号；源码仍只作静态分析。

#### 字面量身份比较的匹配范围

`is` 和 `is not` 检查两个引用是否指向同一个对象。比较字符串或数字的值时，通常应使用 `==` 或 `!=`。规则检查 AST 中直接出现的字符串、字节串和数字，也识别 `-1`、`+2.5`、`-2j` 这类带单层正负号的数字。

`None`、布尔值和省略号不作为触发端。例如 `value is None` 和 `value is True` 不提示，`True is 1` 因为右侧是整数而提示。规则只使用语法结构，变量绑定、函数调用、容器、f-string、`--1` 和 `-(1 + 2)` 等表达式不在匹配范围内。

链式比较逐对检查相邻操作数。`a is b == 1` 不提示，数字只出现在 `==` 那一对里。`a == 1 is b` 提示一次，`a is 1 is b` 同样提示一次，因为它们各自是一个比较节点。嵌套比较分别检查。行号取整个比较表达式的起始行。

冒烟样例的请求体如下。比较从第 2 行开始，`is` 位于第 3 行。

```json
{
  "code": "result = (\n    value\n    is \"ready\"\n)\n"
}
```

预期 HTTP 200 响应如下。

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_LITERAL_IDENTITY",
      "severity": "warning",
      "line": 2,
      "message": "使用 is / is not 比较字面量可能产生非预期结果；请确认是否应使用 == / !=。"
    }
  ]
}
```

该编号也可出现在默认分支文件、PR 单文件和 PR 批量审查的 `review.issues` 中。位置按完整文件的行号计算。

#### 重复字典字符串键的匹配范围

同一个字典直接写出两个相同的字符串键时，后面的值会覆盖前面的值。规则只查看 AST 中的字符串常量，按实际字符比较，区分大小写。`"name"`、`'name'` 和 `"na" "me"` 都表示同一个字符串。

每个字典单独检查，包括嵌套字典。键出现三次时报告两条警告，`line` 分别指向第二次和第三次出现的键。变量、数字、字节串、f-string、字符串加法不参与比较。`**other` 展开的内容不纳入外层字典的比较，展开前后显式写出的相同字符串键仍会匹配。

以下是冒烟样例的请求体。

```json
{
  "code": "settings = {\n    \"timeout\": 5,\n    \"timeout\": 30,\n}"
}
```

预期返回 HTTP 200，警告定位到重复键的第 3 行。

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_DUPLICATE_DICT_STRING_KEY",
      "severity": "warning",
      "line": 3,
      "message": "同一字典中的字符串键重复，后面的值会覆盖前面的值。"
    }
  ]
}
```

同一编号也可出现在默认分支文件、PR 单文件和 PR 批量审查的 `review.issues` 中，行号按各自完整文件计算。

#### `finally` 中直接 `return` 的匹配范围

`finally` 通常用于清理资源。即使 `try` 已准备返回，或有异常正要传给调用方，Python 仍会先执行 `finally`。如果执行到其中的 `return`，可能改写返回值，或让原来的异常无法继续向外传播。

规则检查普通 `try` 和含 `except*` 的 `try` 的 `finally` 代码块。每条直接写在该块中的 `return` 都报告一条警告，包含不带返回值的 `return`。行号指向 `return` 自身。`if`、循环或内层函数里的返回超出本规则的匹配范围。嵌套的 `try` 会独立检查自己的 `finally`。

冒烟请求体如下。

```json
{
  "code": "def get_result():\n    try:\n        return 1\n    finally:\n        return 2\n"
}
```

预期返回 HTTP 200，警告定位到第 5 行。

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_FINALLY_RETURN",
      "severity": "warning",
      "line": 5,
      "message": "finally 中的 return 可能覆盖原返回值或抑制异常。"
    }
  ]
}
```

默认分支文件、PR 单文件和 PR 批量审查也复用同一规则。行号按完整文件计算。

#### `finally` 中直接循环跳转的匹配范围

`break` 会结束所在循环，`continue` 会进入下一轮循环。若循环包在 `try/finally` 外面，这两条语句直接写在 `finally` 中都会跳出清理块，可能使本来应向外传播的异常被抑制。

规则查看普通 `try` 和含 `except*` 的 `try`，每个直接写在其 `finally` 块里的 `break` 或 `continue` 各报告一条警告，行号指向跳转语句。`finally` 内部循环自己的跳转以及条件分支内的跳转超出本规则的匹配范围。嵌套的 `try` 独立检查自己的 `finally`。

冒烟请求体如下。

```json
{
  "code": "for item in items:\n    try:\n        work(item)\n    finally:\n        continue\n"
}
```

预期返回 HTTP 200，警告定位到第 5 行。

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_FINALLY_LOOP_CONTROL",
      "severity": "warning",
      "line": 5,
      "message": "finally 中的 break 或 continue 可能让异常无法继续向外传播。"
    }
  ]
}
```

默认分支文件、PR 单文件和 PR 批量审查也复用同一规则，行号按完整文件计算。

#### 异常类型中的布尔表达式

想让同一个处理器捕获几种异常时，要用逗号分隔异常类。`and` 和 `or` 会先求值，最后只留下其中一个值。即使外面已经写了元组，里面的布尔表达式也只占一个位置。

| 写法 | 实际参与匹配的异常类 | 建议写法 |
| --- | --- | --- |
| `except ValueError or TypeError:` | `ValueError` | `except (ValueError, TypeError):` |
| `except (ValueError or TypeError, OSError):` | `ValueError`、`OSError` | `except (ValueError, TypeError, OSError):` |
| `except (ValueError, TypeError and KeyError):` | `ValueError`、`KeyError` | `except (ValueError, TypeError, KeyError):` |

上表按 Python 内置异常类举例。`PY_EXCEPT_BOOLEAN_OPERATOR` 只读语法结构，不执行表达式，也不推断变量的值。`except` 和 `except*` 使用相同的定位规则。

- **整个异常类型是布尔表达式**时，只报告一条警告，`line` 指向 `except` 或 `except*` 所在行。仅用括号换行不会创建元组。
- **异常类型是元组**时，逐个检查最外层元素。每个直接使用 `and` 或 `or` 的元素各报告一条警告，`line` 指向该表达式的起始行。同一行的多个元素按书写顺序报告。`A or (B and C)` 作为一个元素时只报告一次。
- 普通异常类元组不会触发这条规则。审查器不会为嵌套元组、函数参数、`*` 展开项、条件表达式内部或处理体中的布尔运算另报这条警告。

**直接写法。** 第 10 项冒烟检查向 `POST /api/v1/reviews` 提交下面的请求。

```json
{
  "code": "try:\n    work()\nexcept (\n    ValueError\n    or TypeError\n):\n    recover()\n"
}
```

预期 HTTP 200 响应包含第 3 行的一条警告。

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_EXCEPT_BOOLEAN_OPERATOR",
      "severity": "warning",
      "line": 3,
      "message": "异常类型中的布尔表达式会先求值。若要捕获多个异常类型，请使用元组。"
    }
  ]
}
```

**元组写法。** 第 11 项冒烟检查向同一接口提交下面的请求。第 4 行的 `ValueError` 是普通异常类。第 5 行的 `or` 和从第 7 行开始的 `and` 表达式各触发一条警告。

```json
{
  "code": "try:\n    work()\nexcept* (\n    ValueError,\n    TypeError or KeyError,\n    (\n        AttributeError\n        and OSError\n    ),\n):\n    recover()\n"
}
```

预期 HTTP 200 响应如下。冒烟脚本核对问题数、规则编号、级别和行号，接口测试还核对完整提示文字。

```json
{
  "language": "python",
  "issue_count": 2,
  "issues": [
    {
      "rule_id": "PY_EXCEPT_BOOLEAN_OPERATOR",
      "severity": "warning",
      "line": 5,
      "message": "异常类型元组中的布尔表达式只会返回其中一个值。若要捕获多个异常类型，请用逗号分隔。"
    },
    {
      "rule_id": "PY_EXCEPT_BOOLEAN_OPERATOR",
      "severity": "warning",
      "line": 7,
      "message": "异常类型元组中的布尔表达式只会返回其中一个值。若要捕获多个异常类型，请用逗号分隔。"
    }
  ]
}
```

默认分支文件、PR 单文件和 PR 批量审查也使用该规则，按完整文件定位。

#### 异常类型为常量字面量

当 Python 尝试匹配已抛出的异常时，`except "error":` 会产生 `TypeError`。要捕获一个异常类型，可以写 `except ValueError:`。要捕获多个类型，可以写 `except (ValueError, TypeError):`。`except*` 的类型位置同样需要异常类或异常类元组。

`PY_EXCEPT_LITERAL` 检查异常类型本身和异常类型元组的最外层元素。直接写出的字符串、字节串、数字、布尔值、`None` 和 `...` 都会触发错误。例如 `except (ValueError, "error"):` 会在字符串所在行报告错误。每个命中的元素各报告一条，同一行按书写顺序排列。裸 `except:` 由 `PY_BARE_EXCEPT` 提示。

**为什么 `-1` 需要单独识别？** Python 的语法树把 `-1` 拆成负号和常量 `1`。Day 43 起，审查器也识别单个 `+` 或 `-` 直接作用于整数、浮点数或虚数的写法，例如 `-1`、`+2.5`、`-3j`。定位从符号开始，审查器不会计算表达式的值。

- `except False:` 会命中直接常量检查。带符号数字检查只接受上述三种数字类型，因此 `+True` 和 `-False` 不命中。
- `--1`、`-(1 + 2)`、`-number` 和 `resolve(-1)` 超出这条规则的匹配范围。它也不会深入嵌套元组或展开 `*items`。
- Day 43 扩展了异常捕获检查。Day 44 起，`raise -1` 触发 `PY_RAISE_LITERAL`，行号指向 `raise`。Day 45 起，`raise ValueError() from -1` 触发 `PY_RAISE_CAUSE_LITERAL`，行号指向负号。

下面的多行样例与冒烟请求一致。

```json
{
  "code": "try:\n    work()\nexcept* (\n    None\n):\n    recover()\n"
}
```

预期 HTTP 200 响应在第 4 行报告一条错误。

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_EXCEPT_LITERAL",
      "severity": "error",
      "line": 4,
      "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。"
    }
  ]
}
```

元组样例与 Day 25 新增冒烟请求一致。

```json
{
  "code": "try:\n    work()\nexcept (\n    ValueError,\n    None,\n    \"error\",\n):\n    recover()\n"
}
```

预期 HTTP 200 响应按行号报告两个问题。

```json
{
  "language": "python",
  "issue_count": 2,
  "issues": [
    {
      "rule_id": "PY_EXCEPT_LITERAL",
      "severity": "error",
      "line": 5,
      "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。"
    },
    {
      "rule_id": "PY_EXCEPT_LITERAL",
      "severity": "error",
      "line": 6,
      "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。"
    }
  ]
}
```

**带符号数字示例。** 第 14 项冒烟检查向 `POST /api/v1/reviews` 提交以下请求。

```json
{
  "code": "try:\n    work()\nexcept -1:\n    recover(+4)\ntry:\n    work()\nexcept* (\n    ValueError, +2,\n    -\n    3j,\n):\n    recover()\n"
}
```

HTTP 200 表示审查完成。`-1`、`+2` 和分行书写的 `-3j` 各触发一条错误。`recover(+4)` 中的数字是函数参数，`ValueError` 是异常类，这两处都不会触发该规则。

```json
{
  "language": "python",
  "issue_count": 3,
  "issues": [
    {
      "rule_id": "PY_EXCEPT_LITERAL",
      "severity": "error",
      "line": 3,
      "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。"
    },
    {
      "rule_id": "PY_EXCEPT_LITERAL",
      "severity": "error",
      "line": 8,
      "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。"
    },
    {
      "rule_id": "PY_EXCEPT_LITERAL",
      "severity": "error",
      "line": 9,
      "message": "except 或 except* 需要异常类或异常类元组，不能直接使用常量字面量。"
    }
  ]
}
```

源码、默认分支文件、PR 单文件和 PR 批量审查均使用同一规则。

#### 异常类型使用 f-string

f-string 会生成字符串。`except` 或 `except*` 的异常类型应为异常类或异常类元组，例如 `except (ValueError, TypeError):`。

`PY_EXCEPT_FSTRING` 检查直接用作异常类型的 f-string，以及异常类型元组最外层的每个 f-string。即使没有插值，例如 `f"second"`，它仍然是字符串。每个命中项各报告一条 `error`，`line` 指向该表达式的起始行。写在同一行的两个 f-string 元素也会分别报告。

判断单元素元组时要看逗号。`(f"kind")` 只是给表达式加了括号，`(f"kind",)` 才是单元素元组。这两种写法都只报告一次。嵌套元组内部、函数参数和异常处理体里的 f-string 超出这条规则的检查范围。审查器只读取 AST，不执行插值表达式。

下列请求与 Day 38 冒烟样例一致。

```json
{
  "code": "try:\n    work()\nexcept* (\n    f\"kind: {value}\"\n):\n    recover()\n"
}
```

响应为 HTTP 200，两个括号之间的 f-string 从第 4 行开始。

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_EXCEPT_FSTRING",
      "severity": "error",
      "line": 4,
      "message": "except 或 except* 不能使用 f-string 作为异常类型，请使用异常类或异常类元组。"
    }
  ]
}
```

Day 39 的第 13 项冒烟检查（当前第 16 项）向 `POST /api/v1/reviews` 发送下面的请求。元组中第 4 行的 `ValueError` 是异常类，第 5、6 行则是两个 f-string。

```json
{
  "code": "try:\n    work()\nexcept (\n    ValueError,\n    f\"first: {value}\",\n    f\"second\",\n):\n    recover()\n"
}
```

接口返回 HTTP 200，按行号列出两条问题。

```json
{
  "language": "python",
  "issue_count": 2,
  "issues": [
    {
      "rule_id": "PY_EXCEPT_FSTRING",
      "severity": "error",
      "line": 5,
      "message": "except 或 except* 不能使用 f-string 作为异常类型，请使用异常类或异常类元组。"
    },
    {
      "rule_id": "PY_EXCEPT_FSTRING",
      "severity": "error",
      "line": 6,
      "message": "except 或 except* 不能使用 f-string 作为异常类型，请使用异常类或异常类元组。"
    }
  ]
}
```

若要捕获两类异常，可以写 `except (ValueError, TypeError):`，再在处理体中用 f-string 记录错误信息。普通字符串常量仍由 `PY_EXCEPT_LITERAL` 报告。

源码、默认分支文件、PR 单文件和 PR 批量审查均使用同一规则。

#### 异常类型使用列表、字典或集合

`except [ValueError, TypeError]:` 可以被 Python 解析，但匹配异常时会报 `TypeError`。需要捕获多个异常类时，可以写 `except (ValueError, TypeError):`。

在 `except (ValueError, [TypeError]):` 中，第二个元素仍是列表。去掉 `TypeError` 外面的方括号，就能让元组的两个元素都指向异常类。

`PY_EXCEPT_CONTAINER_LITERAL` 检查 `except` 和 `except*` 的异常类型本身，以及异常类型元组最外层的每个元素。列表、字典和集合的字面量或推导式每处各报告一条 `error`，`line` 指向该表达式开始的行。即使多个元素写在同一行，也会分别报告。

- `([TypeError])` 用括号包住列表，`([TypeError],)` 是只有一个成员的元组。两种写法都只报告一次。
- `(ValueError, [f"kind"])` 只报告列表。列表里的 f-string 没有直接充当异常类型。
- 这条规则不推断变量的值，也不深入嵌套元组、函数参数或 `*` 展开的表达式。例如 `(ValueError, resolve([TypeError]))` 中的列表是函数参数，超出检查范围。异常类型本身或元组最外层的生成器表达式由 `PY_EXCEPT_GENERATOR_EXPRESSION` 检查。

下面的多行列表样例与字面量冒烟请求一致。

```json
{
  "code": "try:\n    work()\nexcept (\n    [ValueError, TypeError]\n):\n    recover()\n"
}
```

预期 HTTP 200 响应在第 4 行报告一条错误。

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_EXCEPT_CONTAINER_LITERAL",
      "severity": "error",
      "line": 4,
      "message": "except 或 except* 不能使用列表、字典或集合字面量作为异常类型。捕获多个异常类时请使用元组。"
    }
  ]
}
```

Day 30 的推导式冒烟使用以下源码，HTTP 200 响应在字典推导式开始的第 4 行报告一条 `PY_EXCEPT_CONTAINER_LITERAL`。提示同样建议使用异常类元组，并指明当前位置使用了推导式。

```python
try:
    work()
except* (
    {
        kind: kind for kind in kinds
    }
):
    recover()
```

Day 40 的第 16 项冒烟检查（当前第 19 项）向 `POST /api/v1/reviews` 提交下面的源码。第 4 行的 `ValueError` 是异常类，第 5 行是列表，第 6 行的左花括号标记集合推导式的开始。

```json
{
  "code": "try:\n    work()\nexcept* (\n    ValueError,\n    [TypeError],\n    {\n        kind for kind in kinds\n    },\n):\n    recover()\n"
}
```

预期响应为 HTTP 200。两条问题使用同一个规则编号，提示文字分别说明是哪种写法。

```json
{
  "language": "python",
  "issue_count": 2,
  "issues": [
    {
      "rule_id": "PY_EXCEPT_CONTAINER_LITERAL",
      "severity": "error",
      "line": 5,
      "message": "except 或 except* 不能使用列表、字典或集合字面量作为异常类型。捕获多个异常类时请使用元组。"
    },
    {
      "rule_id": "PY_EXCEPT_CONTAINER_LITERAL",
      "severity": "error",
      "line": 6,
      "message": "except 或 except* 不能使用列表、字典或集合推导式作为异常类型。捕获多个异常类时请使用元组。"
    }
  ]
}
```

源码、默认分支文件、PR 单文件和 PR 批量审查均使用同一规则。

#### 异常类型使用生成器表达式

`except (kind for kind in kinds):` 中的 `(kind for kind in kinds)` 会产生一个生成器对象。Python 需要用异常类来匹配异常，不能直接用生成器来匹配。

把生成器放进元组也会出错。写成 `except (ValueError, (kind for kind in kinds)):` 时，元组的第二个元素仍是生成器对象。若想捕获 `ValueError` 和 `TypeError`，可以写成 `except (ValueError, TypeError):`。

`PY_EXCEPT_GENERATOR_EXPRESSION` 检查 `except` 和 `except*` 的异常类型本身，以及异常类型元组的最外层元素。每个生成器表达式各报告一条 `error`，`line` 指向该表达式起始的左括号。审查器不会运行生成器或读取它迭代的数据。

- `((kind for kind in kinds),)` 里的逗号构成单元素元组，规则只报告一次。
- `(ValueError, [(kind for kind in kinds)])` 的第二个元素是列表。这里只报告列表对应的 `PY_EXCEPT_CONTAINER_LITERAL`。
- 这条规则不会深入嵌套元组、函数参数或 `*` 展开的表达式，也不推断变量的值。例如 `tuple(kind for kind in kinds)` 和 `(ValueError, *(kind for kind in kinds))` 都不会触发这条规则。

下面是 Day 33 新增的冒烟样例。预期返回 HTTP 200，并在第 4 行报告上述规则。第 4 行是生成器自身的左括号所在行。

```python
try:
    work()
except* (
    (
        kind for kind in kinds
    )
):
    recover()
```

Day 41 的第 18 项冒烟检查（当前第 21 项）向 `POST /api/v1/reviews` 提交以下请求。第 5 行的生成器写在一行内。第二个生成器从第 6 行的左括号开始，虽然 `for` 写在第 7 行，报告仍定位到第 6 行。

```json
{
  "code": "try:\n    work()\nexcept (\n    ValueError,\n    (kind for kind in first),\n    (\n        kind for kind in second\n    ),\n):\n    recover()\n"
}
```

预期响应为 HTTP 200。审查请求成功，`issues` 列出源码中的两处错误。

```json
{
  "language": "python",
  "issue_count": 2,
  "issues": [
    {
      "rule_id": "PY_EXCEPT_GENERATOR_EXPRESSION",
      "severity": "error",
      "line": 5,
      "message": "except 或 except* 不能使用生成器表达式作为异常类型。捕获多个异常类时请使用元组。"
    },
    {
      "rule_id": "PY_EXCEPT_GENERATOR_EXPRESSION",
      "severity": "error",
      "line": 6,
      "message": "except 或 except* 不能使用生成器表达式作为异常类型。捕获多个异常类时请使用元组。"
    }
  ]
}
```

源码、默认分支文件、PR 单文件和 PR 批量审查均使用这条规则。

#### 断言条件为元组

`assert (ready, "not ready")` 把条件和消息一起放进了元组。只要元组成功构造，它就至少有两个元素，在布尔检查中总为真。可写成 `assert ready, "not ready"`，直接检查 `ready`。

规则只检查 `assert` 的条件本身是元组，且至少有一个未用星号展开的元素。空元组、仅有星号展开的 `(*items,)`、作为错误消息的元组，以及通过变量引用的元组均超出匹配范围。每条匹配的语句返回一条警告，定位到 `assert` 的起始行。静态审查不执行断言或元组元素。

下面的多行样例与冒烟请求一致。

```json
{
  "code": "setup()\nassert (\n    ready,\n    \"not ready\",\n)\n"
}
```

预期 HTTP 200 响应包含第 2 行的一条警告。

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_ASSERT_TUPLE",
      "severity": "warning",
      "line": 2,
      "message": "非空元组作为断言条件时总为真。若要附加错误消息，请写成 assert 条件, 消息。"
    }
  ]
}
```

源码、默认分支文件、PR 单文件和 PR 批量审查均使用同一规则。

#### 抛出常量字面量

`raise "bad input"` 在语法上有效，但运行到这行会产生 `TypeError`。`raise` 需要一个异常类或异常实例，例如 `raise ValueError("bad input")`。

`PY_RAISE_LITERAL` 检查直接写在 `raise` 后面的常量，包括字符串、字节串、数字、布尔值、`None` 和 `...`。它也识别单个 `+` 或 `-` 直接作用于整数、浮点数或虚数的写法。每条匹配的语句报告一条 `error`，定位到 `raise` 的起始行。

- 例如想把错误码 `-1` 放进异常，可以写 `raise ValueError(-1)`。这时抛出的是异常实例，数字只是传给 `ValueError` 的参数。
- 裸 `raise`、变量、调用和 f-string 不触发这条规则。`raise False` 命中直接常量检查，`raise +True` 不命中带符号数字检查。审查器不会计算 `--1`、`-(1 + 2)` 或 `-number` 的值。
- `from` 后的原因由独立规则检查。`raise -1 from None` 只报告抛出的数字。`raise ValueError() from -1` 只报告异常原因中的数字。

第 23 项冒烟检查向 `POST /api/v1/reviews` 提交以下请求。

```json
{
  "code": "prepare()\nraise (\n    \"bad input\"\n) from None\n"
}
```

预期 HTTP 200 响应在第 2 行报告一个问题。HTTP 200 表示审查成功，`error` 是发现的问题级别。

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_RAISE_LITERAL",
      "severity": "error",
      "line": 2,
      "message": "raise 不能抛出常量字面量，请使用异常类或异常实例，例如 ValueError(\"错误说明\")。"
    }
  ]
}
```

**第 24 项冒烟检查**使用同一接口，提交下列带符号数字样例。

```json
{
  "code": "def fail():\n    raise (\n        -\n        3j\n    ) from None\nraise -1\nraise +2.5\nraise ValueError(-1)\n"
}
```

预期 HTTP 200，`issue_count` 为 3。三条问题的编号均为 `PY_RAISE_LITERAL`，级别均为 `error`。

| 行号 | 抛出的值 | 定位依据 |
| ---: | --- | --- |
| 2 | `-3j` | `raise` 在第 2 行，负号在第 3 行，`3j` 在第 4 行 |
| 6 | `-1` | `raise` 和负整数在同一行 |
| 7 | `+2.5` | `raise` 和带正号的浮点数在同一行 |

第 8 行的 `raise ValueError(-1)` 不产生问题。即使没有调用 `fail()`，审查器也会检查函数体里的 `raise`。

源码、默认分支文件、PR 单文件和 PR 批量审查均使用同一规则。审查器只解析源码，不执行 `raise`。

#### 抛出 f-string

f-string 可以用 `{…}` 把表达式的值填入字符串。如果 `raise f"bad input: {value}"` 中的插值求值成功，`raise` 会收到字符串并抛出 `TypeError`。可以把字符串作为异常消息，写成 `raise ValueError(f"bad input: {value}")`。

`PY_RAISE_FSTRING` 匹配 `raise` 直接抛出的 f-string。没有插值的 f-string 也会报告。规则读取 `raise` 抛出值的 AST `JoinedStr` 节点，定位到表达式起始行。

下面的请求与 Day 36 的冒烟样例一致。

```json
{
  "code": "prepare()\nraise (\n    f\"bad input: {value}\"\n) from None\n"
}
```

预期 HTTP 200，审查结果在第 3 行报告一条 `error`。

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_RAISE_FSTRING",
      "severity": "error",
      "line": 3,
      "message": "raise 不能直接抛出 f-string，请将字符串作为异常实例的消息。"
    }
  ]
}
```

#### 抛出容器字面量或推导式

`raise [ValueError()]` 在语法上有效。运行到这行时，Python 收到的是一个列表，会抛出 `TypeError`。要抛出其中的异常，可直接写成 `raise ValueError()`。

`PY_RAISE_CONTAINER_LITERAL` 检查 `raise` 直接抛出的列表、元组、字典和集合字面量，以及列表、字典和集合推导式。推导式即使生成的元素全是异常，结果仍是容器。每处报告一条 `error`，行号指向表达式的起始位置。变量、生成器表达式和异常构造器内部的推导式超出这条规则的匹配范围。`from` 后的常量和容器字面量由异常原因规则单独检查。

下面的多行请求与冒烟样例一致。

```json
{
  "code": "prepare()\nraise (\n    [ValueError(\"bad input\")]\n) from None\n"
}
```

预期返回 HTTP 200，在第 3 行报告一条错误。

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_RAISE_CONTAINER_LITERAL",
      "severity": "error",
      "line": 3,
      "message": "raise 不能直接抛出列表、元组、字典或集合字面量，请使用异常类或异常实例。"
    }
  ]
}
```

Day 31 新增的冒烟样例在第 3 行写出集合推导式。源码审查接口返回 HTTP 200，并在该行报告一条 `PY_RAISE_CONTAINER_LITERAL`。提示建议使用异常类或异常实例。

```python
prepare()
raise (
    {
        error for error in errors
    }
) from None
```

源码、默认分支文件、PR 单文件和 PR 批量审查均使用这条规则。审查器通过 AST 读取语法结构，提交的源码不会被执行。

#### 抛出生成器表达式

`raise (error for error in errors)` 在语法上有效。生成器会逐个提供元素，表达式本身产生一个生成器对象。把这个对象直接交给 `raise` 会产生 `TypeError`，因为 Python 需要异常类或异常实例。如果要抛出其中一个异常，可以先选出该异常，再写 `raise error`。

`PY_RAISE_GENERATOR_EXPRESSION` 只检查 `raise` 直接抛出的生成器表达式，并在生成器的起始行报告一条 `error`。变量引用、异常构造器内的生成器及 `from` 后的原因表达式超出匹配范围。

下面是 Day 34 的冒烟样例。内层左括号位于第 3 行，审查结果定位到这一行。

```python
prepare()
raise (
    (
        error for error in errors
    )
) from None
```

接口返回 HTTP 200，响应中包含一条问题。

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_RAISE_GENERATOR_EXPRESSION",
      "severity": "error",
      "line": 3,
      "message": "raise 不能直接抛出生成器表达式，请使用异常类或异常实例。"
    }
  ]
}
```

#### 异常原因为常量字面量

`raise ValueError() from "cause"` 在语法上有效，执行到这里会产生 `TypeError`。如果只是提供错误说明，把说明传给异常构造器，例如 `raise ValueError("cause")`。如果要说明错误来自另一个异常，可将捕获的异常作为原因，例如 `raise ValueError("解析失败") from err`。`from None` 可用于不显示之前的异常上下文。

`PY_RAISE_CAUSE_LITERAL` 检查 `from` 后直接写出的常量，保留合法的 `from None`。它也识别单个 `+` 或 `-` 直接作用于整数、浮点数或虚数的写法。每处命中报告一条 `error`，行号指向原因表达式的开头。抛出的值和原因同时有问题时，两侧分别报告。

例如，`from False` 会触发常量检查。带符号数字检查排除了布尔值，所以 `from +True` 不触发这条规则。审查器也不会计算 `--1`、`-(1 + 2)` 或 `-number` 的值。这些写法即使没有提示，运行时仍可能出错。f-string 由单独的规则检查。

下面的多行样例与第 29 项冒烟请求一致。

```json
{
  "code": "prepare()\nraise ValueError() from (\n    \"cause\"\n)\n"
}
```

预期 HTTP 200 响应在第 3 行报告一个问题。

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_RAISE_CAUSE_LITERAL",
      "severity": "error",
      "line": 3,
      "message": "raise from 的异常原因必须是异常类、异常实例或 None，不能使用其他常量字面量。"
    }
  ]
}
```

**第 30 项冒烟检查**向 `POST /api/v1/reviews` 提交以下请求。

```json
{
  "code": "def fail():\n    raise ValueError() from (\n        -\n        3j\n    )\nraise ValueError() from -1\nraise RuntimeError() from +2.5\nraise ValueError() from None\nraise RuntimeError() from LookupError(-1)\nraise ValueError() from -number\n"
}
```

预期 HTTP 200，`issue_count` 为 3。三条问题的编号均为 `PY_RAISE_CAUSE_LITERAL`，级别均为 `error`。

| 源码行 | 异常原因 | 预期结果 |
| --- | --- | --- |
| 2–5 | 跨行的 `-3j` | 报告第 3 行的负号 |
| 6 | `-1` | 报告第 6 行 |
| 7 | `+2.5` | 报告第 7 行 |
| 8 | `None` | 合法，不报告 |
| 9 | `LookupError(-1)` | 数字是异常构造器的参数，不报告 |
| 10 | `-number` | 操作对象是变量，超出本规则的匹配范围 |

源码、默认分支文件、PR 单文件和 PR 批量审查均使用同一规则。

#### 异常原因为 f-string

`raise ValueError() from f"cause: {value}"` 中，f-string 求值成功后会向 `from` 提供字符串，Python 会抛出 `TypeError`。可以把说明放进异常消息。如果已经捕获了异常实例 `cause`，可以写成 `raise ValueError(f"bad input: {value}") from cause`。

`PY_RAISE_CAUSE_FSTRING` 只检查 `from` 后直接使用的 f-string，定位到表达式起始行。没有插值的 f-string 也会报告。同一条 `raise` 的抛出值和异常原因都直接使用 f-string 时，两条规则各报告一次。

下面的请求与 Day 37 的冒烟样例一致。

```json
{
  "code": "prepare()\nraise ValueError() from (\n    f\"cause: {value}\"\n)\n"
}
```

预期 HTTP 200，审查结果在第 3 行报告一条 `error`。

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_RAISE_CAUSE_FSTRING",
      "severity": "error",
      "line": 3,
      "message": "raise from 的异常原因不能使用 f-string，请使用异常类、异常实例或 None。"
    }
  ]
}
```

#### 异常原因为容器字面量或推导式

`raise ValueError() from []` 在语法上有效。运行到这里时，Python 会因为异常原因是列表而抛出 `TypeError`。要保留异常原因，可以使用异常类或实例，例如 `raise ValueError() from LookupError("原因")`。`from None` 可用于隐藏之前的异常上下文。

`PY_RAISE_CAUSE_CONTAINER_LITERAL` 检查直接写在 `from` 后的列表、元组、字典和集合字面量，也检查直接使用的列表、字典和集合推导式。一次匹配报告一条 `error`，行号指向原因表达式的起始行。字面量和推导式各有对应的错误提示。抛出的值和原因分别检查，两侧都命中规则时各报告一条。

下面的多行请求与冒烟样例一致。

```json
{
  "code": "prepare()\nraise ValueError() from (\n    {\"cause\": LookupError()}\n)\n"
}
```

预期返回 HTTP 200，在第 3 行报告一条错误。

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_RAISE_CAUSE_CONTAINER_LITERAL",
      "severity": "error",
      "line": 3,
      "message": "raise from 的异常原因不能使用列表、元组、字典或集合字面量，请使用异常类、异常实例或 None。"
    }
  ]
}
```

Day 32 新增的冒烟样例如下。预期返回 HTTP 200，在第 3 行报告一条 `PY_RAISE_CAUSE_CONTAINER_LITERAL`，级别为 `error`。提示建议使用异常类、异常实例或 `None`。

```python
prepare()
raise ValueError() from (
    {
        name: cause for name, cause in causes
    }
)
```

源码、默认分支文件、PR 单文件和 PR 批量审查均使用这条规则。审查器只读取源码的语法结构。

#### 异常原因为生成器表达式

`raise ValueError() from (cause for cause in causes)` 把生成器对象交给 `from`。Python 要求异常原因是异常类、异常实例或 `None`。如果要使用生成器中的异常，可以先取出所需的异常实例，再把它交给 `from`。

`PY_RAISE_CAUSE_GENERATOR_EXPRESSION` 只匹配 `from` 后直接出现的生成器表达式，每处报告一条 `error`，定位到生成器起始行。变量引用和异常构造器参数中的生成器超出这条规则的匹配范围。抛出值和原因同时使用生成器时，两个规则分别报告。

Day 35 的冒烟样例在第 3 行打开生成器。

```python
prepare()
raise ValueError() from (
    (
        cause for cause in causes
    )
)
```

源码审查接口返回 HTTP 200，响应包含一条问题。

```json
{
  "language": "python",
  "issue_count": 1,
  "issues": [
    {
      "rule_id": "PY_RAISE_CAUSE_GENERATOR_EXPRESSION",
      "severity": "error",
      "line": 3,
      "message": "raise from 的异常原因不能使用生成器表达式，请使用异常类、异常实例或 None。"
    }
  ]
}
```

### POST /api/v1/github/repository

接收 `GitHubRepositoryRequest`，查询指定公开仓库的元数据。请求体只允许 `repository_url`：它必须是真正的字符串，长度为 1–2048 个字符；不接受额外的 `token`、`api_url` 等字段。

```json
{"repository_url": "https://github.com/psf/requests"}
```

只接受仓库主页地址，也允许一个末尾 `/`。域名忽略大小写，owner 和 repo 的大小写保留；不接受克隆地址或仓库内页面。

成功时返回 HTTP 200 和 `GitHubRepositoryResponse`，始终包含以下七个字段：

| 字段 | JSON 类型 | 说明 |
| --- | --- | --- |
| `full_name` | 字符串 | 仓库完整名称，如 `psf/requests` |
| `description` | 字符串或 `null` | 仓库描述 |
| `language` | 字符串或 `null` | GitHub 返回的主要语言 |
| `stars` | 非负整数 | 由 GitHub 的 `stargazers_count` 映射而来 |
| `default_branch` | 字符串 | 默认分支名称 |
| `archived` | 布尔值 | 是否已归档 |
| `html_url` | 字符串 | GitHub 返回的仓库网页地址 |

允许 `null` 不代表字段可以省略。客户端要求上游包含全部必要字段，拒绝错误类型和负数 stars；额外的上游字段不会直接返回。本接口不会读取源码、触发 AST 审查或发布 GitHub 评论。这里没有展示假定的实时 stars 数量，也未实际执行示例请求。

### POST /api/v1/github/file-review

接收 `GitHubFileReviewRequest`，仅允许 `repository_url`、`file_path` 两个必填字段，不接受额外字段。`repository_url` 复用上述严格字符串、1–2048 个字符及 GitHub 主页 URL 规则；`file_path` 的规则见下文。使用仓库默认分支，不提供 `ref`、`branch` 或 `commit` 参数。

以下请求与响应均为**模拟示例**，假设模拟文件没有命中审查规则；不表示实际访问过示例仓库或知道其中源码的审查结果。

```json
{
  "repository_url": "https://github.com/example-owner/example-repo",
  "file_path": "src/Foo.py"
}
```

成功时返回 HTTP 200 和 `GitHubFileReviewResponse`：

```json
{
  "repository_url": "https://github.com/example-owner/example-repo",
  "file_path": "src/Foo.py",
  "review": {
    "language": "python",
    "issue_count": 0,
    "issues": []
  }
}
```

顶层只有 `repository_url`、`file_path`、`review`。前两个字段保留请求中合法输入的原始形式，包括仓库地址的大小写和合法末尾斜杠。`review` 复用原有 `ReviewResponse`，问题字段、行号和排序语义与源码提交接口相同；不返回 `code`、`content`、完整上游 JSON 或下载链接。

处理流程为：请求校验 → 一次固定 Contents API 读取 → 校验并解码 → 将完整源码原样交给现有 `review_python` 一次 → 组织嵌套响应。空文件返回 HTTP 200、`issue_count: 0`、`issues: []`；语法错误也返回 HTTP 200，但 `review` 中包含一条 `PY_SYNTAX`，不混入其他规则的部分结果。旧 `/api/v1/reviews` 仍拒绝空源码字符串。

文件业务错误示例：假设模拟上游声明文件大小为 20001 字节，返回 HTTP 422：

```json
{"detail": "Python 文件超过大小限制，最多允许 20000 字节。"}
```

#### 文件路径规则

- `file_path` 必须是真正的字符串，字段长度为 1–512 个字符，不将整数或布尔值转成字符串。
- 仅允许 ASCII 字母、数字、点、下划线、连字符和 `/`；仅接受相对路径，拒绝空路径段及独立的 `.`、`..` 段，例如 `/api.py`、`src//api.py`、`src/../api.py`。
- 只接受小写 `.py` 后缀；路径本身不要求全部小写，所以 `src/Foo.py` 合法，`src/Foo.PY` 不合法。
- `package..py` 可以合法，连续点出现在文件名中不等于独立的 `..` 路径段。
- 拒绝反斜杠、百分号编码、空格、控制字符、中文路径、查询和片段；不自动修正或规范化输入。

#### 文件大小与编码

| 校验对象 | 上限与单位 | 适用范围 |
| --- | --- | --- |
| 文件 HTTP 原始响应体，含 JSON 和 Base64 内容 | `65_536` 字节 | 仅文件读取，流式读取时累计检查，超限即停止后续读取，不依赖 `Content-Length` |
| Base64 `content` | 仅移除 CR/LF 后最多 `26_668` 个字符 | 文件内容字段，不清理空格或 Tab |
| 解码后的 Python 源码 | 最多 `20_000` 字节 | 同时检查上游声明大小与实际解码字节数一致，允许 0 字节 |
| 原有 `/api/v1/reviews` 的 `code` | `1–20000` 个字符 | 提交字符串审查，仍要求非空，与远程文件的字节限制不同 |

`20_000` 字节不是 20 KiB；UTF-8 中文通常需要多个字节，不能把字节数当作字符数。上述文件响应体上限**不适用于仓库元数据查询**，元数据查询尚无相同的流式正文限制。

文件请求发送 `Accept-Encoding: identity`。需要读取正文时，只接受未声明 `Content-Encoding` 或其值为 `identity` 的响应，其他 HTTP 内容编码归为上游异常。JSON 正文按严格 UTF-8 解析；文件内容须为 Base64，使用严格校验解码，不补 padding（末尾填充）、不忽略非法字符，源码再按严格 UTF-8 解码，不替换解码错误。验证路径、文件名、类型和必需字段通过后才返回字符串。

### POST /api/v1/github/pull-request

读取公开仓库的一个 PR（合并请求）的只读概览，使用 `GitHubPullRequestRequest`。请求只有两个必填字段，禁止 `token`、`api_url`、`ref`、`branch` 等额外字段：

- `repository_url`：真正的字符串，长度 1–2048 个字符，复用仓库主页 URL 规则；不接受完整 PR URL，保留合法原字符串的大小写和末尾斜杠。
- `pull_number`：真正的整数，范围 **1–2147483647**；在类型转换前验证，拒绝 `true`/`false`、数字字符串和浮点数，不自动转换或清理。这个上限是项目策略，不是 GitHub 官方编号上限。

以下请求与完整成功响应均为**模拟示例**，不表示实际访问过示例仓库；示例 SHA 仅为符合格式的模拟值，不指称真实提交。

```json
{
  "repository_url": "https://github.com/example-owner/example-repo",
  "pull_number": 42
}
```

成功返回 HTTP 200 和 `GitHubPullRequestResponse`：

```json
{
  "repository_url": "https://github.com/example-owner/example-repo",
  "pull_number": 42,
  "title": "修复重试逻辑",
  "state": "open",
  "draft": false,
  "merged": false,
  "html_url": "https://github.com/example-owner/example-repo/pull/42",
  "base_ref": "主线/发布",
  "head_ref": "功能/重试",
  "base_sha": "0123456789abcdef0123456789abcdef01234567",
  "head_sha": "89abcdef0123456789abcdef0123456789abcdef",
  "changed_files": 2,
  "additions": 10,
  "deletions": 3
}
```

响应严格限定为下面 **14 个必填平铺字段**，没有默认值，不接受 `null` 或额外字段；不返回完整 `base`/`head` 对象、正文 `body`、diff/patch 链接、源码或审查结果。

| 字段 | 类型及约束 | 含义 |
| --- | --- | --- |
| `repository_url` | 字符串，复用仓库 URL 校验 | 请求的合法原值 |
| `pull_number` | 严格整数，同请求范围 | 上游 `number`，须与请求编号一致 |
| `title` | 非空字符串 | 标题，允许中文和 emoji |
| `state` | 仅 `open` / `closed` | PR 状态，不增加 `merged` 枚举 |
| `draft` | 严格布尔值 | 是否为草稿 |
| `merged` | 严格布尔值 | 是否已合并，不根据其他字段推导 |
| `html_url` | 非空字符串，客户端另要求 ASCII 并核对身份 | 通过核对的原 PR 网页地址，不访问该链接 |
| `base_ref` | 非空字符串 | 目标分支名称，允许斜杠和 Unicode |
| `head_ref` | 非空字符串 | 来源分支名称，允许斜杠和 Unicode |
| `base_sha` | 恰好 40 位小写十六进制字符串 | 查询时返回的目标端提交 SHA |
| `head_sha` | 恰好 40 位小写十六进制字符串 | 查询时返回的来源端提交 SHA |
| `changed_files` | 严格非负整数 | 修改文件数量 |
| `additions` | 严格非负整数 | 新增行数 |
| `deletions` | 严格非负整数 | 删除行数 |

严格布尔值不接受 `0`、`1` 或字符串；三项计数不接受布尔值、浮点数或数字字符串。标题、分支等字符串不做 strip 或类型转换；分支名称不套用 Python 文件路径规则。SHA 不接受短值、大写、空白或尾部换行，也不自动改写大小写。两端 SHA 是查询时的提交信息，**不是合并结果，也不表示 PR 此后不会变化**；不使用 `merge_commit_sha` 代替它们。关闭不等于已合并，客户端不自动纠正 `state`、`draft`、`merged` 的组合。

#### 单次请求、正文限制与身份核对

客户端在任何网络调用前复用仓库 URL 和严格编号验证，只用验证后的 owner、repo、整数编号发送一次固定 GET：

```text
https://api.github.com/repos/{owner}/{repo}/pulls/{pull_number}
```

不先查询仓库元数据，不读取 PR 文件列表、diff、patch 或评论，不访问响应中的任何链接，不轮询 `mergeable`，不发送写操作或认证信息。PR 概览不调用 `review_python` 或其他 AST 审查逻辑；元数据中的代码样式文本仍是普通字符串。

- PR 原始 HTTP 正文最多 **1,048,576 字节，即 1 MiB**，这是本项目的策略。使用 `with ... stream(...)` 和 `iter_raw()` 逐块累计，**加入缓冲区前**检查；不依赖 `Content-Length`，超限后不消费后续块，不使用无界正文读取。
- 只有需要读取正文时才检查 HTTP `Content-Encoding`；允许缺省或去除两端空白、忽略大小写后为 `identity`，其他编码拒绝。该方法发送 `Accept-Encoding: identity`，不污染旧元数据方法的请求头。
- 正文严格按 UTF-8 解码并解析为 JSON 对象；无效编码、JSON、非对象或递归解析错误均拒绝。随后显式选择字段，用响应模型严格验证，不把整个上游对象直接返回；最终字符串也必须可严格编码为 UTF-8。
- `base` 和 `head` 必须包含所需的 `ref`、`sha`。head 可以来自 fork，不要求 `head.repo` 存在或非空，也不另查来源仓库。
- 上游 `number` 必须是真正整数且等于请求编号。模型中的 `html_url` 只要求非空，客户端先要求该链接只含 ASCII 字符，再与 `https://github.com/{owner}/{repo}/pull/{pull_number}` 作完整、大小写不敏感比较，不 strip。用户信息、端口、查询、片段、额外路径、末尾斜杠、百分号编码或反斜杠均不能混入。返回原 `html_url`，不请求它。标题和分支名继续支持 Unicode。
- 成功、超限、状态错误和读取异常时，响应流均由上下文管理释放；每次 API 请求创建的客户端也由已有依赖关闭，不创建模块级共享客户端。

这个 1 MiB 限制属于 PR 概览方法；PR 文件列表有单独的同值上限，二者都不替代文件审查接口的 HTTP 正文、Base64 或源码限制。仓库元数据方法仍没有相同的流式正文上限。

#### PR 错误响应

请求验证失败仍返回 HTTP 422，`detail` 为非空错误数组，错误项仅含 `loc`、`type`、`msg`，不回显原始输入。编号 `0` 的错误位置为 `["body","pull_number"]`；框架可能先构造依赖客户端，因此不能据此声称无效输入一定不会创建客户端，但不会调用 PR 查询方法，已创建的客户端仍会关闭。

PR 路由只转换查询调用阶段的下面七类具体异常，固定说明如下：

| 客户端异常 | HTTP 状态 | `detail` |
| --- | --- | --- |
| `GitHubNotFoundError` | `404` | `仓库或 PR 不存在或不可公开访问。` |
| `GitHubRateLimitError` | `503` | `GitHub 请求受到限流，请稍后重试。` |
| `GitHubForbiddenError` | `502` | `GitHub 拒绝访问该仓库或 PR。` |
| `GitHubRedirectError` | `502` | `GitHub 返回了重定向，请使用仓库当前的主页地址。` |
| `GitHubUpstreamError` | `502` | `GitHub 返回了无效或非预期的 PR 响应。` |
| `GitHubTimeoutError` | `504` | `GitHub 请求超时。` |
| `GitHubNetworkError` | `502` | `GitHub 网络请求失败。` |

状态分类先处理无需正文的情况：404 表示仓库或 PR 不存在或不可公开访问；429 为限流；403 且 `X-RateLimit-Remaining` 去除两端空白后为 `0` 时直接限流；300–399 不跟随重定向；其他非 200/403 状态归为上游异常。这些情况不读取正文。

200 和其余 403 才受限读取正文。403 的合法 JSON 对象中，字符串 `message` 包含 `api rate limit` 或 `secondary rate limit`（忽略大小写）时为限流；其他合法对象归为普通拒绝。**需要解析的 403 正文若是无效 JSON、非对象、无效 UTF-8、不支持的内容编码或超过上限，仍是上游异常 502**，不能笼统写成普通拒绝或限流。

PR 正文超限、字段无效、编号或链接身份不符均为 **502**，不是文件业务限制的 422。HTTPX 超时和其他请求异常分别转换为 504、502，范围覆盖连接、流式读取和上下文退出。路由不捕获客户端基类、`ValueError`、文件专用异常或所有程序异常；在查询的 `try/except` 外返回模型，不把 FastAPI 响应验证或其他程序错误包装成查询/文件下载业务错误，也不泄露底层异常文本或上游正文。

### POST /api/v1/github/pull-request/files

读取一个公开 PR 的**一页变更文件元数据**，不读取这些文件的源码或执行审查。请求使用 `GitHubPullRequestFilesRequest`：

| 字段 | 约束 |
| --- | --- |
| `repository_url` | 必填，复用仓库主页 URL 的严格规则，保留合法原字符串；不接收完整 PR URL |
| `pull_number` | 必填，真正整数，范围 1–2147483647，拒绝布尔值、浮点数和数字字符串 |
| `page` | 可省略，默认 1；真正整数，范围 **1–100**，拒绝布尔值、浮点数、数字字符串和 null |

页码上限是本项目的策略。每页固定 **30 项**，不能提交 `per_page`、Token、API 地址或其他额外字段。以下请求和响应是**模拟示例**，没有访问示例仓库：

```json
{
  "repository_url": "https://github.com/example-owner/example-repo",
  "pull_number": 42,
  "page": 1
}
```

HTTP 200 返回 `GitHubPullRequestFilesResponse`，顶层恰好五个必填字段：

```json
{
  "repository_url": "https://github.com/example-owner/example-repo",
  "pull_number": 42,
  "page": 1,
  "per_page": 30,
  "files": [
    {
      "filename": "src/example.py",
      "status": "modified",
      "additions": 4,
      "deletions": 2,
      "changes": 6,
      "previous_filename": null
    },
    {
      "filename": "文档/新 文档.md",
      "status": "renamed",
      "additions": 1,
      "deletions": 0,
      "changes": 1,
      "previous_filename": "文档/旧 文档.md"
    }
  ]
}
```

`repository_url`、`pull_number`、`page` 来自已验证请求；`per_page` 必须为严格整数 30。`files` 是保持上游顺序的数组，允许空数组，最多 30 项。上游数组没有用于核对 PR 身份的独立字段，客户端不额外查询概览。

| 每个文件的字段 | 类型及约束 |
| --- | --- |
| `filename` | 必填非空字符串，原样保留；支持 Unicode、空格和非 Python 扩展名 |
| `status` | 必填，仅 `added`、`removed`、`modified`、`renamed`、`copied`、`changed`、`unchanged` |
| `additions` | 必填严格非负整数 |
| `deletions` | 必填严格非负整数 |
| `changes` | 必填严格非负整数，不推断它一定等于前两项之和 |
| `previous_filename` | 可省略或为 null；存在非空字符串时原样保留，支持 Unicode，响应中省略值统一为 null |

文件名只作元数据，不套用 Day 5 的 ASCII、小写 `.py` 路径规则，也不当成本地路径或下载参数。改名状态不要求旧文件名一定存在；不自动补齐关系、计算计数或纠正上游字段。响应不返回 `patch`、`sha`、下载链接、源码或审查结果。

#### 单页请求与正文限制

`fetch_pull_request_files(repository_url, pull_number, page=1)` 在网络调用前验证三个输入，只发送一次 GET：

```text
https://api.github.com/repos/{owner}/{repo}/pulls/{pull_number}/files?per_page=30&page={page}
```

不先查询元数据或 PR 概览，不跟随 `Link` 自动翻页，也不访问 `raw_url`、`contents_url` 或其他响应链接。满 30 项不代表一定有下一页，空页也不提供总数或完整性承诺；没有 `has_next`、总数或游标字段。各页未绑定固定提交快照，不保证 PR 变化时的跨页一致性。

需要读取的原始正文最多 **1,048,576 字节（1 MiB）**，包括 JSON 结构和最终不返回的 `patch`。逐块读取原始字节，加入缓冲区前检查，超限后停止后续读取，不信任 `Content-Length`。仅本方法发送 `Accept-Encoding: identity`，拒绝非 identity 内容编码，不解压正文。

正文严格按 UTF-8 解码并解析 JSON。成功正文必须是数组，每项必须是对象，必填字段、类型、状态和计数须通过模型验证，两个文件名还必须能严格编码为 UTF-8；孤立代理码点拒绝。无效正文、递归解析错误、超过 30 项或字段无效均归为上游异常，不返回部分成功列表。

#### 文件列表错误响应

输入验证失败返回 HTTP 422，`detail` 为非空数组，仅含 `loc`、`type`、`msg`；页码 0 的位置精确为 `["body","page"]`。不会调用文件列表方法或上游；框架可能先构造依赖客户端，已创建的客户端仍会关闭。

| 客户端异常 | HTTP 状态 | 固定 `detail` |
| --- | --- | --- |
| `GitHubNotFoundError` | `404` | `仓库或 PR 不存在或不可公开访问。` |
| `GitHubRateLimitError` | `503` | `GitHub 请求受到限流，请稍后重试。` |
| `GitHubForbiddenError` | `502` | `GitHub 拒绝访问该仓库或 PR。` |
| `GitHubRedirectError` | `502` | `GitHub 返回了重定向，请使用仓库当前的主页地址。` |
| `GitHubUpstreamError` | `502` | `GitHub 返回了无效或非预期的 PR 文件列表响应。` |
| `GitHubTimeoutError` | `504` | `GitHub 请求超时。` |
| `GitHubNetworkError` | `502` | `GitHub 网络请求失败。` |

状态分类沿用 PR 概览：404、429、403 且剩余额度为 0、300–399 及其他非 200/403 状态无需读取正文。其余 403 受限解析为 JSON 对象，用字符串 `message` 中的明确限流信息区分限流和普通拒绝；无效 JSON、非对象、编码不支持或正文超限仍是上游异常。200 则要求文件数组。

正文超限返回 **502**，不是文件审查业务限制的 422。HTTPX 异常转换覆盖连接、读取和上下文退出；响应始终通过上下文管理关闭，客户端仍可复用。路由只转换查询调用阶段的七类具体异常，在处理范围外返回模型，不捕获基类、文件专用异常或所有程序错误，不泄露上游正文与底层异常文本，也不调用 `review_python`。

### POST /api/v1/github/pull-request/file-review

读取 PR 头提交中的一个 Python 文件，再审查该文件的完整源码。头提交是查询 PR 时返回的来源分支最新提交；文件请求使用它的完整 SHA，因此不会因随后分支移动而改读另一版本。它与读取默认分支的 `/api/v1/github/file-review` 分开。

请求只有三个字段，均为必填，不接受额外字段：

| 字段 | 规则 |
| --- | --- |
| `repository_url` | 严格字符串，长度 1–2048，使用既有 GitHub 仓库主页 URL 规则，合法输入原样保留 |
| `pull_number` | 真正的整数，范围 1–2147483647；拒绝布尔值、浮点数和数字字符串 |
| `file_path` | 严格字符串，长度 1–512，复用上文 ASCII 路径段、小写 `.py`、仅 `/` 分隔符等规则；不接受绝对路径或独立的 `..` 路径段 |

以下请求和响应均为**模拟格式示例，没有访问示例仓库**：

```json
{
  "repository_url": "https://github.com/example/repo",
  "pull_number": 1,
  "file_path": "src/example.py"
}
```

```json
{
  "repository_url": "https://github.com/example/repo",
  "pull_number": 1,
  "file_path": "src/example.py",
  "head_repository_url": "https://github.com/example/contributor-repo",
  "head_sha": "0123456789abcdef0123456789abcdef01234567",
  "review": {
    "language": "python",
    "issue_count": 0,
    "issues": []
  }
}
```

响应恰好包含上面六个必填字段。前三个保留请求身份，`head_repository_url` 记录经过验证的实际来源仓库，允许与目标仓库不同的公开 fork；`head_sha` 必须是 40 位小写十六进制字符串。`review` 复用 `ReviewResponse`，不返回完整源码或 diff。空文件返回零问题；语法错误仍返回 HTTP 200，并在审查结果中包含 `PY_SYNTAX`。问题行号对应完整文件，不是 diff 行号。

#### 两阶段读取与固定提交

`fetch_pull_request_python_file(repository_url, pull_number, file_path)` 在任何网络调用前验证全部三个输入。成功路径只发送下面两次 GET，目标主机均固定为 `api.github.com`：

```text
https://api.github.com/repos/{owner}/{repo}/pulls/{pull_number}
https://api.github.com/repos/{head_owner}/{head_repo}/contents/{file_path}?ref={head_sha}
```

单文件和批量审查都先按 PR 概览的 14 个字段校验第一份响应，核对 PR 编号、仅含 ASCII 的完整网页链接及提交 SHA。客户端不访问该链接。校验通过后，客户端从同一份 `head` 中读取 `repo`。`head.repo.full_name` 必须恰好由两个合法路径段组成，`private` 必须是布尔值，且只有公开仓库可用于读取文件。

| GitHub 返回的 PR 数据 | 文件审查接口的处理 |
| --- | --- |
| `head` 缺失、类型不符合要求，或其中缺少 `ref` 或 `sha` | 返回 502。先检查 PR 数据是否有效，再判断来源仓库是否可用 |
| 概览有效，但 `head.repo` 字段缺失，或仓库名称、字段类型无效 | 返回 502，表示上游数据无效 |
| 概览有效，`head.repo` 明确为 `null`，或仓库信息有效且 `private` 为 `true` | 返回 422，表示来源仓库不可用于公开文件审查 |

以上情形都只查询一次 PR 详情。单独查询 PR 概览时，客户端允许响应中缺少 `head.repo`。

第一份响应关闭后才请求来源仓库的 Contents API，`ref` 只使用已验证的完整 `head_sha`。不接受调用者指定来源仓库、分支或提交；不回退到默认分支，不另查仓库元数据，不请求文件列表，不访问 `download_url`、`raw_url`、`html_url` 或其他响应链接。**该路径不必属于 PR 的变更文件列表**，只需在这个来源提交中存在且符合读取限制；接口不证明文件“本次发生了变更”。

#### PR 文件的大小、编码与资源限制

| 对象 | 上限或验证 |
| --- | --- |
| PR 原始 HTTP 正文 | 1,048,576 字节（1 MiB） |
| Contents 原始 HTTP 正文 | 65,536 字节 |
| Base64 字符串 | 仅移除 CR/LF 后最多 26,668 个字符 |
| 实际源码 | 最多 20,000 字节，声明大小必须与实际解码大小一致 |

两阶段均按原始流逐块读取，先检查再加入缓冲区，不信任 `Content-Length`；超限后停止消费后续流块。两次请求各设置 `Accept-Encoding: identity`，拒绝非 identity 内容编码，不先解压或完整下载无界正文。JSON 严格使用 UTF-8，必须是对象。

文件复用既有解码器：验证 `path`、`name`、文件类型、`base64` 编码和大小；Base64 使用严格校验，不补 padding、不忽略空格或其他非法字符，源码再严格按 UTF-8 解码。拒绝显式符号链接、子模块标记及不支持的编码；仍沿用 Contents API 可能返回链接目标普通文件内容的识别边界，未增加 Git Trees 查询。

请求建立、流式读取及上下文退出时的 HTTPX 超时或请求异常均转换为固定说明。每份响应都通过上下文管理关闭，第一份失败时不发送第二次请求，客户端仍可复用；生产依赖在整个 API 请求结束时关闭客户端。路由只在下载调用周围转换约定异常，之后把完整源码原样交给 `review_python` 一次；审查器和响应组装中的程序错误不会被伪装成下载错误。

#### PR 文件审查错误响应

输入验证的 422 保留只含 `loc`、`type`、`msg` 的错误数组。非法路径 `../example.py` 的位置精确为 `["body","file_path"]`，不会调用文件读取方法或上游；框架可能先创建依赖客户端，已创建的客户端仍会关闭。下面三类文件业务错误的 422 则使用固定 `detail` 字符串。

| 客户端异常 | HTTP 状态 | 固定 `detail` |
| --- | --- | --- |
| `GitHubNotFoundError` | `404` | `仓库、PR、提交或文件不存在或不可公开访问。` |
| `GitHubRateLimitError` | `503` | `GitHub 请求受到限流，请稍后重试。` |
| `GitHubForbiddenError` | `502` | `GitHub 拒绝访问该仓库、PR 或文件。` |
| `GitHubRedirectError` | `502` | `GitHub 返回了重定向，请使用仓库当前的主页地址。` |
| `GitHubUpstreamError` | `502` | `GitHub 返回了无效或非预期的 PR 文件读取响应。` |
| `GitHubTimeoutError` | `504` | `GitHub 请求超时。` |
| `GitHubNetworkError` | `502` | `GitHub 网络请求失败。` |
| `GitHubFileTooLargeError` | `422` | `Python 文件超过大小限制，最多允许 20000 字节。` |
| `GitHubUnsupportedFileError` | `422` | `GitHub 文件类型或编码不受支持。` |
| `GitHubPullRequestSourceUnavailableError` | `422` | `PR 来源仓库不可用于公开文件审查。` |

正文超限、无效 JSON/Base64 或文件身份不符返回 **502**。声明文件大小、Base64 字符数或实际源码超过文件配额时，返回文件过大的 **422**；通过这些上限检查后，声明大小与实际解码大小不一致则返回 **502**。404、429、403 且剩余额度为 0、重定向及其他非 200/403 状态可在读取正文前分类；其余 403 按对应阶段的正文限制解析，用明确的限流消息区分限流和普通拒绝访问。原始上游正文、异常文本及源码均不透传。

### POST /api/v1/github/pull-request/batch-file-review

读取同一个 PR 头提交中的 1–3 个指定 Python 文件；全部下载成功后，再逐个审查完整源码。这是独立于单文件路由的批量入口，不接收或审查 diff，也不验证这些路径属于 PR 的变更文件列表。

请求只有三个必填字段，不接受额外字段：

| 字段 | 规则 |
| --- | --- |
| `repository_url` | 严格字符串，长度 1–2048，复用 GitHub 仓库主页 URL 规则，合法输入原样保留 |
| `pull_number` | 真正的整数，范围 1–2147483647，拒绝布尔值、浮点数和数字字符串 |
| `file_paths` | 必须是 JSON 数组，对应客户端的普通 `list`；包含 1–3 个不同的严格字符串，每项长度 1–512，复用 ASCII 路径段、小写 `.py` 和 `/` 分隔符规则 |

路径保留输入顺序、原始大小写；重复比较区分大小写，不排序、不自动去重或规范化。直接调用模型或客户端时也不把元组、集合、字符串或列表子类转换为合法输入。全部路径验证完成前，不进行任何上游请求。

以下为**模拟格式示例，没有访问示例仓库或文件**：

```json
{
  "repository_url": "https://github.com/example/repo",
  "pull_number": 1,
  "file_paths": ["src/first.py", "src/second.py"]
}
```

```json
{
  "repository_url": "https://github.com/example/repo",
  "pull_number": 1,
  "head_repository_url": "https://github.com/example/contributor-repo",
  "head_sha": "0123456789abcdef0123456789abcdef01234567",
  "files": [
    {
      "file_path": "src/first.py",
      "review": {"language": "python", "issue_count": 0, "issues": []}
    },
    {
      "file_path": "src/second.py",
      "review": {"language": "python", "issue_count": 0, "issues": []}
    }
  ]
}
```

响应恰好有五个顶层必填字段：`repository_url`、`pull_number`、`head_repository_url`、`head_sha`、`files`。前两个保留请求身份；整批共用一个已验证的公开来源仓库和 40 位小写十六进制 SHA。`files` 按请求顺序返回，每项只含 `file_path` 与既有的 `review`，不返回源码、逐文件来源、失败项或部分成功结果。

#### 一次查询 PR、顺序下载与失败边界

`fetch_pull_request_python_files(repository_url, pull_number, file_paths)` 先验证并复制完整路径列表，只查询一次 PR。来源仓库、ASCII 链接身份、编号与 SHA 沿用单文件接口的校验；第一份响应关闭后，才按输入顺序逐个读取文件，所有请求主机固定为 `api.github.com`：

```text
GET https://api.github.com/repos/{owner}/{repo}/pulls/{pull_number}
GET https://api.github.com/repos/{head_owner}/{head_repo}/contents/{file_path_1}?ref={head_sha}
GET https://api.github.com/repos/{head_owner}/{head_repo}/contents/{file_path_2}?ref={head_sha}
```

有第三个路径时再发送第三次 Contents GET。成功路径共 `1 + N` 次请求，最多四次；不循环调用单文件方法重新查询 PR，不重试、不并发，不请求文件列表、仓库元数据、下载链接或其他响应 URL，不回退默认分支。

每个文件复用上一节的限制：原始 Contents 正文最多 65,536 字节，Base64 仅去除 CR/LF 后最多 26,668 字符，源码最多 20,000 字节，严格校验 Base64、UTF-8、文件身份及声明/实际大小。PR 正文仍最多 1 MiB；流式超限即停止读取，每份响应均关闭。三个文件源码合计最多 60,000 字节，由文件数量和逐文件上限共同约束；没有额外的整批总耗时、CPU、内存或并发隔离保证。符号链接识别边界与单文件接口相同。

**任一文件下载、解码或校验失败，立即停止，不再请求后续文件，不返回部分结果，而且审查器调用次数为零。** 已下载的内容只保留在内存中。只有整批下载成功，路由才按输入顺序将每份完整源码原样交给 `review_python` 一次，不执行、导入或保存源码。每个文件独立返回问题，行号对应各自完整文件；空文件可返回零问题，语法错误是 HTTP 200 中的 `PY_SYNTAX`，不会被当成下载失败。

客户端在成功或下载异常后仍可复用；生产依赖在 API 请求结束时关闭客户端。路由只在下载调用周围转换上一节表中的十类具体异常，状态码和固定 `detail` 完全一致。输入验证的 422 是仅含 `loc`、`type`、`msg` 的错误数组，例如空 `file_paths` 的位置精确为 `["body","file_paths"]`；文件过大、编码/类型不支持、来源不可用的 422 则是固定字符串。审查器及响应组装位于下载异常处理之外，程序错误不会被改写为下载错误。

### 仓库元数据查询与文件审查的错误响应

输入验证沿用现有自定义处理器。例如，仓库元数据查询请求体为 `{}` 时返回 HTTP 422：

```json
{
  "detail": [
    {"loc": ["body", "repository_url"], "type": "missing", "msg": "Field required"}
  ]
}
```

`loc` 表示错误位置，`type` 表示错误类别，`msg` 是说明；错误项不包含原始输入或内部校验上下文。客户端错误使用固定的 `detail` 字符串，例如仓库元数据接口的 HTTP 404：

```json
{"detail": "仓库不存在或不可公开访问。"}
```

| HTTP 状态 | 实际含义 |
| --- | --- |
| `200` | 请求成功；源码审查发现问题（包括 `PY_SYNTAX`）仍属于正常审查结果 |
| `422` | 请求体、字段类型、长度、URL 或文件路径验证失败时不发送上游请求；文件过大或不支持类型/源码编码也返回 422，但可能已读取上游响应 |
| `404` | GitHub 返回 404，仓库或文件不存在，或不可匿名公开访问；具体说明依接口而定 |
| `502` | 普通 GitHub 403、重定向、其他非预期上游状态、无效响应数据或网络请求错误 |
| `503` | GitHub 429，或有明确证据属于限流的 GitHub 403 |
| `504` | HTTPX 连接、读取、写入或连接池等待超时 |

**普通 403 不会自动被认定为限流。** 只有 `X-RateLimit-Remaining` 去除首尾空白后为 `0`，或者消息明确包含 `API rate limit` / `secondary rate limit`（忽略大小写），才将 403 归为限流。GitHub 的其他状态也不会原样透传。

限流时，HTTP 503 的响应为：

```json
{"detail": "GitHub 请求受到限流，请稍后重试。"}
```

仓库元数据接口的其余固定说明保留为 `GitHub 拒绝访问该仓库。`、`GitHub 返回了重定向，请使用仓库当前的主页地址。`、`GitHub 返回了无效或非预期的响应。`、`GitHub 网络请求失败。` 和 `GitHub 请求超时。`。路由不直接返回客户端异常字符串、上游 JSON 或请求头。

文件审查路由将九种明确客户端异常映射如下，说明文本固定，不使用底层异常字符串：

| 客户端异常 | HTTP 状态 | `detail` |
| --- | --- | --- |
| `GitHubNotFoundError` | `404` | `仓库或文件不存在或不可公开访问。` |
| `GitHubRateLimitError` | `503` | `GitHub 请求受到限流，请稍后重试。` |
| `GitHubForbiddenError` | `502` | `GitHub 拒绝访问该仓库。` |
| `GitHubRedirectError` | `502` | `GitHub 返回了重定向，请使用仓库当前的主页地址。` |
| `GitHubUpstreamError` | `502` | `GitHub 返回了无效或非预期的文件响应。` |
| `GitHubTimeoutError` | `504` | `GitHub 请求超时。` |
| `GitHubNetworkError` | `502` | `GitHub 网络请求失败。` |
| `GitHubFileTooLargeError` | `422` | `Python 文件超过大小限制，最多允许 20000 字节。` |
| `GitHubUnsupportedFileError` | `422` | `GitHub 文件类型或编码不受支持。` |

请求模型验证失败的 `detail` 为数组，每项仅含 `loc`、`type`、`msg`；文件业务限制错误的 `detail` 为固定字符串。文件响应体超限、无效 JSON/Base64、字段类型错误或声明大小不一致等仍为 502。不能笼统地把“非文件响应”都写成 422：目录列表不是 JSON 对象，实际归为 `GitHubUpstreamError`；具备必要字段但含不支持类型、显式链接或子模块标记的对象才可能归为 `GitHubUnsupportedFileError`。文件路由只转换下载阶段的九种异常，不掩盖审查器或响应组装的程序错误。

## GitHub 查询的安全与资源管理

- **校验原始字符串后再解析。** 拒绝空白、控制字符、百分号编码和反斜杠，防止解析器清理字符后产生歧义。
- **协议和域名精确匹配。** 仅接受 HTTPS 和 `github.com`，不允许用户信息、显式端口、查询参数或片段，包括空的 `?`、`#`。
- **路径采用明确的字符规则。** 只允许 `/owner/repo` 和最多一个末尾斜杠。owner 仅允许 ASCII 字母、数字及单个内部连字符；repo 仅允许 ASCII 字母、数字、点、下划线和连字符，不能是独立的 `.` 或 `..`，也不能以 `.git` 结尾（忽略大小写）。
- **固定 HTTP 请求目标。** 客户端只用已验证的 owner、repo、文件相对路径或严格 PR 编号构造 `/repos/{owner}/{repo}`、`/repos/{owner}/{repo}/contents/{file_path}`、`/repos/{owner}/{repo}/pulls/{pull_number}` 或 `/repos/{owner}/{repo}/pulls/{pull_number}/files`；文件列表另传经过验证的页码和固定每页数量，PR 文件审查另用经过验证的来源仓库与完整 SHA 构造 Contents 请求。完整目标主机始终为 `https://api.github.com`。不请求用户提交的完整 URL，也不访问 `download_url`、PR `html_url` 等上游链接，不接受用户指定的 API 地址、请求头或认证信息。这用于防止 SSRF，即诱导服务器请求任意地址。
- **不跟随重定向，保持 TLS 证书验证。** 不访问上游 `Location` 指定的目标。
- **匿名读取公开信息。** 不需要配置 GitHub Token，也不发送 `Authorization`。匿名请求受到 GitHub API 限额约束，多个调用者可能共享服务器来源 IP 的额度；具体规则以 [GitHub 官方限额文档](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api) 为准。
- **设置明确超时。** connect 为 3 秒，read、write、pool 各为 5 秒；这些是不同网络阶段的超时，不是整个请求总耗时最多 5 秒。
- **清理连接和响应流。** 六个 GitHub 路由复用同一依赖管理方式，每次请求创建客户端并在成功或异常结束时关闭；文件、PR 概览、文件列表、PR 单文件及批量读取的响应流均通过上下文管理释放。客户端支持 `with`、`close()` 和公开的 `is_closed`；模块导入时不创建长期存活的 HTTP 客户端。
- **限制错误信息。** 元数据经过响应模型验证，文件经过字段、大小和解码校验，PR 概览经过有界正文、严格模型和身份核对，文件列表经过独立正文、数组和元数据校验，明确的查询错误返回固定说明；原始错误正文和底层异常文本不直接透传。
- **校验文件链接标记但不作绝对保证。** 文件读取拒绝显式链接和子模块标记；Contents API 可能返回仓库内符号链接目标的普通文件内容，因此不能证明原路径一定不是链接。

URL、文件路径、PR 编号和页码纯验证函数本身不进行 DNS 或 HTTP 请求；仓库、文件或 PR 是否存在、是否可公开访问，需要后续实际 GitHub 响应确认。Python 源码只作为 AST 分析的数据，不执行、导入或保存。

## 当前限制与不支持的功能

- **Day 49 的验证范围。** [Windows 原生实网验收](#day-49-windows-原生实网验收)覆盖一个已关闭的公开 PR 和两个指定文件。四个接口分批通过，网络稳定性、其他机器访问和生产部署仍需单独验证。
- **Day 48 的验证范围。** [容器实网验收](#day-48-容器实网验收)覆盖一个已关闭的公开 PR 和两个指定文件。Windows 原生服务查询概览时出现连接超时。未验证其他机器访问、镜像发布或生产部署。
- **Day 47 的验证范围。** 离线测试模拟了 GitHub 返回无效 `head` 的情况。本机容器和 CI #87 的四个 PR 请求都在输入校验阶段返回了 422，未触发上游查询。此前对有效 PR 的实网验收仍对应各自记录的版本。
- **Day 46 的验证范围。** 本机容器和 CI #85 均通过 46 项 HTTP 检查。新增的第 9 项只提交 Python 源码。四个 PR 请求都在输入校验阶段返回 422，当时未通过容器向 GitHub 查询有效 PR。
- **Day 45 的验证范围。** 本机容器和 CI #83 均通过 45 项 HTTP 检查。其中四个 PR 请求只验证非法输入。当时未验证有效 PR 经容器访问 GitHub 的行为。
- **Day 44 的验证范围。** 本机容器和 CI #81 均通过 44 项 HTTP 检查。四个 PR 请求只验证非法输入，均未通过容器向 GitHub 查询有效 PR。
- **Day 43 的验证范围。** 本机容器和 CI #79 都通过 43 项 HTTP 检查。其中 4 个 PR 请求只验证非法输入，未向 GitHub 查询有效 PR。此前 CI #77 的 42 项检查对应 Day 42 功能提交。
- **仅审查 Python。** 接受提交的源码字符串、公开仓库默认分支中的单个受限 Python 文件，或 PR 头提交来源仓库中的一个/少量批量受限 Python 文件。批量最多三项，逐文件执行现有规则；不支持跨文件关系分析、其他语言、整个仓库扫描或代码 diff。可解析的 Python 语法取决于运行服务的解释器版本。
- **规则只匹配语法结构。** 不追踪函数别名、变量绑定、跨文件关系或 `builtins.eval(...)`、`obj.print(...)` 等属性调用；自定义同名函数也可能被提示。
- **异常类型元组只检查最外层元素。** 对布尔表达式、常量、带单层正负号的数字、f-string、容器和生成器表达式，审查器按元素的书写顺序报告问题。它不会推断函数返回值或 `*` 展开后的元素。某个表达式没有触发规则，仍可能在运行时出错。
- **可变默认参数的匹配范围。** 规则匹配直接作为默认值的列表、字典、集合字面量或推导式。变量、构造器调用、生成器表达式和元组内部的可变对象超出范围。`warning` 提示多次调用可能共享对象，实际是否修改对象取决于函数逻辑。
- **广泛捕获后仅 `pass` 按分支提醒。** 审查器检查直接名称及元组最外层的名称，一个分支最多收到一条 `PY_BROAD_EXCEPT_PASS` 警告。它不解析别名、属性或嵌套元组，也不追踪名称绑定。若 `Exception` 或 `BaseException` 被重新定义，仍可能提示。处理体必须恰好是一条 `pass`。
- **`finally` 规则只检查块里的直接 `return`、`break` 和 `continue`。** 条件和循环里的嵌套跳转、内层函数里的返回超出匹配范围。嵌套的 `try` 仍会独立检查自己的 `finally`。
- **不是完整的 Python 正确性检查。** `PY_SYNTAX` 表示 AST 解析失败，不代表能发现所有编译阶段或运行时错误。注释和普通字符串中的规则名称不会触发问题；字符串插值表达式中的真实调用仍会被遍历。
- **提示需要结合上下文判断。** `print()` 有时是正常输出；`PY_PRINT` 只是提示，并不自动认定代码有缺陷。
- **不提供完整安全分析或安全保证。** 当前规则不是完整的漏洞扫描；不会在沙箱中执行源码，也不为每次审查请求启动独立进程。已有源码长度、远程文件字节和文件响应体大小限制，但不能替代完整的 CPU、内存、并发及总耗时资源隔离，提供 Docker 运行方式也不等于已有完整生产防护。
- **GitHub 范围受限。** 支持公开仓库元数据、默认分支单文件审查、公开 PR 概览、单页变更文件元数据及 PR 头提交单文件/少量批量审查；不审查 PR diff、不判断可合并性，不支持私有来源仓库、Token、webhook 或自动发布评论；GitHub Actions 仅负责验证本项目。
- **GitHub 客户端没有重试、缓存或认证。** 当前也没有调用方鉴权或应用级请求限流；PR 单文件审查成功需要两次上游 GET，批量需要 `1 + N` 次、最多四次，可能分别消耗匿名额度。文件有受限响应体和源码配额，PR 概览、文件列表和 PR 文件读取的概览阶段各有独立 1 MiB 正文上限，仓库元数据尚无相同的流式正文限制，不属于完整生产防护。
- **PR 文件审查不是变更行审查。** 来源由单次 PR 响应确定，只接受响应中声明公开且名称有效的仓库，再用固定 SHA 读取整个文件；不验证它属于文件列表，不审查 patch 或只筛选新增行，不回退默认分支。来源删除、访问权限变化或指定提交/文件不可读时仍会失败。
- **PR 文件列表只是单页元数据。** 每次最多 30 项，页码上限 100 是项目策略；不自动翻页、不声明总数或下一页、不保证跨页快照一致性。原始响应中的 `patch` 计入大小限制，但不返回或审查；文件名也不是经验证的 Python 下载路径。
- **网络配置固定。** `trust_env=False`，不会自动采用环境代理或自定义证书变量；需要代理或企业证书的环境可能无法直接连接。2026-10-30 已完成最小应用实网验收，但期间也遇到匿名限流和连接超时，不保证所有网络环境或后续请求始终可用；其他机器访问和生产部署仍未验收。
- **本机监听验收范围有限。** Day 7—Day 9 当时只验证健康、文档及源码审查，未调用当时两个 GitHub 路由。Day 10 十项容器 HTTP 增加 PR 非法编号的 422，Day 11 十一项增加非法文件页码，Day 12 十二项增加非法 PR 文件路径，Day 13 十三项增加空批量路径列表，Day 14 十四项再增加本地源码的可变默认参数检查，Day 15 十五项增加广泛捕获后仅 pass 的本地源码检查，Day 16 十六项增加字面量身份比较检查，Day 17 十七项增加重复字典字符串键检查，Day 18 十八项增加 `finally` 中直接 `return` 检查，Day 19 十九项增加直接 `continue` 检查，Day 20 二十项增加异常类型中的布尔表达式检查，Day 21 二十一项增加断言元组检查，Day 22 二十二项增加抛出常量字面量检查，Day 23 二十三项增加异常原因字面量检查，Day 24 二十四项增加异常类型字面量检查，Day 25 二十五项增加异常类型元组检查，Day 26 二十六项增加异常类型容器字面量检查，Day 27 二十七项增加抛出容器字面量检查，Day 28 二十八项增加异常原因容器字面量检查。Day 29 二十九项增加可变默认参数推导式检查。Day 30 三十项增加异常类型容器推导式检查。Day 31 三十一项增加直接抛出容器推导式检查。Day 32 三十二项增加直接使用容器推导式作为异常原因的检查。Day 33 三十三项增加直接使用生成器表达式作为异常类型的检查。Day 34 三十四项增加直接抛出生成器表达式的检查。Day 35 三十五项增加生成器直接用作异常原因的检查。Day 36 三十六项增加直接抛出 f-string 的检查。Day 37 三十七项增加直接把 f-string 用作异常原因的检查。Day 38 三十八项增加直接把 f-string 用作异常类型的检查。Day 39 三十九项增加异常类型元组中的 f-string 检查。Day 40 四十项增加异常类型元组中的容器检查。Day 41 的 41 项检查新增了异常类型元组中的生成器表达式。Day 42 的 42 项检查新增了异常类型元组中的布尔表达式。Day 43 的 43 项检查新增了异常类型中的带符号数字检查。Day 44 的 44 项检查新增了直接抛出带符号数字的场景。Day 45 的 45 项检查新增了把带符号数字用作异常原因的场景。Day 46 的 46 项检查新增了通过元组广泛捕获异常后仅执行 `pass` 的场景。这些冒烟检查均未查询有效 PR。Day 48 另行验证了本机容器访问 GitHub 的流程。
- **CI 验证范围有限。** CI #11、CI #14、CI #16、CI #18、CI #21、CI #23、CI #25、CI #27、CI #29、CI #31、CI #33、CI #35、CI #37、CI #39、CI #41、CI #43、CI #45、CI #47、CI #49、CI #51、CI #53、CI #55、CI #57、CI #59、CI #61、CI #63、CI #65、CI #67、CI #69、CI #71、CI #73、CI #75、CI #77、CI #79、CI #81、CI #83 和 CI #85 分别绑定 Day 10—Day 46 的指定功能提交，各自的两个 job 均通过。Day 22 的 CI #37 已验证 Ubuntu 开发环境及运行镜像的二十二项回环 HTTP。Day 23 的 CI #39 也确认镜像构建、回环 HTTP 冒烟和清理步骤成功。Day 24 的 CI #41 完成二十四项容器回环 HTTP 检查。Day 25 的 CI #43 完成二十五项。Day 26 的 CI #45 完成二十六项。Day 27 的 CI #47 完成二十七项。Day 28 的 CI #49 完成二十八项。Day 29 的 CI #51 完成二十九项。Day 30 的 CI #53 完成三十项。Day 31 的 CI #55 完成三十一项。Day 32 的 CI #57 完成三十二项。Day 33 的 CI #59 完成三十三项。Day 34 的 CI #61 完成三十四项。Day 35 的 CI #63 完成三十五项。Day 36 的 CI #65 完成三十六项。Day 37 的 CI #67 完成三十七项。Day 38 的 CI #69 完成三十八项。Day 39 的 CI #71 完成三十九项。Day 40 的 CI #73 完成四十项。Day 41 的 CI #75 完成四十一项。Day 42 的 CI #77 完成四十二项。Day 43 的 CI #79 完成四十三项。Day 44 的 CI #81 完成四十四项。Day 45 的 CI #83 完成四十五项。Day 46 的 CI #85 完成四十六项。容器冒烟中的四个 PR 请求只检查非法输入。Day 9 原验收器退出 1 与后续端口补查分别保留；Day 10 概览、Day 11 文件列表、Day 12 头提交单文件及 Day 13 两个指定文件的批量审查另有 Windows 进程内实网记录。Ubuntu 原生纯运行环境、镜像发布、其他机器访问和生产部署仍待单独验收。
- **没有 AI 审查。** 不调用 LLM（大语言模型）或付费 AI API，不生成 AI 修复建议。
- **没有产品前端、数据库或审查记录持久化。** `/docs` 是 FastAPI 提供的接口调试文档。

## 手动验证

以下为开发启动默认端口 `8000` 的手动示例。保持服务运行，在另一个 PowerShell 窗口执行；若采用上面的 `--port 0` 方式，先将 URL 中端口替换为本次启动日志的实际值：

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health'

$reviewResult = Invoke-RestMethod -Method Post `
    -Uri 'http://127.0.0.1:8000/api/v1/reviews' `
    -ContentType 'application/json' `
    -Body '{"code":"print(123)"}'
$reviewResult | ConvertTo-Json -Depth 5
```

第一个请求应返回 `status: ok`；第二个应返回 `language: python`、`issue_count: 1` 和一条 `PY_PRINT` 提示。也可在 `/docs` 页面直接试用接口。

上面的健康检查和源码提交接口不需要 GitHub 网络。访问 `/docs` 也不会自动查询 GitHub。在文档页面提交合法的元数据、默认分支文件审查、PR 概览、文件列表或 PR 头提交单文件/批量审查请求会发出真实 GitHub 请求。Day 5 和 Day 10 至 Day 13 的实网结果见各自的历史记录。通过实际端口查询公开 PR 的结果见 [Day 48 容器实网验收](#day-48-容器实网验收)和 [Day 49 Windows 原生实网验收](#day-49-windows-原生实网验收)。

## 运行自动化测试

按上文安装对应平台的开发锁后，在 `backend` 目录执行，无需另行启动服务。Windows PowerShell：

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Linux 的同一命令为 `.venv/bin/python -m pytest -q`。

`pyproject.toml` 已将测试发现目录设置为 `tests`，并将 `backend` 加入测试导入路径，所以命令无需额外修改 `PYTHONPATH`。`TestClient` 在进程内调用接口，不需要真实 GitHub 或 AI 服务。

现有测试验证健康检查、二十四种审查规则编号、结果排序、同一行多个问题、无问题代码、字符串和注释、长度边界、非法请求，以及提交的源码不会被执行。审查器测试使用 pytest 的临时目录确认写文件语句没有实际创建目标文件。

GitHub 模型测试覆盖合法 URL、伪装域名、路径及字符边界、严格类型和额外字段。客户端测试通过 HTTPX `MockTransport` 返回模拟响应或主动抛出超时、连接异常；它们不会等待真实网络超时。API 测试使用 FastAPI `TestClient`，覆盖七字段响应、422 格式、各类错误映射、异常文本脱敏和旧接口回归。

Day 5 的三个文件测试模块进一步覆盖相对 Python 路径、严格模型、文件响应体和源码大小边界、Base64/UTF-8 解码、显式链接标记及流关闭。API 集成测试使用真实客户端和真实审查器，只模拟上游传输，验证一次读取、原样审查、不回显源码、空文件与语法错误，以及下载失败时不进入审查器；含顶层 `raise RuntimeError` 的源码也只作为字符串被解析。

Day 10 的三份 PR 测试进一步覆盖严格编号、十四字段、Unicode 与 SHA、有界流读取、身份核对、状态分类、固定错误文本及响应/客户端关闭；API 测试保留非预期异常和响应验证失败，不把它们伪装成业务错误，当时检查五路由 OpenAPI 和旧接口兼容性；Day 11 加入第六个路由，Day 12 加入第七个路由，Day 13 再对精确断言作最小更新，加入第八个路由。

Day 11 的三份文件列表测试覆盖严格页码、每页 30 项、Unicode 文件名、六字段映射、有界正文、七类错误与关闭路径。API 测试保留真实生产依赖的 `with/yield`，确认每次请求独立创建、关闭客户端，不调用概览、文件下载或源码审查器；OpenAPI 精确断言已随 Day 13 更新为八个路由，文件列表业务约束保持原样。

Day 12 的三份 PR 文件审查测试分别为模型 160、客户端 106、API 63 项，覆盖两次固定 GET、公开来源与固定 SHA、全部输入在网络前验证、两种原始正文上限、严格解码、空文件、语法错误、十类固定错误、错误脱敏，以及连接、读取或响应退出失败时的资源关闭。API 使用真实客户端和审查器配合 MockTransport，验证源码只用于静态分析、下载错误不进入审查器，以及审查器/响应组装异常不被下载错误处理吞掉。

GitHub 测试阻断真实外部 HTTP 和 DNS；依赖覆盖结束时恢复，资源测试也通过替换构造器的传输层执行生产 `with/yield`，验证每次请求独立创建并关闭客户端。`test_smoke_http.py` 则允许临时标准库回环 HTTP 服务，用 `sys.executable -B` 运行真实脚本子进程，记录实际请求；错误路由、状态或字段位置必须失败，包含 `python -O` 反例。子进程有超时，服务在 `finally` 中关闭并确认线程退出及端口释放。这些模拟服务测试不导入应用，也不验证真实应用、GitHub、DNS、TLS 或部署。

Day 13 新增模型 151、客户端 149、API 90 项离线用例，验证严格的 1–3 路径列表、顺序与大小写、同一来源和 SHA、成功 `1 + N` 请求、各文件阶段失败即停止且零次审查、两种正文及解码边界、十类错误和资源释放。批量 API 使用真实客户端、审查器和生产依赖搭配模拟上游；旧七路由的行为与八路由 OpenAPI 兼容性另有回归检查。

Day 14 当时新增 46 项规则用例；源码 API 为 43 项、批量 API 为 91 项、冒烟测试为 69 项，验证可变默认参数编号、批量先下载后审查、精确响应及 `python -O`。这些历史数量不改写为后续版本的数量。

Day 15 新增 37 项广泛捕获后仅 pass 的规则用例；当时源码 API 为 50 项，覆盖新旧规则及多行定位；批量 API 为 92 项，每次审查前显式确认全部四个下载响应已关闭。冒烟模拟服务测试为 84 项，新增数量、编号、严重程度、第 3 行定位及错误行号反例，并保留 `python -O` 成功与失败、线程关闭和端口释放检查。

Day 16 新增 77 项规则用例，覆盖类型、带符号数字的匹配边界、链式逐对匹配、多行定位和排序。源码 API 62 项和批量 API 93 项验证新编号及其既有响应结构。99 项模拟服务测试检查新增场景的状态、数量、编号、级别、行号和 `python -O` 下的失败行为。

Day 17 新增 21 项重复字符串键用例。源码 API 63 项验证新编号及完整响应，PR 批量 API 94 项验证各文件的报告数和行号。109 项模拟服务测试包含状态、数量、编号、级别、行号和 `python -O` 下拒绝错误行号的验证。

Day 18 新增 14 项 `finally` 规则用例。源码 API 64 项验证编号枚举和精确响应，PR 批量 API 95 项覆盖不同文件的警告数和行号。113 项模拟服务测试包含 `python -O` 下拒绝错误数量、编号、级别和行号的四个新用例。

Day 19 新增 11 项直接循环跳转用例。源码 API 共 65 项，PR 批量 API 共 96 项。117 项模拟服务测试包含四个新增反例，确认 `python -O` 下新场景的数量、编号、级别或行号错误都会使冒烟脚本失败。

Day 20 新增 13 项异常捕获规则用例，源码 API 共 66 项，PR 批量 API 共 97 项。121 项模拟服务测试包含四个新增反例，确认 `python -O` 下错误的数量、编号、级别或行号均会使新增场景失败。

Day 21 新增 15 项断言元组规则用例，源码 API 共 67 项，PR 批量 API 共 98 项。125 项模拟服务测试新增四种错误响应，验证 `python -O` 下脚本也会拒绝错误的警告数量、编号、级别或行号。

Day 22 新增 17 项抛出常量字面量用例，源码 API 共 68 项，PR 批量 API 共 99 项。129 项冒烟脚本测试包含四种新增的错误响应，验证 `python -O` 下也会拒绝错误的数量、编号、级别或行号。

Day 23 新增 17 项异常原因字面量用例，源码 API 共 69 项，PR 批量 API 共 100 项。133 项冒烟脚本测试包含四种新增的错误响应，验证 `python -O` 下也会拒绝错误的数量、编号、级别或行号。

Day 24 新增 26 项异常类型字面量用例，源码 API 共 70 项，PR 批量 API 共 101 项。137 项冒烟脚本测试包含四种新增错误响应，验证 `python -O` 下也会拒绝错误的问题数量、编号、级别或行号。

Day 25 将异常类型字面量测试扩展至 30 项，源码 API 共 71 项，PR 批量 API 共 102 项。142 项冒烟脚本测试包含五种元组结果错误，验证 `python -O` 下仍会拒绝问题数量、编号、级别、行号或顺序不符的响应。

Day 26 新增 19 项容器字面量规则用例，源码 API 共 72 项，PR 批量 API 共 103 项。146 项冒烟脚本测试包含四种新增错误响应，验证 `python -O` 下仍会拒绝问题数量、编号、级别或行号不符的响应。

Day 27 新增 17 项抛出容器字面量用例，源码 API 共 73 项，PR 批量 API 共 104 项。150 项冒烟脚本测试包含四种新增错误响应，验证 `python -O` 下仍会拒绝问题数量、编号、级别或行号不符的响应。

Day 28 新增 17 项异常原因容器字面量用例，源码 API 共 74 项，PR 批量 API 共 105 项。154 项冒烟脚本测试包含四种新增错误响应，验证 `python -O` 下仍会拒绝问题数量、编号、级别或行号不符的响应。

Day 29 将可变默认参数规则测试从 46 项扩展至 59 项。源码 API 共 75 项，PR 批量 API 共 106 项，冒烟脚本测试共 158 项。

Day 30 将异常类型容器规则测试从 19 项扩展至 27 项。源码 API 共 76 项，PR 批量 API 共 107 项，冒烟脚本测试共 162 项。

Day 31 将抛出容器规则测试从 17 项扩展至 24 项。源码 API 共 77 项，PR 批量 API 共 108 项，冒烟脚本测试共 166 项。

Day 32 将异常原因容器规则测试从 17 项扩展至 24 项。Day 31 的抛出容器规则测试移除一个已转入新规则正例的旧反例，共 23 项。源码 API 共 78 项，PR 批量 API 共 109 项，冒烟脚本测试共 170 项。

Day 33 新增 15 项异常类型生成器表达式用例。原容器规则测试中的生成器场景转入新规则正例，容器规则现有 26 项。源码 API 共 80 项，PR 批量 API 共 110 项，冒烟脚本测试共 174 项。

Day 34 新增 13 项抛出生成器表达式用例。原抛出容器规则中的生成器场景转入新规则正例，抛出容器规则现有 22 项。源码 API 共 81 项，PR 批量 API 共 111 项，冒烟脚本测试共 178 项。

Day 35 新增 14 项异常原因生成器表达式用例。两个旧规则测试中的直接原因生成器样例转入新规则覆盖，原因容器规则现有 23 项，抛出生成器规则现有 12 项。源码 API 共 82 项，PR 批量 API 共 112 项，冒烟脚本测试共 182 项。

Day 36 新增 12 项直接抛出 f-string 的用例。旧常量规则的 f-string 样例转入新规则覆盖，常量规则现有 16 项。源码 API 共 83 项，PR 批量 API 共 113 项，冒烟脚本测试共 186 项。

Day 37 新增 14 项异常原因使用 f-string 的用例。两份旧规则测试中的 `from f"…"` 样例转入新规则覆盖，原因常量规则现有 16 项，直接抛出 f-string 的规则现有 11 项。源码 API 共 84 项，PR 批量 API 共 114 项，冒烟脚本测试共 190 项。

Day 38 新增 19 项异常类型使用 f-string 的用例。源码 API 共 85 项，PR 批量 API 共 115 项，冒烟脚本测试共 194 项。

Day 39 的异常类型 f-string 规则测试共 34 项，源码 API 共 87 项，PR 批量 API 共 116 项，冒烟脚本测试共 201 项。四个文件比 Day 38 合计增加 25 项，全量测试从 3181 项增至 3206 项。

Day 40 的异常类型容器规则测试从 26 项增至 44 项，异常类型 f-string 规则测试仍为 34 项。源码 API 共 89 项，PR 批量 API 共 117 项，冒烟脚本测试共 209 项。这五个文件合计净增 29 项，全量测试从 3206 项增至 3235 项。

Day 41 的四份测试文件合计净增 24 项，全量测试从 3235 项增至 3259 项。

| 测试文件 | Day 40 | Day 41 | 新增 |
| --- | ---: | ---: | ---: |
| `test_except_generator_expression_rule.py` | 15 | 28 | 13 |
| `test_api.py` | 89 | 91 | 2 |
| `test_github_pull_request_batch_file_review_api.py` | 117 | 118 | 1 |
| `test_smoke_http.py` | 209 | 217 | 8 |

Day 42 的四份测试文件合计净增 27 项，全量测试从 3259 项增至 3286 项。

| 测试文件 | Day 41 | Day 42 | 净增 |
| --- | ---: | ---: | ---: |
| `test_except_boolean_operator_rule.py` | 13 | 27 | 14 |
| `test_api.py` | 91 | 93 | 2 |
| `test_github_pull_request_batch_file_review_api.py` | 118 | 119 | 1 |
| `test_smoke_http.py` | 217 | 227 | 10 |

Day 43 的四份测试文件合计净增 43 项，全量测试从 3286 项增至 3329 项。

| 测试文件 | Day 42 | Day 43 | 净增 |
| --- | ---: | ---: | ---: |
| `test_except_literal_rule.py` | 30 | 59 | 29 |
| `test_api.py` | 93 | 95 | 2 |
| `test_github_pull_request_batch_file_review_api.py` | 119 | 120 | 1 |
| `test_smoke_http.py` | 227 | 238 | 11 |

Day 44 的四份测试文件合计净增 30 项，全量测试从 3329 项增至 3359 项。

| 测试文件 | Day 43 | Day 44 | 净增 |
| --- | ---: | ---: | ---: |
| `test_raise_literal_rule.py` | 16 | 33 | 17 |
| `test_api.py` | 95 | 96 | 1 |
| `test_github_pull_request_batch_file_review_api.py` | 120 | 121 | 1 |
| `test_smoke_http.py` | 238 | 249 | 11 |

Day 45 的四份测试文件合计净增 32 项，全量测试从 3359 项增至 3391 项。

| 测试文件 | Day 44 | Day 45 | 净增 |
| --- | ---: | ---: | ---: |
| `test_raise_cause_literal_rule.py` | 16 | 33 | 17 |
| `test_api.py` | 96 | 97 | 1 |
| `test_github_pull_request_batch_file_review_api.py` | 121 | 122 | 1 |
| `test_smoke_http.py` | 249 | 262 | 13 |

Day 46 的四份测试文件合计净增 37 项，全量测试从 3391 项增至 3428 项。

| 测试文件 | Day 45 | Day 46 | 净增 |
| --- | ---: | ---: | ---: |
| `test_broad_except_pass_rule.py` | 37 | 59 | 22 |
| `test_api.py` | 97 | 99 | 2 |
| `test_github_pull_request_batch_file_review_api.py` | 122 | 123 | 1 |
| `test_smoke_http.py` | 262 | 274 | 12 |

Day 47 新增 18 项离线回归测试，全量测试从 3428 项增至 3446 项。

| 测试文件 | Day 46 | Day 47 | 净增 |
| --- | ---: | ---: | ---: |
| `test_github_pull_request_file_review_client.py` | 106 | 115 | 9 |
| `test_github_pull_request_batch_file_review_client.py` | 149 | 158 | 9 |

两份测试各覆盖 9 种情况。其中 6 种检查 `head` 缺失或取值为 `null`、数组、字符串、整数、布尔值。其余 3 种检查 `head` 只包含 `{"repo": null}`、单独缺少 `ref` 或单独缺少 `sha` 的情况。每种情况都要求客户端只向固定的 PR 地址发送一次 GET，抛出带固定说明的 `GitHubUpstreamError`，关闭响应和数据流，并保持客户端打开。

单独运行 `scripts/smoke_http.py` 时需要已启动的本机服务和真实端口。当前脚本通过 HTTP 检查 46 项行为，其中四个 PR 请求用于验证非法输入。模拟服务测试、实际容器 HTTP 和历史有效上游查询分别见各自的验收记录。

新增的解析器异常测试使用 `monkeypatch` 临时模拟失败，避免使用可能耗尽资源的输入来触发异常；这不等于验证了真实资源耗尽场景。

## 在本地运行全部质量检查

先按“环境准备”安装对应平台的开发锁，然后在 `backend` 目录执行。Windows PowerShell：

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m mypy app
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing -q
```

Linux：

```bash
.venv/bin/python -m pip check
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
.venv/bin/python -m mypy app
.venv/bin/python -m pytest --cov=app --cov-report=term-missing -q
```

这与 CI 中 Backend checks job 的检查内容和顺序一致：先独立执行 `pip check` 检查依赖冲突，再执行原四项检查。该 job 使用 setup-python 选出的解释器创建 `.venv`，之后安装和检查均显式使用 `.venv/bin/python`，不依赖跨步骤激活。Docker checks 是另一独立 job，不安装项目开发依赖。每条命令都应成功，不能只根据最后一条的结果判断所有检查通过。

如需确认没有弃用警告等问题，可将警告视为错误运行同一套测试：

```powershell
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing -q -W error
```

`-W error` 会让警告导致失败，不会隐藏警告；当前 CI 的测试命令未添加这个参数。

### mypy 类型检查

配置位于 `pyproject.toml` 的 `[tool.mypy]`：目标 Python 3.12，检查范围为 `app`，启用函数注解要求、函数内部检查、返回 `Any` 提醒及无用忽略提醒。当前没有对 `tests` 启用类型检查，也没有使用全局 `ignore_missing_imports`。

### pytest-cov 覆盖率报告

`--cov=app` 仅测量应用代码，`--cov-report=term-missing` 在终端列出未覆盖的位置。运行会生成 `.coverage` 数据文件，已由 `.gitignore` 忽略。

当前 CI 测量行覆盖率，未添加 `--cov-branch`，也未设置最低覆盖率门槛。若要单独检查分支覆盖率，可在测试命令中增加 `--cov-branch`；它与行覆盖率是不同的统计口径。

下列 Day 4—Day 10 均为历史记录，其中“本批”等措辞沿用当时的文档批次语境，不表示本次 README 同步重新执行过这些检查。原数字、失败、警告、提交绑定和链接保留。

### Day 4 本地验收记录（历史）

以下保留此前 Day 4 的本地验收记录：2026-10-29，Windows 虚拟环境，实际解释器 Python 3.14.6。它不代表后续批次重新执行检查，统计的代码也早于 Day 5。

| 检查 | Day 4 历史结果 | 退出码 |
| --- | --- | --- |
| pytest 与覆盖率 | `335 passed in 2.40s`；`app` 共 197 条可执行语句，未覆盖 0 条，行覆盖率 100% | `0` |
| Ruff 代码检查 | `All checks passed!` | `0` |
| Ruff 格式检查 | `11 files already formatted` | `0` |
| mypy | `Success: no issues found in 6 source files` | `0` |

该次测试输出没有列出警告，使用普通覆盖率命令，没有添加可选的 `-W error`。该次检查没有安装依赖、自动修复或格式化文件，也没有执行真实 GitHub API 请求。

该次本地通过本身不能证明 Python 3.12、Linux 或 GitHub 云端通过；后续 Day 4 远程 CI 记录见下文。100% 行覆盖率不代表验证了所有输入组合或分支；当前没有性能基准。

### Day 5 本地全量验收记录（历史，提交前）

执行日期：2026-10-29（本机时区 UTC+08:00）。当时使用已有的 `backend/.venv`，实际解释器为 **Python 3.14.6**，覆盖率报告平台为 `win32`。CI 和静态检查的目标为 Python 3.12，该次本地验收没有切换解释器。这是此前记录，本批文档同步未重新执行。

以下命令在当时的 `backend` 目录依次执行，每项均记录了实际退出码：

| 命令 | Day 5 本地历史输出摘要 | 退出码 |
| --- | --- | --- |
| `.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing -q` | `691 passed in 7.18s`；333 条可执行语句，未覆盖 0 条，`app` 行覆盖率 100% | `0` |
| `.\.venv\Scripts\python.exe -m ruff check .` | `All checks passed!` | `0` |
| `.\.venv\Scripts\python.exe -m ruff format --check .` | `14 files already formatted` | `0` |
| `.\.venv\Scripts\python.exe -m mypy app` | `Success: no issues found in 6 source files` | `0` |

覆盖率报告的各模块记录如下；`Missing` 列全部为空，没有未覆盖行号：

| 模块 | 可执行语句 | 未覆盖 | 行覆盖率 |
| --- | --- | --- | --- |
| `app/__init__.py` | 0 | 0 | 100% |
| `app/github_client.py` | 157 | 0 | 100% |
| `app/main.py` | 65 | 0 | 100% |
| `app/reviewer.py` | 12 | 0 | 100% |
| `app/rules.py` | 23 | 0 | 100% |
| `app/schemas.py` | 76 | 0 | 100% |
| 合计 | 333 | 0 | 100% |

该次四项检查首次运行即通过，状态为 **Day 5 本地全量验收通过**，没有当次失败或修复重跑记录。pytest 无失败，输出未列出警告。当时只运行了一次全量 pytest，未另外运行不带覆盖率的全量测试。

该记录的统计口径为 `--cov=app` 的行覆盖率，没有添加 `--cov-branch`、覆盖率门槛、警告过滤、测试排除或其他改变统计口径的参数。当前配置没有最低覆盖率门槛；100% 仅说明当时测试执行了所有计入统计的应用代码行，不能证明所有分支、输入组合或安全边界都已验证。

Day 5 第四批文档与本地验收时，只更新 README，使用已有依赖完成检查。当时没有安装或升级依赖、重建环境、自动格式化或修复、启动服务、执行实网请求、暂存、提交或推送；检查完成后只改文档，没有重复全量检查。后续提交、推送、远程 CI 和最小实网验收已完成，记录如下。

### Day 5 提交与远程 CI 验收记录（历史）

以下为此前已核实的验收记录，本批仅同步 README，没有重新查询远程仓库或 CI：

- 提交：`0adebe6b11a244d33ea41466d305ec7377cd2598`。
- 提交信息：`feat: review Python files from public GitHub repositories`。
- 已推送分支：`day4/github-api`。
- [Backend CI #4](https://github.com/tiezhi7/RepoPilot/actions/runs/40920455169) 对应上述完整 SHA，最终结论为 `success`。

| 项目 | Day 5 远程 CI 历史结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5，Python 3.12.15 |
| pytest | `691 passed in 2.91s` |
| `app` 行覆盖率 | 100%；347 条语句，0 条未覆盖 |
| Ruff | 通过 |
| 格式检查 | 14 个文件符合格式 |
| mypy | 6 个源文件检查通过 |

本地记录为 Python 3.14.6、333 条语句，CI 记录为 Python 3.12.15、347 条语句；两者分别保留，没有调查或推测统计差异的原因。Day 6 的锁定依赖与 CI 验证另见下文绑定其完整 SHA 的 Backend CI #5 记录，不能将 Day 5 的结果算作 Day 6 的验收。

### Day 5 最小应用实网验收记录（历史）

日期：**2026-10-30，北京时间**。以下也是此前已核实记录，本批文档同步没有重新执行。验收通过进程内 FastAPI 接口流程，使用生产 GitHub 客户端和真实 GitHub HTTPS 请求：

| 场景 | 历史结果 |
| --- | --- |
| 健康接口 | HTTP 200 |
| 非法文件路径 | HTTP 422 |
| 读取 `psf/requests` 的 `src/requests/api.py` 并审查 | HTTP 200，`issue_count` 为 0 |
| 随机生成的不存在文件路径 | HTTP 404，固定错误说明正确 |

期间曾遇到匿名限流和连接超时，后续完成了上述成功场景；不能据此宣称网络始终稳定。验收没有启动监听服务，因此没有覆盖外部 HTTP 访问或部署验收，也不代表所有网络、代理、证书环境均已验证。

本地离线测试、远程 CI 和最小应用实网验收是三份独立记录。本地和 CI 中的自动化测试使用模拟上游响应；最小实网记录才覆盖上述真实 GitHub 上游访问场景。本批 README 同步没有重新执行这三项验收。

### Day 6 平台锁与全新环境验收记录（此前批次）

以下记录来自 2026-10-30 已完成的 Windows 第三批和 Debian Linux 第五批验收，**第六批及本批文档同步均未重跑这些验收**。运行环境、开发环境各自新建，未继承旧项目环境的包；安装均要求哈希和可用 wheel，并保持 TLS 校验。

| 项目 | Windows 本地历史结果 | Debian Linux 本地历史结果 |
| --- | --- | --- |
| 目标环境 | Windows AMD64 / CPython 3.14.6 | Debian 12 / x86_64 / glibc 2.36 / CPython 3.12.16 |
| 运行锁 / 开发锁 | 22 包 / 39 包 | 23 包 / 39 包 |
| 实际安装与逐包版本核对 | 两个新环境均通过 | 两个新环境均通过 |
| `pip check` | 两环境均退出 0 | 两环境均退出 0 |
| 运行环境冒烟 | 导入、Uvicorn 入口、健康接口、正常源码审查、四路由 OpenAPI 通过 | 相同检查通过，另验证 uvloop 事件循环创建与关闭 |
| 开发环境 Ruff / 格式 / mypy | 均退出 0；14 个文件符合格式、6 个源文件类型检查通过 | 均退出 0；14 个文件符合格式、6 个源文件类型检查通过 |
| 开发环境 pytest | `691 passed in 6.26s`，未报告警告 | `691 passed in 10.47s`，未报告跳过项或警告 |
| `app` 行覆盖率 | 333 条语句、0 未覆盖、100% | 347 条语句、0 未覆盖、100% |

两平台的引导包 pip 均固定为 26.1.2，单独记录，不计入锁定包数量；验收环境没有安装 pip-tools。运行锁全部包含于同平台开发锁且共有版本一致，纯运行环境没有开发独有包。`uvicorn[standard]` 的条件依赖已按包元数据核实完整；Linux 需要 `uvloop`，Windows 开发依赖中的 `colorama` 不进入 Linux 开发锁。

两平台的运行环境冒烟各保留一条 `StarletteDeprecationWarning`：`Using httpx with starlette.testclient is deprecated; install httpx2 instead.` 均未过滤，也未因此向运行环境增加 httpx2；两次开发环境 pytest 均未报告警告。事件循环和 TestClient 已关闭。

Debian 使用上文完整镜像摘要；实际 Python 为 `3.12.16 (main, Oct 28 2026, 02:01:35) [GCC 12.2.0]`。安装后的检查阶段已断开本批容器网络，缓存、日志、覆盖率和临时测试文件均放在专用临时目录，项目只读挂载；两个验收容器已清理。

上述覆盖率均为行覆盖率，未收集分支覆盖率；不推测两平台语句数差异的原因。运行冒烟通过进程内 TestClient 执行，没有启动监听端口，也没有调用 GitHub 业务接口。它们证明所述新环境中的安装与最小应用行为，不能替代 Ubuntu CI、外部 HTTP 访问或部署验收。

第六批当时只调整 README 和 CI 配置，并做 YAML 与关键结构静态检查，没有重跑以上安装、冒烟、pytest、Ruff 或 mypy。后续已完成 Day 6 提交、推送和 Ubuntu 开发环境 CI，结果按完整提交 SHA 单独记录如下；本批仅同步这些已核实记录。

### Day 6 提交、推送与 Ubuntu CI 验收记录（历史，绑定指定提交）

以下采用用户提供的已核实记录，**本批没有重新查询远程或执行验收**：

- 提交及 CI `head_sha`：`2b0a4d9403d7831e04123c12181b6719eea75c79`。
- 提交信息：`build: separate and lock backend dependencies`。
- 已推送分支：`day4/github-api`。
- 运行：[Backend CI #5](https://github.com/tiezhi7/RepoPilot/actions/runs/41097662670)，Run ID 为 `41097662670`。
- 工作流文件：`.github/workflows/backend-ci.yml`；事件为 `push`，第 1 次运行。
- 最终状态：`completed / success`，`Backend checks` 全部步骤成功。

| 项目 | Day 6 Ubuntu 远程实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS，Python 3.12.16 x64 |
| 独立虚拟环境 | 创建 `backend/.venv`，使用该环境的 pip 26.1.2 |
| 严格依赖安装 | 从 `locks/linux-py312-dev.txt` 安装 39 个包，使用官方 PyPI、`--require-hashes` 和 `--only-binary=:all:` |
| `pip check` | `No broken requirements found.` |
| Ruff | `All checks passed!` |
| 格式检查 | `14 files already formatted` |
| mypy | 6 个源文件检查通过 |
| pytest | `691 passed in 3.03s`，未报告警告或跳过项 |
| `app` 行覆盖率 | 347 条语句、0 条未覆盖、100%，没有未覆盖行 |

x64 根据实际 Python 发行包和安装的 x86_64 wheel 核实；该记录不声称日志执行过 `uname -m`。覆盖率口径为行覆盖率，未收集分支覆盖率。

**该次 Ubuntu CI 验证的是开发锁的 39 包环境，没有单独验证 Ubuntu 纯运行环境。** Windows 和 Debian 的运行、开发环境结果仍以上一节各自的本地记录为准；两次运行环境 TestClient 弃用警告也继续保留，不因开发环境 CI 未报告警告而删除。

这是对应上述完整 SHA 的历史验收记录。后续仅修改或提交 README 时，无需改写本记录的 SHA；其他提交的 CI 结果应另行按其自身完整 SHA 记录，不能自动沿用本次成功结论。

该次 CI 使用离线自动化测试，没有进行应用真实访问 GitHub、监听服务、外部 HTTP 访问或部署验收。Day 5 已有最小应用实网历史记录继续保留。该次 CI 当时未覆盖的监听链路，后续已在 Day 7 第一批单独完成 Windows 本机验收；新依赖环境中的 GitHub 应用实网、其他机器访问和生产部署仍需单独安排。本批仅同步文档，没有重新执行安装、测试、CI 查询或应用实网请求。

### Day 7 Windows 本机 HTTP 监听验收记录（第一批已完成）

验收对象提交：`5fa9a40c1dd4f938a43737e892ebd637ff7f6663`。以下记录属于已完成的 Day 7 第一批；**当时的 Day 7 第二批仅同步 README，没有重新运行安装、HTTP 验收或历史检查，也没有查询 CI。Day 8 第三批及本批 Day 9 文档同步同样未重跑该次验收。**

实际环境为 **Windows AMD64 / CPython 3.14.6**，使用全新独立运行环境，未复用旧项目 `.venv`，未启用 system-site-packages。引导包 pip 固定为 **26.1.2**；从官方 PyPI 安装 Windows 运行锁，保持 TLS 校验，启用 `--require-hashes` 和 `--only-binary=:all:`。22 个运行包版本全部匹配锁文件，无开发依赖；`pip check` 通过，返回 `No broken requirements found.`。

自动验收以该新环境的绝对解释器路径启动独立 Uvicorn 进程，使用 `-B`、真实 `backend` 的 `--app-dir`、`--host 127.0.0.1`、`--port 0`、`--workers 1`，未启用 reload。工作目录、脚本、日志和缓存均放在专用临时目录；监听地址及实际服务 PID 的归属已核对。

请求使用普通 HTTPX Client，明确设置超时、`trust_env=False`、`follow_redirects=False`，经真实本机 TCP 访问服务。没有使用 `TestClient`、`ASGITransport`、`MockTransport` 或依赖覆盖替代网络链路。

| 实际场景 | HTTP 状态 | 响应断言结果 |
| --- | --- | --- |
| 初始 `GET /health` | `200` | JSON 为 `{"status":"ok"}` |
| `GET /docs` | `200` | 返回 Swagger UI HTML；只检查本地 HTML，未打开浏览器或加载 CDN |
| `GET /openapi.json` | `200` | 包含四个业务路由，`/health` 为 GET，其余三个为 POST |
| 提交 `x = 1` | `200` | `language: python`、`issue_count: 0`、`issues: []` |
| 提交 `print('day7')` | `200` | 恰好一个 `PY_PRINT`，`severity: info`，`line: 1` |
| 提交 `def broken(:` | `200` | 恰好一个 `PY_SYNTAX`，`severity: error` |
| 提交空字符串 | `422` | `detail` 为验证错误数组 |
| 提交含 `raise RuntimeError('must not execute')` 的源码 | `200` | 零问题，源码未执行 |
| 最后再次 `GET /health` | `200` | `status: ok`，服务仍正常 |

首次临时脚本把启动器 PID 当成实际监听 PID，导致 PID 核对失败，当时尚未发送 HTTP 请求。保留首次失败记录并清理该次服务后，仅修正临时脚本，通过父子进程关系确认实际监听 PID 的归属，随后九项真实响应断言全部通过；不能写成首次执行即全部通过。

清理结果：客户端在 `finally` 中关闭，通过 `CTRL_BREAK_EVENT` 发起服务关闭，未执行强制终止。**启动器返回码为 `3`；实际监听进程已退出，其独立退出码未单独记录。** 日志包含 `Application shutdown complete` 和 `Finished server process`，原监听已释放。这里保留实际返回码，不将 `3` 改写为 `0`，也不将其解释为已经证明的某种固定、正常 Uvicorn 退出码。

该次验收未发现 Python 或服务弃用警告；旧 `.venv` 历史退出 `103` 的原因仍未定位，未修复旧环境或修改其配置。项目 25 个文件的清单及 SHA-256 前后均未变，分支和提交不变，工作区干净、暂存区为空。

**结论仅适用于上述 Windows 新运行环境的本机 HTTP 监听链路。** 该次没有调用两个 GitHub 业务接口或请求真实 GitHub，没有验证其他机器访问或执行生产部署；不扩大为所有 GitHub 路由的真实 HTTP 行为已验收。Day 5 的真实 GitHub 历史记录、Day 6 的离线检查和本次本机 TCP 验收分别保留；CI #5 仍绑定其原提交，不用来代表此文档或其他提交的 CI。

### Day 8 本地 Docker 构建与容器 HTTP 验收记录（第一、第二批已完成）

业务源码基线为 `62967b6a9df9051543f17196fe17cfac697c9e60`。**验收时 `backend/Dockerfile` 和 `backend/.dockerignore` 仍是未跟踪文件，尚未提交；不能声称上述提交已经包含这两个文件。** 下列为此前第一、第二批的实际结果，Day 8 第三批当时只更新 README，没有重新构建、安装、启动容器、发送 HTTP 请求、运行其他测试或查询 CI；本批 Day 9 文档同步也未重跑这些验收。

已验收的本地镜像完整 ID：

```text
sha256:bdaad6147494002f0e3e21c9a9c8a8794c08faaee4acd15a99c61213fc7bfff8
```

这是本机镜像标识，不是公共仓库镜像地址；没有发布或推送镜像。

| 构建与镜像检查 | 已核实结果 |
| --- | --- |
| Docker Engine | `29.8.0`，使用 `desktop-linux` 引擎 |
| 镜像目标 | Debian 12 / Linux AMD64 / glibc 2.36 / CPython 3.12.16 |
| 基础镜像 | `python@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337` |
| 构建方式 | 以 `backend` 为上下文，显式 `linux/amd64`，buildx 使用 `--load --progress plain`，唯一的本地标签 |
| 依赖 | `/opt/venv` 中 pip 26.1.2；23 个运行包逐项匹配 Linux 运行锁，无开发专用包或 pip-tools；`pip check` 退出 `0` |
| 应用内容 | 6 个源码文件的集合及字节哈希与主机一致，`app.main` 来自 `/app/app/main.py` |
| 运行配置 | 用户 `10001:10001`、工作目录 `/app`、声明 `8000/tcp`；JSON CMD 直接启动 Python/Uvicorn，单 worker、无 reload |
| 构建上下文 | 实际上下文导出验证通过，包括临时嵌套包和禁止项测试，不仅依赖静态 glob 推断 |
| 镜像内容检查 | 断网检查容器、不发布端口、无主机项目挂载；检查退出 `0`，容器已清理，成功镜像保留 |

前两次构建在 pip wheel 正文下载阶段超时；只给 Dockerfile 两处 pip 安装命令增加 `--timeout 60 --retries 2` 后，复验批次仅实际构建一次并成功，退出码为 `0`。这不证明网络故障根因已定位或修复。

非 root 用户执行 pip 检查时出现缓存目录 `/.cache/pip` 不可写警告，pip 自动禁用缓存，`pip check` 仍退出 `0`。该警告未被过滤，也未通过修改镜像、HOME 或新增可写目录消除；它与下列 HTTP 服务日志中未发现警告是不同记录。

第二批成功验收日期为 **2026-11-02（北京时间）**。使用同一完整镜像 ID 启动独立容器，保持默认 CMD、用户和工作目录，无主机挂载，采用正常 bridge 网络，仅将 `8000/tcp` 动态发布到 Windows 宿主机 `127.0.0.1`。请求由 Windows 普通 **.NET HttpClient** 发往宿主机实际端口，设置明确超时、禁用代理和自动重定向；未用 `TestClient`、`ASGITransport`、`MockTransport` 或依赖覆盖替代端口映射链路。

| 真实 HTTP 场景 | 状态码 | 明确断言结果 |
| --- | --- | --- |
| 初始 `GET /health` | `200` | JSON 为 `{"status":"ok"}` |
| `GET /docs` | `200` | Swagger UI HTML；未打开浏览器或加载外部 CDN |
| `GET /openapi.json` | `200` | 四个业务路由及方法正确，健康接口为 GET，其余三个为 POST |
| 提交 `x = 1` | `200` | `language: python`、零问题、`issues: []` |
| 提交 `print('day8')` | `200` | 恰好一个 `PY_PRINT`，`severity: info`，`line: 1` |
| 提交 `def broken(:` | `200` | 恰好一个 `PY_SYNTAX`，`severity: error` |
| 提交空字符串 | `422` | `detail` 为验证错误数组 |
| 提交含 `raise RuntimeError('must not execute')` 的源码 | `200` | 零问题；源码只作为字符串静态分析，没有执行 |
| 最后再次 `GET /health` | `200` | 服务仍正常 |

九项响应均通过断言。启动等待的前两次健康探测发生请求异常，第三次成功，不能写成首次探测即成功；该次服务日志未发现警告。没有调用两个 GitHub 业务接口，也没有访问真实 GitHub。

客户端在 `finally` 中关闭，随后保存服务日志并执行停止、状态采集和删除：

| 停止与清理项目 | 实际结果 |
| --- | --- |
| `docker stop -t 10` | 命令退出码 `0`，耗时 `1.27` 秒 |
| 容器最终状态 | `Running=false`、`Status=exited`、`State.ExitCode=0`、`OOMKilled=false` |
| 信号事件 | SIGTERM（15），未出现 SIGKILL |
| 关闭日志 | 包含 `Application shutdown complete` 和 `Finished server process` |
| 原宿主机端口 | 停止后拒绝连接，不再提供该服务 |
| 资源收尾 | 容器普通删除、镜像保留，没有强制清理，也未操作其他 Docker 资源 |

正常停止结论结合日志、事件、状态和端口结果，不仅依据退出码。成功批次重新建立了可跨工具调用读回的起始快照，27 个项目文件的路径集合、大小和 SHA-256 前后全部一致；这份比较不补证此前丢失起始快照的那一轮。

**结论仅覆盖该次 Windows 宿主机经 Docker Desktop 访问该 Linux 容器的本机 HTTP 链路。** 不扩大为 GitHub 业务实网、其他机器访问限制或生产部署验收，也不证明其他机器必然无法访问。Day 8 当时的 Backend CI 尚无 Docker 构建或容器 HTTP 步骤，旧 CI 成功不代表 Docker 已通过远程 CI。Day 9 后续增加的 Docker 检查已由下文 CI #9 按指定提交独立验证；本批只同步文档，没有重跑验收。

### Day 9 Docker CI 本地流程验收记录（2026-11-05，提交前历史）

业务源码基线为 `f292fb33ea509d5104b9f64a38feadc9511cedbc`，验收当时另外使用了**未提交的工作流和未跟踪的 `backend/scripts/smoke_http.py`**。该 SHA 不包含 Day 9 改动。以下是已有本地记录，Day 9 第三批当时只同步 README；本批同样没有重新构建、启动容器、发送 HTTP、执行端口补查或查询 CI，也没有修改原日志或 JSON。

| 环境 | 本地实际记录 |
| --- | --- |
| 宿主机 | Windows AMD64 / CPython 3.14.6，执行标准库 HTTP 脚本 |
| Docker CLI / Engine | 29.8.0，使用 `desktop-linux` 引擎 |
| buildx / Bash | 0.37.0 / 5.3.15 |
| 容器目标 | Debian 12 / Linux AMD64 / CPython 3.12.16，与宿主机脚本解释器分开记录 |
| 远程 Docker job 目标 | 当时仅配置 Ubuntu 24.04 / 宿主机 Python 3.12.16 x64；后续远程实际结果独立记录于下一节 |

该次本地镜像 ID（没有发布到镜像仓库）：

```text
sha256:96e8218791aad66d6998c7c51e52de394d87c26387ffd19e8e81254a19806af1
```

构建与修复按实际顺序记录：

1. 首次实际构建一次成功，退出 `0`，耗时 **103.742 秒**；安装及源码层命中缓存，不是全新依赖安装验收。
2. 随后的配置核对因镜像 `Config` 缺少 `Entrypoint` 键而触发 `KeyError`，启动核对步骤退出 `1`。原清理正文退出 `0`，该容器已普通删除，流程仍保留退出 `1`；这不是退出码 23 场景的记录。
3. 只将工作流中两侧 Entrypoint 访问改为 `config.get("Entrypoint") == image["Config"].get("Entrypoint")`。实际旧数据复现 `KeyError`，新表达式正确匹配，也拒绝不同的非空 Entrypoint；相对该修复批前副本恰好只有这一行变化。YAML、3 段内嵌 Python 和 5 段 Bash 语法检查通过。
4. 后续复用同一完整镜像 ID，新增构建次数为 **0**。Dockerfile、.dockerignore、Linux 运行锁和六个应用源码文件均与该次构建记录一致。

修复后重新从当前工作流提取启动、HTTP 和清理正文；Windows 路径与子进程环境作适配，原 Bash 正文保持不变。临时验收器在 `finally` 中调用原清理正文，没有仅依赖 GitHub 的 `always()` 表达式。

成功路径使用 Windows 宿主机普通标准库 HTTP 客户端，经 `127.0.0.1:51907` 的实际 Docker 端口映射访问服务，未使用 TestClient、ASGITransport、MockTransport、依赖覆盖或容器内部请求替代链路：

| 九项真实 HTTP 场景 | 状态码 | 已验证结果 |
| --- | --- | --- |
| 初始 `GET /health` | `200` | JSON 恰好为 `{"status":"ok"}` |
| `GET /docs` | `200` | Swagger UI HTML，未加载外部 CDN |
| `GET /openapi.json` | `200` | 四个业务路由和方法正确 |
| 提交 `x = 1` | `200` | `language: python`、`issue_count: 0`、`issues: []` |
| 提交 `print('day9')` | `200` | 恰好一个 `PY_PRINT`，`info`、第 1 行，数量与列表一致 |
| 提交 `def broken(:` | `200` | 恰好一个 `PY_SYNTAX`，`error`、有效行号，数量与列表一致 |
| 提交空 `code` | `422` | 非空验证错误数组，指向 `code` 字段 |
| 提交顶层 `raise RuntimeError("DAY9_MUST_NOT_EXECUTE")` 的源码 | `200` | 零问题，源码只作为 JSON 字符串提交和静态分析，未执行 |
| 最后再次 `GET /health` | `200` | JSON 正确，服务仍正常 |

该路径九项检查全部通过，冒烟脚本退出 `0`。上述端口是历史动态分配结果，不能当作后续固定端口。没有调用两个 GitHub 业务接口或访问真实 GitHub。

普通失败场景另启本批容器，经宿主机端口 `51155` 确认健康接口就绪后，注入步骤退出 `23`。两条容器流程分别保留结果：

| 流程 | 原始步骤结果 | 原清理正文退出码 | 流程最终结果 |
| --- | --- | --- | --- |
| 九项 HTTP 成功路径 | 启动核对 `0`，冒烟脚本 `0` | `0` | `0` |
| 普通失败后的清理 | 启动核对 `0`，健康就绪；注入步骤 `23` | `0` | **`23`** |

这两个容器均以 `docker stop -t 10` 正常停止；删除前状态为 `Running=false`、`Status=exited`、`State.ExitCode=0`、`OOMKilled=false`，日志均包含 `Application shutdown complete` 和 `Finished server process`。两个容器随后普通删除并确认不存在，镜像保留，没有强制清理或操作其他 Docker 资源。清理成功没有将原始失败结果改成成功；该场景只验证普通步骤失败，不证明 GitHub 取消、runner 崩溃或强制中断时必定收尾。

另用独立临时标准库服务验证 **HTTP 500 反例**，与真实容器成功结果分开记录：`/health` 返回正确的 `200` 和 JSON，`/docs` 故意返回 `500`。未经修改的冒烟脚本在文档检查处退出 **`1`**，只请求了 `/health`、`/docs`，没有输出“全部九项真实 HTTP 检查”通过。服务线程结束后，端口 `49247` 的原连接探测超时，释放状态当时未核实，因此**当批验收器最终退出 `1`**；该结果和原日志、JSON 均保留，没有写成整批全部通过。

**后续独立端口补查：** 根据本会话已核实记录，北京时间 **2026-11-05 22:19:45**，经正常审批执行 `Get-NetTCPConnection`，查询退出 `0`；端口 `49247` 的连接记录为空，监听数量为 `0`。这只证明补查时无监听，不追溯证明原探测时的状态，也不将原批次退出码改为 `0`；原超时原因仍未确定。补查来源是会话工具记录，不声称另有磁盘日志文件，本批未重新补查。

修复批的修改前、修复后及验收后快照均已独立读回：相对修改前只变更工作流这一行，其余 27 个文件未变；修复后至验收结束，28 个文件的清单、大小及 SHA-256 全部一致。该比较只适用于对应批次，不替代其他批次的起始记录。

**范围与历史状态：** 本地成功路径和普通失败收尾已有上述证据；HTTP 500 被拒绝、原端口探测超时和后续无监听分别保留。该次本地验收时，Day 9 工作流和脚本尚未提交或推送，远程 Docker CI 当时也未验证；后续提交、推送及 CI #9 结果独立记录如下，不追溯改写本地失败。镜像发布、GitHub 业务接口实网、其他机器访问和生产部署均不属于该次本地结论。Day 5 的应用实网历史结果仍单独保留，不能用本机冒烟替代。

### Day 9 提交、推送与远程 CI 验收记录（历史，绑定指定提交）

以下仅依据用户提供的已核实结果整理，**本批没有重新查询远程或执行验收**，没有补写运行开始或结束时间：

- 提交及 CI `head_sha`：`130d64ff90caf7dac2e7e78f4731f07f6d757315`，已推送至 `day4/github-api`。
- 运行：[Backend CI #9](https://github.com/tiezhi7/RepoPilot/actions/runs/42058547684)，Run ID 为 `42058547684`，attempt 为 `1`。
- 工作流文件：`.github/workflows/backend-ci.yml`；事件为 `push`，分支为 `day4/github-api`；`head_sha` 与上述完整提交完全一致。
- 最终状态：`completed / success`，Backend checks 和 Docker checks 两个 job 均成功。

#### Backend checks：远程实际记录

| 项目 | CI #9 结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS，CPython 3.12.16 x64 |
| 独立虚拟环境 | `backend/.venv`，pip 26.1.2 |
| 严格依赖安装 | 从 Linux 开发锁安装 39 包，启用哈希校验和仅 wheel 限制 |
| `pip check` | `No broken requirements found.` |
| Ruff | 通过 |
| 格式检查 | `15 files already formatted` |
| mypy | 6 个源文件通过 |
| pytest | `691 passed in 4.25s`，未报告警告或跳过项 |
| `app` 行覆盖率 | 347 条语句、0 未覆盖、100%，无未覆盖行；未收集分支覆盖率 |

#### Docker checks：远程实际记录

| 项目 | CI #9 结果 |
| --- | --- |
| Runner | Ubuntu 24.04.5，与容器环境分开记录 |
| Docker CLI / Engine | 28.0.4 |
| buildx / 宿主机 Python | 0.38.1 / 3.12.16 |
| 构建 | 成功；日志没有 `CACHED` 标记，虚拟环境创建、依赖安装及源码复制均实际执行，不据此断言所有构建环节绝无缓存 |
| 镜像身份 | 本次 Build IID 与实际镜像 ID 一致，完整值见下方；容器按本次构建 ID 启动，不要求等于本地历史镜像 ID |
| 容器配置 | 默认 CMD、用户 `10001:10001`、工作目录 `/app`、无挂载及唯一端口映射均核对通过 |
| 历史动态地址 | `127.0.0.1:32768`，仅属于该次运行，不作为固定使用地址 |
| 就绪探测 | 前两次连接被重置，第三次成功 |
| 九项真实 HTTP | 初始健康、Swagger HTML、OpenAPI、正常源码、print、非法语法、空 code、源码不执行、最后健康均通过；空 `code` 为 `422`，其余八项为 `200` |
| 清理步骤 | 实际执行成功；`docker stop` 未进入失败分支，但日志未单独打印其数值退出码，不将它与容器自身退出码混为一谈 |
| 容器停止状态 | `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false` |
| 关闭日志 | 包含 `Application shutdown complete` 和 `Finished server process` |
| 删除确认 | 普通删除及删除后残留检查通过 |

该次远程 Build IID 和实际镜像 ID 的共同值为：

```text
sha256:4291af53c347708cf87ab8f97aab02c0670753912d18054de3267c1484f12702
```

**验证边界：** Ubuntu 是 runner 的系统。Dockerfile 指定的容器目标仍为 Debian 12 / Linux AMD64 / CPython 3.12.16，但该次远程日志没有单独查询输出容器内完整 Python 版本或系统信息，不能写成这些信息已独立核实。该次 Docker HTTP 与清理步骤成功，不代表已单独验证 Ubuntu 原生纯运行环境；Debian 容器或 Backend checks 的 39 包开发环境均不能替代它。

远程工作流没有重新执行本地退出码 23 和 HTTP 500 两个独立反例，也不改写本地原验收器退出码 1 或端口补查的历史事实。镜像未发布，GitHub 业务接口实网、其他机器访问及生产部署不属于 CI #9 的结论；Day 5 的应用实网历史记录继续单独保留。

**CI #9 永久绑定上述完整 SHA，不自动代表后续文档提交。** 后续提交应按自身 SHA 核对 CI，不预填新运行编号或结果，也无需为每次后续文档 CI 再追加历史记录。本批只同步文档，没有重新安装、测试、构建、启动服务或联网查询。

### Day 10 本地验收记录（第一至第七批，ASCII 修复前，验收时尚未提交）

以下保留第八批当时整理的本地验收结果，第八批仅同步 README，没有重新执行验收。验收基线为分支 `day4/github-api` 的 HEAD `27d0bdc4842c37a2bf735ad629ca77016667ff89` 加当时八项未提交改动，包括三个应用文件、冒烟脚本及四份新测试。该旧 HEAD 本身不包含 Day 10 功能。当时 README 更新后累计九项改动，尚未提交、推送或取得对应远程结果。以下两平台 1309 项全量验收及本地运行镜像均属于 ASCII 修复前记录，后续修复、提交和 CI #11 另节记录。

#### 前四批：非锁定环境检查与诊断

前四批使用已有的 Anaconda / Windows AMD64 / Python 3.13.9，工具包括 pytest 8.4.2、Ruff 0.12.0、mypy 1.17.1；这是非平台锁定环境，不替代后续全新环境验收。

| 批次 | 已有实际测试记录 |
| --- | --- |
| 第一批：PR 模型 | 新测试 274 passed；连同两个旧模型模块的相关回归 532 passed |
| 第二批：PR 客户端 | 新测试 257 passed；相关客户端、文件客户端及 PR 模型回归 788 passed |
| 第三批：PR API | 新测试 74 passed；相关 API 回归 242 passed；两次 pytest 输出各保留 1 条 TestClient/httpx 弃用警告 |
| 第四批：冒烟脚本 | 最终 13 passed in 6.01s；包含成功、失败和 `python -O` 场景，不代表真实应用已验收 |

第三批当时没有 httpx2，保留 `StarletteDeprecationWarning`，内容为使用 httpx 搭配 `starlette.testclient` 已弃用、应安装 httpx2；未过滤或临时补装依赖消除它。后来锁定开发环境没有测试警告，不追溯抹去该记录。

这些批次并非所有命令首次就成功：第三批曾无输出中断，原因未确定；第四批最初的模拟服务使用 HTTP/1.0，触发 `WinError 10038` 和子进程超时，端口连接探测也曾超时。仅修正新测试的 HTTP/1.1 模拟及以重新独占绑定确认端口释放，并处理允许文件的排版差异后完成验证，没有削弱生产检查条件。原失败和诊断记录保留。

#### 第五、第六批：两平台全新锁定开发环境

两平台各自创建独立新 venv，未继承旧环境或用户 site-packages。使用官方 PyPI、TLS 校验、`--require-hashes` 和 `--only-binary=:all:`，完整安装对应开发锁；引导包 pip 固定为 26.1.2，安装日志与报告单独记录，不宣称它也经过项目锁文件校验。

| 项目 | Windows 第五批实际结果 | Debian Linux 第六批实际结果 |
| --- | --- | --- |
| 环境 | Windows AMD64 / CPython 3.14.6 | Debian 12/bookworm / Linux x86_64 / glibc 2.36 / CPython 3.12.16 |
| 新开发环境依赖 | 39 个锁定包逐项版本一致；锁外只有 pip 26.1.2，无 pip-tools | 39 个锁定包逐项版本一致；锁外只有 pip 26.1.2，无 pip-tools；uvloop 0.23.0 存在，Linux 条件依赖已核对 |
| 严格安装、版本核对、`pip check` | 均退出 0；无损坏依赖 | 均退出 0；无损坏依赖 |
| Ruff / 格式 / mypy | 均退出 0；19 个 Python 文件符合格式，6 个应用源文件通过类型检查 | 均退出 0；19 个 Python 文件符合格式，6 个应用源文件通过类型检查 |
| 全量 pytest | `1309 passed in 30.31s`；无失败、跳过或测试警告，退出 0 | `1309 passed in 19.85s`；无失败、跳过或测试警告，退出 0 |
| `app` 行覆盖率 | 462 条语句、0 未覆盖、100%，无未覆盖行 | 479 条语句、0 未覆盖、100%，无未覆盖行 |
| 检查网络边界 | GitHub 测试使用模拟上游，冒烟脚本测试仅使用临时回环服务 | 安装后断开本批容器全部外部网络端点，inspect 为 `{}`；回环网络保留供测试使用 |

四份 Day 10 新测试均参与全量执行：模型 274、客户端 257、API 74、冒烟脚本 13。没有筛选、排除或过滤警告，也没有自动重跑整套质量检查。两个报告均为 **app 行覆盖率，未收集分支覆盖率**；不推测两平台语句数差异的原因，100% 不等于所有安全边界均已证明。

Debian 使用前文固定基础镜像摘要，完整 Python 为 `3.12.16 (main, Oct 28 2026, 02:01:35) [GCC 12.2.0]`；宿主机用于控制 Docker 的 Windows Python 3.14.6 与容器解释器分开记录。项目 backend 只读挂载，虚拟环境、缓存和日志放在容器临时目录或项目外，临时容器已普通停止、删除。

Linux 收尾辅助脚本曾在 Windows 默认 GBK 编码下读取 UTF-8 安装报告失败，退出 1；只修正项目外脚本的读取编码后核对退出 0，原错误保留。这不是重新安装或重跑质量检查，也不将整个 Day 10 写成所有命令首次全部成功。两批最终确认 32 个项目文件、忽略清单、分支、HEAD 和暂存区均未改变，没有在项目内新增缓存或报告；Git 的 LF/CRLF 提示保留，未改写换行配置。

#### 第七批：运行镜像重建、内容与十项真实 HTTP

以下同样是此前已完成记录，基于上述旧 HEAD 加八项未提交改动。Docker CLI/Engine 为 29.8.0，buildx 为 0.37.0，使用 `desktop-linux`，以 `backend` 为唯一构建上下文，显式 `linux/amd64`、`--load --progress plain`、唯一标签及项目外 `--iidfile`。

实际只构建 **1 次**，退出 0，耗时 **92.596 秒**。venv、运行锁及依赖安装层命中缓存，源码复制层实际执行；**不是全新依赖安装验收**。构建 IID 与 image inspect 的完整镜像 ID 一致：

```text
sha256:10545892784e3a087e155b1f6a3687a56272ee98ea728cdc0bdd9fc6fc9df216
```

这是保留的本地镜像 ID，不是已发布的公共镜像地址。按该 ID 启动本批唯一归属容器，保持默认 CMD/Entrypoint、用户 `10001:10001` 和工作目录 `/app`，bridge 网络、无挂载、无额外 init/特权/重启策略，只动态发布 `127.0.0.1::8000/tcp`。Entrypoint 采用两侧 `.get()` 比较，兼容键省略或 null。

| 镜像内容核对 | 实际结果 |
| --- | --- |
| 系统与解释器 | Debian 12 / Linux x86_64 / glibc 2.36；完整 CPython `3.12.16 (main, Oct 28 2026, 02:01:35) [GCC 12.2.0]` |
| 虚拟环境和身份 | `/opt/venv/bin/python`、`sys.prefix=/opt/venv`；实际 UID/GID 均为 10001 |
| 依赖 | 23 个 Linux 运行锁包逐项一致，锁外只有 pip 26.1.2，无开发专用包或 pip-tools |
| `pip check` | 退出 0，`No broken requirements found.` |
| 应用来源 | `app.main` 来自 `/app/app/main.py`；六个应用源码文件的集合及字节 SHA-256 与主机起始快照一致 |
| 复制的运行锁 | `/tmp/linux-py312-runtime.txt` 的字节哈希与主机一致 |

非 root pip 检查仍出现 `/.cache/pip` 不可写、缓存自动禁用的警告，未过滤或修改镜像消除。**本次内容检查使用 bridge 网络，不是断网容器检查**，也没有安装额外依赖。

宿主机解释器重新核实为 Windows AMD64 / CPython 3.14.6，直接运行仓库原版 `scripts/smoke_http.py`，经真实 TCP 访问 Docker 发布的本机端口，没有使用 TestClient、MockTransport、模拟服务或改写的脚本副本。该次地址为 `127.0.0.1:53067`，是历史动态端口，不是固定配置。

| 十项真实 HTTP 场景 | 实际状态 | 已通过断言 |
| --- | --- | --- |
| 初始健康检查 | 200 | JSON 恰好为 `{"status":"ok"}` |
| Swagger HTML | 200 | 包含 Swagger UI，未加载外部 CDN |
| OpenAPI | 200 | 五个业务路由及对应方法存在 |
| 正常源码 | 200 | python、零问题、空 issues |
| print 调用 | 200 | 恰好一个 PY_PRINT，info、第 1 行，数量一致 |
| 非法语法 | 200 | 恰好一个 PY_SYNTAX，error、有效行号，数量一致 |
| 空 code | 422 | 非空验证错误数组，指向 code |
| 含顶层 raise 的源码 | 200 | 零问题，源码只作为数据提交、未执行 |
| PR 编号 0 | 422 | 非空错误数组，含精确 `loc=["body","pull_number"]` |
| 最后健康检查 | 200 | 正文正确，服务仍正常 |

原版脚本只执行 **1 次**，退出 0，耗时 **1.516 秒**，stderr 为空，无失败就绪探测；合计八项 200、两项 422。不提交有效 GitHub 查询；PR 的 422 只证明输入边界，不代表有效 PR 查询或 GitHub 实网验收。

`finally` 核对本批容器完整 ID、名称及归属标签后保存日志，执行 `docker stop -t 10`：命令退出 0，耗时 **1.270 秒**。容器自身为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`；日志含 `Application shutdown complete` 和 `Finished server process`。容器普通删除及无残留查询通过，Windows TCP 监听表确认原端口无监听，未将连接超时当作释放证据；没有强制删除或清理其他资源，成功镜像和项目外日志保留。

第七批准备操作曾因自动审批 403 未启动，没有进程退出码，也不计作实际构建；经用户继续指令后，沿原工具和正常审批流程恢复，实际构建仍只有上述一次。最终 32 个项目文件的集合、大小和 SHA-256、忽略清单及 Git 状态均保持不变。

**边界：** 上述结果覆盖 ASCII 修复前的两平台开发环境和 Windows 经 Docker Desktop 访问当时镜像的本机链路。当时尚未取得 Day 10 Ubuntu 远程 CI 结果，后续 CI #11 按修复后的完整提交另节记录。有效 PR 实网、Ubuntu 原生纯运行环境、镜像发布、其他机器访问和生产部署仍待单独验收。Day 5 的既有实网历史记录仍单独保留，Day 7—Day 9 当时四路由、九项冒烟的记录没有改写。

### Day 10 ASCII 链接修复与定向回归记录（历史）

完整差异审查发现 PR 链接身份核对存在一项 P2 问题。Python 的 Unicode `lower()` 可能将非 ASCII 字符转为 ASCII 字母，导致不同原始链接比较相等。客户端已增加 `html_url.isascii()` 检查，再忽略大小写比较完整链接，保留通过核对的原值。标题和分支名仍允许 Unicode。

修复集中在 `backend/app/github_client.py` 及现有 PR 客户端测试。新增回归用例先复现旧行为，修复后通过，已有合法 ASCII 大小写链接和 Unicode 元数据测试继续通过。

| 定向回归 | 修复后已有实际记录 |
| --- | --- |
| 环境 | Windows 锁定开发环境，CPython 3.14.6 |
| PR 客户端和模型 | 合计 `532 passed` |
| PR API 集成 | `74 passed` |
| Ruff、格式检查及 mypy | 均通过，检查范围沿用该次定向回归记录 |

首次合并运行进入 API 测试后停滞并中止，原因未确定。随后单独运行 API 集成测试通过，保留两次运行各自的实际结果。该次没有重新执行两平台全量验收或重建运行镜像，上文 1309 项全量测试的数字、警告和本地镜像 ID 均属于修复前版本。修复已纳入下述 Day 10 提交。

### Day 10 提交、推送与远程 CI 验收记录（历史，绑定指定提交）

以下依据用户提供的已核实结果整理，本批只同步 README 并做静态检查，没有重新推送、查询 CI 或执行验收。

- 提交为 `9ca16fe01532966fd1ce3dc44639b9272ca49c53`，提交信息为 `feat: add read-only GitHub pull request overview`。
- 直接父提交为 `27d0bdc4842c37a2bf735ad629ca77016667ff89`，已推送分支为 `day4/github-api`。
- 运行记录为 [Backend CI #11](https://github.com/tiezhi7/RepoPilot/actions/runs/42985490946)，Run ID 为 `42985490946`，run number 为 `11`，attempt 为 `1`。
- 工作流为 `.github/workflows/backend-ci.yml`，事件为 `push`，`head_branch` 为 `day4/github-api`，`head_sha` 与上述完整提交 SHA 一致。
- 最终状态为 `completed / success`，Backend checks 和 Docker checks 均成功。

#### Git 推送经过

此前推送曾报告 `Recv failure: Connection was reset`，连接器随后确认远端仍为父提交。本次恢复期间，直接 Git 只读查询也曾无法连接 `github.com:443` 并退出 1。Windows 系统代理 API 确认既有 HTTP 代理为 `http://127.0.0.1:7892`，通过该路径的只读查询退出 0。

随后仅让本次 Git 子进程临时使用该代理，指定完整 SHA 和完整目标引用的推送命令执行一次，退出 0。连接器实时确认远端 `refs/heads/day4/github-api` 已指向 `9ca16fe01532966fd1ce3dc44639b9272ca49c53`。持久 Git 和代理配置保持原样。该地址只记录当时的 Git 推送路径，路径当时可用，连接重置的根因仍未确定。

#### Backend checks 远程实际记录

| 项目 | CI #11 结果 |
| --- | --- |
| 系统与解释器 | Ubuntu 24.04.5 LTS，CPython 3.12.16 x64 |
| 虚拟环境 | 独立 `backend/.venv`，pip 26.1.2 |
| 项目依赖 | 从官方 PyPI 严格安装 Linux 开发锁 39 包，使用 `--require-hashes --only-binary=:all:` |
| `pip check` | `No broken requirements found.` |
| Ruff | `All checks passed!` |
| 格式检查 | `19 files already formatted` |
| mypy | 6 个应用源文件通过 |
| pytest | `1310 passed in 8.02s`，无失败、跳过或测试警告 |
| `app` 行覆盖率 | 479 条语句、0 未覆盖、100%，无未覆盖行，未收集分支覆盖率 |

以上是修复后提交在 Ubuntu 开发环境中的本次远程结果，上文两平台修复前 1309 项记录保持原值。

#### Docker checks 远程实际记录

| 项目 | CI #11 结果 |
| --- | --- |
| 工具版本 | Docker CLI/Engine 28.0.4，buildx 0.38.1，宿主机 Python 3.12.16 |
| 构建 | 成功，未见 `CACHED` 标记，venv 创建、严格运行锁安装和源码复制均实际执行，构建中的 `pip check` 通过 |
| 镜像身份 | Build IID 与本次实际镜像 ID 一致，完整值见下方 |
| 容器归属与配置 | 核对通过，保持默认 CMD/Entrypoint、用户 `10001:10001`、工作目录 `/app`，无挂载及唯一动态端口映射 |
| 历史动态地址 | `127.0.0.1:32768`，不是固定使用地址 |
| 就绪探测 | 前两次连接重置，第三次成功 |
| 真实 HTTP | 十项通过，包含五路由 OpenAPI，空 code 和 PR 编号 0 为 422，其余八项为 200 |
| 停止步骤 | `docker stop` 未进入失败分支，其数值退出码未单独打印 |
| 容器自身状态 | `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false` |
| 关闭日志 | 包含 `Application shutdown complete` 和 `Finished server process` |
| 删除与残留检查 | 本批容器普通删除，删除后残留检查通过，清理步骤成功 |

Build IID 和实际镜像 ID 的共同值为

```text
sha256:261cab9fad05bc8bc0507b4aa5152ad74d86f9648d1b92f3beeadedce115e884
```

日志中的构建执行记录不等于所有环节绝无缓存。容器内完整 Python 版本及系统信息没有单独查询，Ubuntu runner 与 Dockerfile 指定的容器目标分别记录。容器自身退出码 0 与 `docker stop` 命令未单独打印的数值退出码也分别保留。

十项 HTTP 检查中的 PR 编号 0 只验证输入边界，未执行有效 PR 查询。有效 PR 的独立实网结果见下一节；Ubuntu 原生纯运行环境、镜像发布、其他机器访问和生产部署继续待单独验收。

**CI #11 永久绑定 `9ca16fe01532966fd1ce3dc44639b9272ca49c53`。** 后续文档提交按自身 SHA 验收，不能自动沿用此次成功，也无需为每次文档 CI 追加历史节。

### Day 10 有效 PR 最小实网验收记录（2026-11-11）

源码基线为分支 `day4/github-api` 的提交 `81cd1be97979dc29ec1bddf5cf26ffef4776405b`。本次复用此前的 Windows AMD64 / CPython 3.14.6 锁定开发环境，实际核实 FastAPI 0.147.0、Starlette 1.9.0、HTTPX 0.28.1、httpx2 2.16.0 和 Pydantic 2.14.1。

选择公开且已关闭的 [psf/requests PR #4](https://github.com/psf/requests/pull/4)，标题为 `Updates and Cleanup`。先经 GitHub 连接器读取参考信息，再用进程内 FastAPI `TestClient` 调用项目中的真实应用。现有生产依赖创建 HTTPX 客户端，实际访问固定 GitHub HTTPS API；依赖覆盖在调用前后均为 0。

| 核对项 | 本次实际结果 |
| --- | --- |
| 应用来源 | 项目 `backend/app/main.py` |
| 初始健康检查 | HTTP 200，正文为 `{"status":"ok"}` |
| PR 请求 | `POST /api/v1/github/pull-request`，请求体为 `{"repository_url":"https://github.com/psf/requests","pull_number":4}` |
| PR 响应与耗时 | 单次路由调用返回 HTTP 200，耗时 1.931 秒 |
| 响应校验 | 十四个字段通过响应模型验证，字段集合和值均与连接器参考结果一致 |
| 状态 | `closed`、`draft=false`、`merged=false` |
| 变更数量 | 4 个文件，新增 301 行、删除 272 行 |
| 分支 | `base_ref=develop`、`head_ref=develop` |
| 目标端 SHA | `e26570d0d87d9af37bfe356228a0e08ea04a07eb` |
| 来源端 SHA | `f96157d259e43d9dfa9adeae54a9779004d35cf6` |
| 最后健康检查 | HTTP 200，正文为 `{"status":"ok"}` |
| 验收命令和收尾 | 命令退出 0，TestClient 上下文正常退出，32 个项目文件的集合、大小和 SHA-256 前后一致，工作区干净、暂存区为空 |

本次范围覆盖上述 Windows 环境的进程内接口流程及这个公开 PR 的真实 GitHub 上游访问。原生监听或容器端口中的有效 PR 请求、其他网络环境及部署继续按各自范围验收。此记录新增于已有验收之后，Day 10 两平台修复前的 1309 项结果、定向回归和 CI #11 的 1310 项结果仍按原版本保留。

### Day 11 本地实现与验收记录（2026-11-15，提交前历史）

以下保留此前批次已经完成的实际结果，**本批只同步 README，没有重新安装、测试、构建或发送 HTTP 请求**。当时源码基线为 `day4/github-api` 的 HEAD `6e46e9793f4297843ef09394d659d37e0e898e18` 加九项 Day 11 未提交改动；该旧 HEAD 本身不包含 Day 11 功能。当时文档同步后累计十项改动，尚未提交、推送或验证对应远程 CI。后续提交、CI #14 与实网验收另节记录，不改写这些本地结果。

#### 实现与定向离线检查

| 范围 | 实际结果 |
| --- | --- |
| 文件列表模型 | 新增 208 项；四份模型测试回归最终 740 项通过 |
| 文件列表客户端 | 新增 160 项；五份相关客户端/模型回归 883 项通过 |
| 文件列表路由 | 新增 65 项；五份 API 回归 307 项通过 |
| 冒烟脚本 | 对应测试从 13 项扩展为 26 项，全部通过；新增六路由和无效页码验证 |
| 兼容调整 | 原 PR API 测试只同步测试名称和第六个路由，保留精确路由集合断言 |
| 质量检查 | 各批相关 Ruff、格式检查及适用的 mypy 检查最终通过；没有改动平台锁或 CI 配置 |

保留以下失败和修正经过：

- 模型批次首次四文件回归为 739 项通过、1 项旧测试临时目录准备错误；通过正常权限流程重新运行后 740 项通过，没有修改旧测试断言。
- API 首轮持续无输出，已中止，原因未确定。正常权限下跑完后为 62 项通过、1 项 OpenAPI 测试预期失败：FastAPI 输出旧文件名的“字符串或 null”类型，但不输出 `default: null`。仅修正测试预期并补充省略/显式 null 两例，最终 65 项参与上述 307 项回归并通过。受限 CIM 查询失败后，经正常权限补查确认没有残留测试进程。
- 新增代码的格式问题在允许的文件内修正；格式化前后 AST 比较一致，没有削弱验证规则或断言。Windows 全量验收准备时，辅助快照输出曾被截断，改为保存忽略清单摘要后完成核对；这不是质量检查失败或重跑。

#### Windows 与 Debian 锁定开发环境全量验收

| 项目 | Windows | Debian Linux |
| --- | --- | --- |
| 环境方式 | 复用 Day 10 已有 venv，重新核实隔离和锁一致性，未重新安装 | 固定基础镜像中的全新容器、全新 venv，实际严格安装 |
| 系统、架构 | Windows AMD64 | Debian 12/bookworm，x86_64，glibc 2.36 |
| Python | CPython 3.14.6 | CPython 3.12.16，GCC 12.2.0 |
| venv | 既有 Windows 开发环境，`sys.prefix` 与基础解释器不同 | `/tmp/repopilot-day11-dev`，基础解释器前缀 `/usr/local` |
| 锁与引导包 | Windows 开发锁 39/39 匹配，锁外仅 pip 26.1.2 | Linux 开发锁 39/39 匹配，锁外仅 pip 26.1.2 |
| 隔离 | 未启用系统或用户 site-packages，无外部发行包 | 同左，uvloop 0.23.0 存在，无 pip-tools |
| `pip check` | 退出 0，无损坏依赖 | 退出 0，无损坏依赖 |
| Ruff | 退出 0，`All checks passed!` | 同左 |
| 格式检查 | 退出 0，`22 files already formatted` | 同左 |
| mypy | 退出 0，6 个源文件通过 | 同左 |
| pytest | **1756 passed in 22.49s** | **1756 passed in 30.41s** |
| app 行覆盖率 | **599 条语句、0 条未覆盖、100%** | **617 条语句、0 条未覆盖、100%** |

两平台四项全量质量检查均只运行一次并通过，pytest 未报告失败、跳过项或警告。覆盖率只统计 `app` 的行，未收集分支覆盖率；不推测两平台语句数差异的原因，也不把 100% 解释为所有安全边界已被证明。

Linux 使用 Docker Desktop `desktop-linux`、Engine 29.8.0 和固定基础镜像 `python@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337`，镜像当时已在本地，没有拉取或构建。实际完整 Python 版本为 `3.12.16 (main, Oct 28 2026, 02:01:35) [GCC 12.2.0]`。项目只读挂载，35 个项目文件在容器中也核对了字节哈希。

Linux 从官方 PyPI 使用 `--require-hashes --only-binary=:all:` 安装开发锁，核对安装报告中的 wheel 来源、版本及 SHA-256。安装命令执行一次，耗时 **1195.398 秒**；期间 uvloop 下载出现超时、临时 DNS 解析失败及 pip 内部续传，原警告保留，没有重启整套安装或改动网络配置。安装后断开外部网络，inspect 网络端点为 `{}`，接口仅 `lo`，随后才运行四项检查。

Linux 临时容器 `89fc406e2204b36e81141372d87ac05c88623178aedb9e6847bd5596a084f54d` 已正常停止，停止命令退出 0、耗时 0.269 秒；容器为 exited、ExitCode=0、OOMKilled=false，普通删除及无残留查询通过。受限环境首次 Docker 管道读取被拒绝，经正常权限流程核对成功；没有绕过审批或操作其他资源。

记录保留在 Windows 主机的项目外目录：`%TEMP%/RepoPilot-Day11-WindowsValidation-a94bbf5676124a90af6d197e7f56a194` 与 `%TEMP%/RepoPilot-Day11-LinuxValidation-k4j_1sxb`，包含质量日志、覆盖率及 Linux 安装报告。Linux 容器和其中的 venv 已删除。

#### 当前源码运行镜像与十一项真实 HTTP

本次使用同一源码基线加九项未提交改动，以 `backend` 为构建上下文，Linux AMD64 为目标。Docker CLI/Engine 29.8.0，buildx 0.37.0。实际只构建一次，退出 0，耗时 **102.127 秒**；venv、运行锁及依赖安装层命中缓存，应用源码复制层实际执行，因此本次构建不另作为全新依赖安装验收。

| 项目 | 实际结果 |
| --- | --- |
| Build IID 与实际镜像 ID | 均为 `sha256:eff459ae3d161fd1eff436b5d54d01a71bc86f6577790798a3b46bb94f02c26b`，镜像保留 |
| 本地标签 | `repopilot-day11-runtime:local-1b4a24dba6374e3db0b7256a77f274d8` |
| 系统与解释器 | Debian 12、x86_64、glibc 2.36，CPython 3.12.16；解释器及 `sys.prefix` 为 `/opt/venv` |
| 身份与启动 | UID/GID 为 10001，默认 CMD/Entrypoint、用户 `10001:10001` 和工作目录 `/app` 保持一致，Uvicorn 为容器 PID 1 |
| 包与内容 | 23 个运行锁包逐项匹配，锁外仅 pip 26.1.2，无开发专用包；六个应用源码文件及运行锁的字节哈希匹配 |
| 应用来源 | `app.main` 来自 `/app/app/main.py` |
| 容器配置 | bridge 网络、无挂载，唯一映射为 `127.0.0.1:54255 → 8000/tcp` |
| `pip check` | 退出 0，无损坏依赖；保留 `/.cache/pip` 不可写、自动禁用缓存的警告，没有修改镜像消除它 |
| HTTP 客户端 | Windows CPython 3.14.6 直接运行仓库原版标准库脚本，一次执行，退出 0、耗时 0.838 秒 |

十一项均经宿主机动态端口访问真实 Uvicorn，没有使用 TestClient 或模拟传输；就绪首次健康检查通过，未出现失败探测：

| 场景 | HTTP 状态 |
| --- | --- |
| 初始健康检查 | 200 |
| Swagger HTML，未加载 CDN | 200 |
| 六路由 OpenAPI | 200 |
| 正常源码 | 200 |
| print 规则 | 200 |
| 非法语法 | 200，返回 PY_SYNTAX |
| 空 code | 422 |
| 源码不执行 | 200 |
| PR 编号 0 | 422，位置为 `["body","pull_number"]` |
| PR 文件页码 0 | 422，位置为 `["body","page"]` |
| 最后健康检查 | 200 |

本批容器 `9de9e6868f9a20f3e91c0b2acf729de70eae66b5d8dd609d9f16b219206d3487` 已由 finally 正常收尾。`docker stop -t 10` 退出 0，耗时 **0.839 秒**；容器自身为 Running=false、Status=exited、ExitCode=0、OOMKilled=false。日志含 `Application shutdown complete` 和 `Finished server process`，普通删除及残留检查通过。Windows 监听表确认端口 54255 的监听数量为 0，没有把连接超时当作释放证据。没有强制删除、推送镜像或清理其他 Docker 资源。

运行记录位于项目外的 `%TEMP%/RepoPilot-Day11-RuntimeHTTP-qfer5vhn`，包含构建、镜像/容器 inspect、内容核对、HTTP、停止和监听表记录。该镜像来自旧 HEAD 加未提交改动，不能把旧 SHA 自身写成包含 Day 11 功能。

#### 该次本地验收的范围与收尾

以上两平台及运行镜像批次前后，35 个项目文件的集合、大小和 SHA-256 均未变，5393 项忽略文件清单未变，暂存区为空，分支及 HEAD 不变，没有在项目内新增缓存或报告。本批随后仅修改 README，其他文件保留原样。

该次本地自动化与十一项容器 HTTP 已通过；当时有效 PR 文件列表实网及对应新提交的 Ubuntu 远程 CI 尚未验证，随后分别完成如下记录。Day 10 的有效 PR 概览实网和 CI #11 继续绑定原记录，不作为 Day 11 的替代证据。镜像发布、其他机器访问及生产部署不属于该次本地结论。

### Day 11 提交、推送与远程 CI 验收记录（历史，绑定指定提交）

以下整理此前已核实的提交、推送及日志结果，本批没有联网查询或重新执行 CI：

- 提交：`7d570a64dc159de0553034143efc1c48920a1efb`，信息为 `feat: list changed files in GitHub pull requests`。
- 直接父提交：`6e46e9793f4297843ef09394d659d37e0e898e18`；提交恰好包含十项 Day 11 文件改动，新增 2128 行、删除 40 行。
- 向 `tiezhi7/RepoPilot` 的 `day4/github-api` 执行一次普通推送，退出 0；代理仅对 Git 子进程临时生效，没有改变持久 Git 或应用网络配置。
- 推送后本地 HEAD、实时查询的远端分支与 CI 的 `head_sha` 均为上述完整 SHA。
- 运行：[Backend CI #14](https://github.com/tiezhi7/RepoPilot/actions/runs/43731474271)，Run ID 为 `43731474271`，attempt 为 `1`。
- 事件为 `push`，分支为 `day4/github-api`，工作流为 `.github/workflows/backend-ci.yml`；最终为 **completed / success**，Backend checks、Docker checks 全部步骤成功。

#### Backend checks：远程实际记录

| 项目 | CI #14 结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64 |
| 虚拟环境 | 独立 `backend/.venv`，pip 26.1.2 |
| 安装 | 从官方 PyPI 严格安装 Linux 开发锁 39 个包，启用哈希校验、仅 wheel 限制 |
| `pip check` | `No broken requirements found.` |
| Ruff | `All checks passed!` |
| 格式检查 | `22 files already formatted` |
| mypy | 6 个源文件通过 |
| pytest | **1756 passed in 9.08s**，未报告测试警告或跳过项 |
| app 行覆盖率 | **617 条语句、0 条未覆盖、100%**，无未覆盖行；未收集分支覆盖率 |

#### Docker checks：远程实际记录

| 项目 | CI #14 结果 |
| --- | --- |
| Runner 与工具 | Ubuntu 24.04.5 LTS，Docker CLI/Engine 28.0.4、buildx 0.38.2、宿主机 Python 3.12.16 |
| 构建 | 成功；venv 创建、23 个运行锁包安装及源码复制均实际执行，日志未见 `CACHED` 标记，不据此断言所有环节绝无缓存 |
| Build IID 与实际镜像 ID | 均为 `sha256:60da12661750b6549e1d5c8e8c38b2e3890418ef4e595adda0226acad7dba1b2` |
| 配置核对 | 容器归属、镜像 ID、默认 CMD/Entrypoint、用户 `10001:10001`、工作目录 `/app`、bridge 网络、无挂载及唯一端口映射均通过 |
| 动态地址 | `127.0.0.1:32768 → 8000/tcp` |
| 就绪探测 | 前两次连接重置，第三次成功，原记录保留 |
| HTTP | 原版脚本十一项全部通过，八项 200、三项 422，包含六路由 OpenAPI 和两种 PR 非法输入 |
| 停止状态 | Running=false、Status=exited、ExitCode=0、OOMKilled=false |
| 关闭与清理 | 两条关闭完成日志存在，普通删除及残留查询通过 |

`docker stop` 未进入失败分支，日志未单独打印其数值退出码；本次远程日志也未单独查询容器内完整 Python 版本、系统信息或停止后的宿主机监听表。没有将本地退出码 23、HTTP 500 两个独立反例计为本次远程步骤。

CI 中三个 422 场景为空 code、PR 编号 0、PR 文件页码 0；它们不执行有效 GitHub 上游查询。构建需要访问镜像源和 PyPI，不能把整个 Docker job 称为完全断网。没有发布镜像或执行生产部署。

**CI #14 永久绑定 `7d570a64dc159de0553034143efc1c48920a1efb`。** 本批 README 更新属于后续文档改动，不能自动沿用该次 CI；后续提交按自身 SHA 核对，无需为每次文档 CI 再追加历史节。

### Day 11 有效 PR 文件列表最小实网验收记录（2026-11-16）

以下同样是此前实际完成的独立验收，本批没有重发业务请求。验收基线为分支 `day4/github-api` 的干净提交 `7d570a64dc159de0553034143efc1c48920a1efb`，没有未提交源码改动。

| 项目 | 实际记录 |
| --- | --- |
| 环境 | Windows AMD64、CPython 3.14.6，复用已核对的锁定开发环境 |
| 依赖版本 | FastAPI 0.147.0、HTTPX 0.28.1、httpx2 2.16.0、Pydantic 2.14.1 |
| 应用与依赖 | 导入项目 `backend/app/main.py`，通过 TestClient 在进程内调用真实应用及生产依赖；无依赖覆盖、无模拟上游 |
| 请求 | 一次 `POST /api/v1/github/pull-request/files`，`repository_url=https://github.com/psf/requests`、`pull_number=4`、`page=1` |
| 业务结果 | HTTP **200**，耗时 **4.284 秒**；`page=1`、`per_page=30`，返回四个文件 |
| 独立对照 | 连接器预先读取同一公开 PR 的同一页；应用响应顶层五字段及每个文件六字段完整匹配，包括顺序和 null |
| 健康与关闭 | 调用前后 `/health` 均为 200、`{"status":"ok"}`；TestClient 显式关闭，依赖覆盖前后均为空 |
| 范围收尾 | 35 个项目文件的集合、大小和 SHA-256 全部未变，忽略清单不变，分支、HEAD、干净工作区及空暂存区均保持不变 |

实际返回的文件元数据如下，四项 `previous_filename` 均为 null：

| filename | status | additions | deletions | changes |
| --- | --- | --- | --- | --- |
| `README.rst` | modified | 24 | 24 | 48 |
| `requests/async.py` | added | 43 | 0 | 43 |
| `requests/core.py` | modified | 226 | 226 | 452 |
| `test_requests.py` | modified | 8 | 22 | 30 |

该次仅调用一次应用业务路由，没有自动重试、下载文件源码或访问响应中的链接，没有更改应用的代理、证书和超时设置。生产客户端按既有固定 API、TLS 校验和不跟随重定向的设置访问真实 GitHub HTTPS，未使用 MockTransport。

记录保存在项目外的 `%TEMP%/RepoPilot-Day11-LiveFiles-99uz9qbd`，包含 `reference.json`、`acceptance-result.json` 和前后快照；记录已在后续独立调用中读回核对。

**范围：** 本次证明上述 Windows 进程内应用流程能够读取这个公开 PR 的第一页元数据，不保证所有 PR、分页组合或网络环境始终可用，不声明多页快照一致性。未启动 Uvicorn 或通过容器端口提交有效 PR 请求；有效 PR 文件列表经监听或容器端口访问、其他机器访问、Ubuntu 原生纯运行环境、镜像发布和生产部署仍按各自范围单独验收。Day 5 的匿名限流与超时、Day 10 概览实网及此前各批失败和警告继续保留。

### Day 12 本地实现与验收记录（提交前版本，历史）

以下整理此前批次已经完成的实际结果，**本次仅更新 README，没有重新安装、运行测试、构建镜像、发送 HTTP 请求或查询 CI**。当时验收源码基线为 `day4/github-api` 的 HEAD `e8ed12730a551332976ce812e354fe0d31163d51` 加十项 Day 12 未提交改动；该旧 HEAD 本身不包含 Day 12 功能。当时文档同步后累计十一项改动，暂存区为空，尚未提交、推送或验证对应的远程 CI。后续功能提交、远端核对、CI #16 与实网结果另节记录。

#### 分批实现与离线验证

| 范围 | 实际内容 |
| --- | --- |
| 模型 | 三字段请求、六字段响应及复用验证，新增 160 项模型测试 |
| 客户端 | 两阶段固定 GET、公开来源仓库与固定 SHA、流式和解码限制，新增 106 项客户端测试 |
| 路由 | 新增 PR 文件审查路由，只转换下载阶段十类异常，新增 63 项 API 测试；两份旧 API 测试仅同步七路由精确断言 |
| 冒烟 | 七路由、十二项实际请求及非法路径的精确 422 位置；模拟服务测试由 26 项扩展为 40 项 |

前述定向检查使用过 Anaconda Python 3.13.9 及其已有工具，不能作为平台锁定环境结果；API 定向检查出现的 Starlette TestClient/httpx 弃用警告保留，未安装依赖或过滤警告消除它。随后两平台全量检查使用各自锁定环境，如下单独记录。前置操作中曾发生审批超时或服务传输错误，相关命令未启动，没有进程退出码；恢复后通过正常审批执行，未将未执行步骤计作通过。

#### Windows 全新锁定开发环境

Windows 使用 AMD64 / CPython **3.14.6**，新建独立 venv，未启用系统包或用户 `site-packages`。旧开发环境曾因 pytest/pluggy 模块文件缺失而无法导入，原因未定位，也未修复；系统 PATH 中另有 Python 3.14.7，该解释器没有被用于本次 3.14.6 验收。

从官方 PyPI 使用哈希校验和仅 wheel 限制，实际安装 39 个 Windows 开发锁包，逐包版本及报告中的下载哈希均匹配。锁外只有引导包 pip 26.1.2，没有 pip-tools；实际导入路径也来自新 venv。开发锁安装执行一次，退出 0，耗时 124.087 秒，未把旧环境的包复制进来。

#### Debian 下载失败、完整性对照与离线安装

目标为固定基础镜像中的 **Debian 12/bookworm、Linux x86_64、glibc 2.36、CPython 3.12.16**，完整 Python 版本为 `3.12.16 (main, Oct 28 2026, 02:01:35) [GCC 12.2.0]`。基础镜像与既有 Linux 锁保持一致：

```text
python@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
```

下载过程没有一次性成功，保留以下失败和诊断，不以最终成功改写旧结果：

- 首次专用容器固定 pip 成功，安装开发锁时下载 anyio 发生 `IncompleteRead`，内部 pip 退出 2；没有执行质量检查。
- 同批唯一一次重试在下载 pip 26.1.2 时哈希不匹配，pip 退出 1，未进入开发锁安装。Windows 验收器打印错误时另遇 GBK 编码错误，原始错误后来以 UTF-8 读回核实，没有把编码错误当成唯一根因。
- 官方完整 pip wheel 为 1,813,144 字节；旧错误中的实际哈希恰好匹配其前 127,427 字节，支持该次校验错误来自下载截断。随后宿主机现有代理与容器未显式配置代理的路径，各对 pip、anyio 做一次完整下载对照，两文件的大小和哈希均通过；这没有证明网络故障永久消失。
- 恢复容器直连安装后，PyPI 索引请求再次出现 `SSL: UNEXPECTED_EOF_WHILE_READING`，开发锁安装退出 1；随后的“找不到版本”不能作为包不存在的证据。这些失败容器均正常停止并普通删除，未开始全量检查。
- 改为在宿主机现有代理路径准备官方 Linux wheel，批量下载仍有 TLS 中断和截断，说明故障不只发生在容器直连。最终 26 个文件本次完整下载通过，5 个从已记录官方来源的历史缓存重新核对哈希，8 个通过有时限的字节范围续传补齐；每段核对 `Content-Range`，最终完整文件必须匹配原 Linux 锁的 SHA-256。没有改锁、降低哈希要求、关闭 TLS 校验或修改持久代理配置。

全部 39 个目标 wheel 和独立的 pip 引导 wheel 核验后，才启动新的专用容器，挂载只读项目和项目外材料目录。**安装前已断开全部外部网络端点**，inspect 的 `Networks` 为 `{}`，检查时只有 `lo` 回环接口。容器在 `/tmp/repopilot-day12-dev` 新建隔离 venv，使用 `--no-index --find-links` 从已验证的 wheel 目录真实安装；开发锁仍启用 `--require-hashes --only-binary=:all:`，由 Linux 原生 pip 检查 wheel 与当前平台兼容性。

离线开发锁安装退出 0，耗时 11.108 秒，**不包含前述下载准备耗时**。39 个包逐项匹配原 Linux 开发锁，安装报告、下载清单和磁盘 wheel 的哈希交叉一致，来源追溯到官方 `files.pythonhosted.org`。锁外只有 pip 26.1.2，没有开发锁以外的项目依赖或 pip-tools；uvloop 0.23.0 及 Linux 下生效的 Uvicorn standard 依赖核对通过。离线安装成功不等于已经修复网络故障根因。

#### 两平台全量检查的实际结果

| 检查 | Windows AMD64 / CPython 3.14.6 | Debian 12 x86_64 / CPython 3.12.16 |
| --- | --- | --- |
| 开发锁实际安装 | 39 包，版本与哈希通过 | 39 包，断网从已核验 wheel 安装通过 |
| `pip check` | 无损坏依赖，退出 0 | 无损坏依赖，退出 0 |
| Ruff | 通过，退出 0 | 通过，退出 0 |
| 格式检查 | 25 个文件符合格式，退出 0 | 25 个文件符合格式，退出 0 |
| mypy | 6 个源文件通过，退出 0 | 6 个源文件通过，退出 0 |
| pytest | **2099 passed** | **2099 passed in 40.65s** |
| app 行覆盖率 | **744/745，约 99.87%** | **765/766，约 99.87%** |
| 未覆盖位置 | `app/github_client.py:310` | `app/github_client.py:310` |

两平台四项全量质量检查各执行一次，pytest 没有失败、跳过项或警告；160 项新模型、106 项新客户端、63 项新 API 和 40 项冒烟脚本测试均参与执行。两平台共有依赖版本按各自锁核对，包含 FastAPI 0.147.0、Pydantic 2.14.1、pytest 9.1.1、Ruff 0.17.1 和 mypy 2.4.0。

覆盖率终端整数显示为 99%，上表百分比根据已覆盖语句数计算。只收集 `app` 行覆盖率，未启用分支覆盖率或最低门槛；没有为消除第 310 行未覆盖而修改代码，不推测两平台语句数不同的原因，也不把这些结果解释为全部安全边界的证明。

Windows 检查产物位于项目外，40 个测试端口的收尾核对通过。Linux 原生检查时外网已断开，模拟 HTTP 服务只使用回环接口；40 个测试端口在检查后均可重新绑定。Linux 容器随后正常停止，自身退出码 0、`OOMKilled=false`，普通删除及无残留查询通过，基础镜像保留。没有启动 Uvicorn 或发布业务端口。

记录分别保留在 `%TEMP%/RepoPilot-Day12-WindowsAcceptance-nn8g92dh`、`%TEMP%/RepoPilot-Day12-DownloadDiagnostic-3fj4qbri` 和 `%TEMP%/RepoPilot-Day12-LinuxOfflineAcceptance-p2v57pg_`。此前失败安装目录另行保留，成功目录包含安装来源清单、原始失败与续传记录、质量日志、覆盖率、前后快照及 `final-audit.json`。Windows venv 保留，Linux 容器及其中的 venv 已删除。

#### 当前源码运行镜像与十二项真实 HTTP

本次使用 Docker CLI/Engine **29.8.0**、buildx **0.37.0**，以真实 `backend` 为上下文、原 Dockerfile 构建 Linux AMD64 镜像。**实际只构建一次，退出 0，耗时 73.582 秒**；虚拟环境和依赖安装层命中缓存，应用源码复制层实际执行，因此不是一次新的依赖下载或全新安装验收。

Build IID 与 image inspect 的实际 ID 一致，镜像保留：

```text
sha256:54a98d22826c8394b5e37898db6c89021c3b9f9cb9c4057ca47f70e6ba061b72
```

本地标签为 `repopilot-day12-runtime:local-860eaf37ee0242d7b2146150d50ddb75`，未发布到镜像仓库。

| 核对项 | 实际结果 |
| --- | --- |
| 系统与解释器 | Debian 12、x86_64、glibc 2.36、CPython 3.12.16；解释器及 `sys.prefix` 均在 `/opt/venv` |
| 应用与依赖 | `app.main` 来自 `/app/app/main.py`；六个源码文件和运行锁的字节哈希与主机快照一致；23 个运行包版本全部匹配锁，锁外只有 pip 26.1.2，无开发专用包或 pip-tools |
| 身份与配置 | UID/GID 为 10001，默认 CMD/Entrypoint、用户 `10001:10001`、工作目录 `/app` 保持一致，bridge 网络、无挂载 |
| 唯一端口映射 | `127.0.0.1:64316 → 8000/tcp` |
| `pip check` | 退出 0，`No broken requirements found.`；保留 `/.cache/pip` 不可写、缓存自动禁用的警告 |
| 宿主机脚本 | Windows AMD64 / CPython 3.14.6 直接运行仓库原版脚本，一次完整执行，退出 0，耗时 0.628 秒；stderr 为空，无失败的就绪探测 |

十二项均经宿主机动态端口访问真实 Uvicorn，没有使用 TestClient 或 MockTransport：

| 场景 | HTTP | 断言 |
| --- | --- | --- |
| 初始健康检查 | 200 | `status: ok` |
| Swagger HTML | 200 | HTML 标记正确，未加载 CDN |
| OpenAPI | 200 | 七个业务路由及方法正确 |
| 正常源码 | 200 | Python、零问题、空 issues |
| print 调用 | 200 | 一个 `PY_PRINT`、info、第 1 行 |
| 非法语法 | 200 | 一个 `PY_SYNTAX`、error |
| 空 code | 422 | 非空验证错误数组，位置指向 code |
| 包含顶层 raise 的源码 | 200 | 零问题，源码未执行 |
| PR 编号 0 | 422 | 位置精确为 `["body","pull_number"]` |
| PR 文件页码 0 | 422 | 位置精确为 `["body","page"]` |
| PR 文件路径 `../example.py` | 422 | 位置精确为 `["body","file_path"]` |
| 最后健康检查 | 200 | 服务仍正常 |

本批容器 ID 为 `31d3e1d73d4f5d2a12acb57820e216add8149bccf1025bf1fdbe939a28f17ef8`。`finally` 中 `docker stop -t 10` 退出 0，耗时 0.611 秒；容器为 `Running=false`、`Status=exited`、自身 `ExitCode=0`、`OOMKilled=false`，日志包含两条关闭完成信息。普通删除、无残留查询通过，Windows TCP 监听表确认端口 64316 无监听，没有用连接超时推断释放；未强制删除或操作其他 Docker 资源。服务日志没有警告，pip 缓存警告单独保留。

内容检查和 HTTP 阶段使用 bridge 网络，未断网；没有发送有效 GitHub 业务请求。完整记录在 `%TEMP%/RepoPilot-Day12-RuntimeHTTP-odliytto`，包含构建缓存、镜像内容、HTTP、停止、监听表和 `final-audit.json`。

#### 本地结果的范围与当时状态

各次最终快照均确认 38 个项目文件的集合、大小和 SHA-256 未变，5393 项忽略文件清单未变；验收时分支、HEAD、空暂存区和原十项改动均保持不变。Git 空白检查退出 0，保留 LF/CRLF 提示，未修改换行配置。本文档同步属于后续单独改动，不把它计入此前“未修改项目文件”的结论。

该阶段已完成 Day 12 离线功能测试、Windows 与 Debian 锁定开发环境，以及本机容器链路；当时有效 PR 头提交文件实网和对应新提交的 Ubuntu CI 尚未验证，随后分别完成如下记录。十二项 HTTP 中的新请求只验证非法输入，不能证明有效 PR 下载成功。Day 10 概览和 Day 11 文件列表的最小实网及其原 CI 继续绑定历史版本，不替代新接口验收。镜像发布和生产部署仍未验收。

### Day 12 功能提交、远端核对与 Backend CI #16 记录

以下记录来自此前已读取的实际 Git 输出、连接器结果与 job 日志，**本批仅同步文档，没有推送、查询远端或重新执行 CI**。

功能已创建普通本地提交 `85273c9de67f22cdb799975b571a00e0bc8666b1`，信息为 `feat: review Python files at pull request head commits`，直接父提交为 `e8ed12730a551332976ce812e354fe0d31163d51`。提交恰好包含十一项预期改动，提交 blob 与暂存快照一致，工作树文件未被提交操作改写。

#### 推送退出 1 与远端实际状态

当次仅执行一次指定引用的普通推送；现有 `http://127.0.0.1:7892` 代理通过 Git `-c http.proxy=...` 仅对该子进程生效，没有修改持久配置。命令耗时 7.658 秒，**退出码为 1**，远端拒绝信息为：

```text
cannot lock ref 'refs/heads/day4/github-api': is at 85273c9de67f22cdb799975b571a00e0bc8666b1 but expected e8ed12730a551332976ce812e354fe0d31163d51
```

推送前连接器读到父提交；命令退出后，连接器两次确认远端 `day4/github-api` 已是目标提交 `85273c9de67f22cdb799975b571a00e0bc8666b1`，并取得绑定该完整 SHA 的 CI #16。**远端已包含目标提交，不等于这一次推送命令成功；远端更新由哪次操作完成尚未确定。** 没有再次推送、强推或改写历史。本机远程跟踪引用没有因此刷新，当时的 `ahead 1` 不能替代连接器对远端实际状态的查询。

#### 运行身份与 Backend checks

- 运行：[Backend CI #16](https://github.com/tiezhi7/RepoPilot/actions/runs/44917171569)，Run ID 为 `44917171569`，attempt 为 `1`。
- 工作流为 `.github/workflows/backend-ci.yml`，事件为 `push`，分支为 `day4/github-api`。
- `head_sha` 与功能提交 `85273c9de67f22cdb799975b571a00e0bc8666b1` 完全一致，最终为 `completed / success`，Backend checks 与 Docker checks 的全部步骤成功。

| Backend checks 项目 | 该次实际日志结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64 |
| 隔离与 pip | 新建 `backend/.venv`，pip 26.1.2 来自该环境 |
| 项目依赖 | 从官方 PyPI 严格安装 Linux 开发锁 39 包，启用 `--require-hashes --only-binary=:all:` |
| `pip check` | `No broken requirements found.` |
| Ruff 与格式 | `All checks passed!`；`25 files already formatted` |
| mypy | 6 个源文件通过 |
| pytest | **2099 passed in 11.59s**，未报告测试警告或跳过项 |
| app 行覆盖率 | **765/766 条语句，约 99.87%**；仅 `app/github_client.py:310` 未覆盖，终端整数显示为 99%；未收集分支覆盖率 |

#### Docker checks

该 job 的 Ubuntu runner 为 24.04.5，Docker CLI/Engine **28.0.4**、buildx **0.39.0**，宿主机 Python **3.12.16**。构建成功，日志没有 `CACHED` 标记，虚拟环境创建、23 包严格运行锁安装及源码复制均实际执行，构建中的 `pip check` 通过；不据此断言所有环节绝无缓存。

Build IID 与实际镜像 inspect ID 一致：

```text
sha256:5c586ad67520db96dfbf43568370caf52e68abff2d6c75d3c0d577732c0b8bf5
```

容器完整 ID 为 `d0a5c521e25b5a6a3faee72b4c3376475a972ea0292bac31bfd34916cafa11b9`。归属、默认 CMD/Entrypoint、用户 `10001:10001`、工作目录 `/app`、bridge 网络、无挂载及唯一动态映射均核对通过，地址为 `127.0.0.1:32768 → 8000/tcp`。

原版脚本十二项真实 HTTP 全部通过，七路由 OpenAPI 正确：空 code、PR 编号 0、文件页码 0 和非法 PR 文件路径共四项返回 422，其余八项返回 200。就绪探测首次成功，没有失败的就绪探测记录；未发送有效上游 GitHub 查询。

清理步骤成功，`docker stop` 未进入失败分支，其数值退出码未单独打印。容器为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`；日志包含 `Application shutdown complete` 与 `Finished server process`，普通删除及残留检查通过。该次 CI 未单独查询容器内完整 Python 版本和系统信息，也没有重跑本地退出码 23、HTTP 500 两个独立反例。

远端核对与 CI 读取结束时，38 个项目文件的集合、大小与 SHA-256 均未变，工作区干净、暂存区为空，没有修改 README。记录位于 `%TEMP%/RepoPilot-Day12-Push-fjhkbfoh`，包含推送命令及原始退出结果、远端前后查询、CI 元数据、日志摘录和快照；完整 job 日志在对应 GitHub 运行记录中。本次文档同步不把 CI #16 的结果延伸到后续文档提交。

### Day 12 有效 PR 头提交文件最小实网验收记录

该次在功能提交 `85273c9de67f22cdb799975b571a00e0bc8666b1` 上复用保留的 Windows AMD64 / CPython **3.14.6** 锁定开发环境，重新核对 39 个锁定包版本与实际导入路径，锁外仅有 pip 26.1.2。**应用请求只执行一次，验收进程退出 0**；应用调用、前后健康检查及关闭观察阶段合计耗时 4.111 秒，本批文档更新没有重发请求。

入口使用进程内 TestClient 调用真实应用路由和默认生产依赖；没有依赖覆盖、MockTransport、客户端替换或代理注入。只读运行观察确认实际 HTTPX 配置为 `verify=True`、`follow_redirects=False`、`trust_env=False` 和默认传输层；该次上游为真实 GitHub HTTPS，未启动 Uvicorn、监听端口或容器。

实际请求为 `POST /api/v1/github/pull-request/file-review`：

```json
{
  "repository_url": "https://github.com/psf/requests",
  "pull_number": 4,
  "file_path": "requests/async.py"
}
```

连接器预查读取了 [psf/requests#4](https://github.com/psf/requests/pull/4) 及其文件列表，该路径在列表中为新增文件；这只是选样过程，应用本身没有增加文件列表请求。预查先遇到连接器传输错误，允许的一次重试后成功；Contents 和 Git blob 工具均返回解码文本，辅助核对首次按 JSON 读取失败，随后改为在内存中重算 Git blob 哈希。上述预查和格式处理不算应用请求，也没有触发应用重试。

| 实网核对项 | 该次实际结果 |
| --- | --- |
| 应用响应 | HTTP 200，精确六字段响应与独立参考一致 |
| 来源仓库 | `https://github.com/digitalxero/requests`，PR 响应声明为公开仓库 |
| 头提交 SHA | `f96157d259e43d9dfa9adeae54a9779004d35cf6` |
| 完整源码 | 1,030 字节，严格 UTF-8；下载结果与连接器参考的 SHA-256 一致 |
| Git blob 身份 | 重算 `blob <字节数>\0<内容>` 的 SHA-1，与文件列表中的 `d0d66c236a7417069a17257e16d2830da85c4324` 一致 |
| 静态审查 | 审查器收到完整源码一次，返回 `language: python`、`issue_count: 0`、`issues: []`，与参考源码的静态分析结果一致 |
| 健康与资源 | 请求前后 `/health` 均为 200、`status: ok`；两份上游响应、生产客户端及 TestClient 均关闭，无观察器错误 |

只读观察确认实际恰好发出以下两次 GET，均返回 200，均设置 `Accept-Encoding: identity`；第一份响应关闭后才开始第二次请求：

1. `https://api.github.com/repos/psf/requests/pulls/4`
2. `https://api.github.com/repos/digitalxero/requests/contents/requests/async.py?ref=f96157d259e43d9dfa9adeae54a9779004d35cf6`

源码的 SHA-256 为 `da76bb677e50c5bec94fd2cca0091611eb3219be21e12db7ee493bb6b47d8368`。源码只在内存中作为 AST 分析数据，未执行、导入或写入项目外验收文件；记录只保存选择信息、哈希、审查响应及资源观察元数据，没有保存完整源码。

记录位于 `%TEMP%/RepoPilot-Day12-LivePRFile-ku7jnuqs`，包括 `reference-metadata.json`、`live-result.json`、`scope-comparison.json` 及可独立读回的前后快照。收尾确认 38 个项目文件的集合、大小、SHA-256 和 5393 项忽略文件清单均未变，分支与 HEAD 不变，工作区干净、暂存区为空，两项 Git 空白检查退出 0；没有安装依赖、修改配置、提交或推送。

**范围：** 该次证明上述 Windows 进程内应用流程能够读取这个公开 PR 的固定头提交文件，并给出静态审查结果；零问题不是完整正确性或安全保证，不代表所有 PR、文件或网络环境始终可用。它与 CI #16 的十二项本机 HTTP 分开记录；有效 PR 文件经监听或容器端口访问、Ubuntu 原生纯运行环境、镜像发布、其他机器访问及生产部署仍需独立验收。此前符号链接识别边界、下载故障、匿名限流及警告继续保留。

### Day 13 本地实现与验收记录（提交前版本，历史）

以下整理此前批次已经完成的结果，**本次仅更新 README，没有重新安装依赖、运行测试、构建镜像、发送 HTTP 或查询 CI**。验收基线为 `day4/github-api` 的 HEAD `9dc8e171db51520f024266743cf873b51b08ca67` 加十一项未提交改动，共 41 个项目文件；旧 HEAD 本身不含 Day 13 功能。本次 README 更新后累计十二项改动，暂存区仍为空，功能与文档均未提交或推送。

#### 分批实现与离线验证

| 范围 | 已完成内容 |
| --- | --- |
| 模型 | 严格列表与 1–3 数量、唯一路径、三字段请求、五字段响应和两字段文件结果项；新增 151 项测试 |
| 客户端 | 一次 PR 查询、同一来源与 SHA 的顺序文件下载、失败停止、逐文件配额与严格解码；新增 149 项测试 |
| API | 整批下载成功后才审查、下载失败零次审查、十类固定错误、资源关闭及旧接口兼容性；新增 90 项测试 |
| 冒烟 | 八路由 OpenAPI、十三项检查，增加空批量路径列表的精确 422 位置；模拟服务测试由 40 项扩展为 55 项 |

测试使用模拟 GitHub 传输并阻断真实外部 HTTP/DNS；冒烟测试另使用临时回环 HTTP 服务和真实脚本子进程，包含 `python -O` 成功及失败场景。它们不构成有效 PR 批量审查的 GitHub 实网验收。既有七个业务路由、单文件客户端、依赖关闭方式和规则保持兼容，没有新增依赖或修改四份锁。

#### 两平台锁定开发环境全量检查

Windows 实际为 AMD64 / CPython 3.14.6，**复用此前保留并重新核实的 Day 12 锁定开发 venv，没有重新安装依赖，也不是一次全新安装验收**。隔离、解释器、包导入位置与 39 个 Windows 开发锁版本逐项核对通过，锁外只有 pip 26.1.2，无 pip-tools。

Debian 使用本地固定摘要基础镜像 `python@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337`，Docker CLI/Engine 29.8.0，实际为 Debian 12、x86_64、glibc 2.36、CPython `3.12.16 (main, Oct 28 2026, 02:01:35) [GCC 12.2.0]`。新容器从启动起使用 `--network none`，项目与 wheel 目录只读挂载，只有 `lo` 回环接口；未拉取基础镜像或构建应用镜像。

Linux 安装前重新核对历史目录中 40 个 wheel 的完整字节哈希、包元数据与已记录官方来源，其中 39 个匹配 Linux 开发锁，另一个为独立固定的 pip。新建 `/tmp/repopilot-day13-dev`，通过 `--no-index --find-links /wheels --require-hashes --only-binary=:all:` 真正安装；没有新下载、源码构建或放宽校验。39 个项目包版本及安装报告哈希全部匹配，锁外只有 pip 26.1.2，没有 pip-tools、系统包或用户 site-packages。新 venv 与基础 Python 共享标准库是正常行为。

两平台实际依赖均包含 FastAPI 0.147.0、Starlette 1.9.0、HTTPX 0.28.1、httpx2 2.16.0、Pydantic 2.14.1、pytest 9.1.1、Ruff 0.17.1、mypy 2.4.0 和 pytest-cov 7.1.0；Linux 另有按锁生效的 uvloop 0.23.0。各检查只运行一次：

| 检查 | Windows / CPython 3.14.6 | Debian / CPython 3.12.16 |
| --- | --- | --- |
| pip check | 无损坏依赖，退出 0 | 无损坏依赖，退出 0 |
| Ruff | All checks passed，退出 0 | All checks passed，退出 0 |
| 格式检查 | 28 files already formatted，退出 0 | 28 files already formatted，退出 0 |
| mypy app | 6 个源文件通过，退出 0 | 6 个源文件通过，退出 0 |
| pytest | **2504 passed in 42.90s**，退出 0 | **2504 passed in 50.22s**，退出 0 |
| app 行覆盖率 | **861/862，约 99.88%** | **887/888，约 99.89%** |

两次 pytest 都没有失败、跳过或测试警告；三份 Day 13 新测试和 55 项冒烟测试全部参与执行。覆盖率 JSON 均仅报告 `backend/app/github_client.py:328` 未覆盖；终端整数列显示 99%，未收集分支覆盖率，也未为提高覆盖率修改代码。不同环境的语句总数按实际输出分别记录，不推断差异原因；这些数字不证明所有分支、输入组合或安全边界。

Windows 与 Linux 各记录 55 个测试端口，结束时均无监听。Linux 容器正常停止，停止命令退出 0、耗时 0.286 秒；容器为 `exited`、`ExitCode=0`、`OOMKilled=false`，随后普通删除并确认无残留。Docker 最初未在该会话 PATH 或常见安装路径中找到，后从用户级安装位置确认并正常执行；前面的查找失败不记为 Docker 引擎故障。

记录分别位于 `%TEMP%/RepoPilot-Day13-WindowsAcceptance-nkynm2v4` 和 `%TEMP%/RepoPilot-Day13-LinuxAcceptance-i74pr7_z`，包含环境、逐包核对、检查日志、覆盖率、测试结果和可独立读回的快照。Git 的 LF/CRLF 提示保留，未修改换行配置。

#### 当前源码运行镜像与十三项真实 HTTP

验收准备曾因自动审批流中断而停在保存项目外脚本之前：命令未启动、没有进程退出码，当轮实际构建与 HTTP 次数均为零，也没有创建容器。恢复正常审批后，在新的记录目录中完成后续操作，没有绕过审批或把受阻步骤计为成功。

实际只构建一次，Docker CLI/Engine 29.8.0、buildx 0.37.0；构建退出 0，耗时 94.962 秒。工作目录、虚拟环境和依赖安装层命中缓存，应用源码复制层实际执行，**不属于一次全新依赖安装验收**。Build IID 与 image inspect 的完整 ID 一致，镜像保留：

```text
sha256:921eaa7c9416a7d4e2becac6ed95d1a1ddc0a87b49cb75721a65beeea7323211
```

镜像内容核对确认 Debian 12、Linux x86_64、glibc 2.36、CPython 3.12.16；解释器和 `sys.prefix` 指向 `/opt/venv`，UID/GID 为 `10001:10001`。23 个运行包版本逐项匹配 Linux 运行锁，锁外只有 pip 26.1.2，无开发专用包或 pip-tools。`app.main` 来自 `/app/app/main.py`，六个源码文件及镜像内运行锁的集合、大小和字节哈希与构建前主机快照一致。

按本次完整镜像 ID 启动默认服务，核对默认 CMD/Entrypoint、用户、`/app` 工作目录、bridge 网络和无挂载；唯一端口映射为 `127.0.0.1:52494 → 8000/tcp`。内容检查未断开 bridge 网络。`pip check` 退出 0、无损坏依赖，同时保留 `/.cache/pip` 不可写、缓存自动禁用的警告，未过滤或改镜像消除它。

Windows AMD64 / CPython 3.14.6 直接运行仓库原版标准库脚本，经宿主机动态端口访问真实 Uvicorn。只运行一次完整冒烟，退出 0、耗时 1.318 秒；stderr 为空，没有失败的就绪探测，也未加载 Swagger CDN：

| 场景 | HTTP | 结果 |
| --- | --- | --- |
| 初始健康 | 200 | 正文正确 |
| Swagger HTML | 200 | 包含预期 UI 标记 |
| OpenAPI | 200 | 八个业务路由及方法正确 |
| 正常源码 | 200 | Python、零问题 |
| print 调用 | 200 | 一个 PY_PRINT、info、第 1 行 |
| 非法语法 | 200 | 一个 PY_SYNTAX、error |
| 空 code | 422 | 验证错误数组指向 code |
| 源码不执行 | 200 | 含顶层 raise 的字符串只作静态分析 |
| PR 编号 0 | 422 | 位置为 `["body","pull_number"]` |
| PR 文件页码 0 | 422 | 位置为 `["body","page"]` |
| 非法 PR 文件路径 | 422 | 位置为 `["body","file_path"]` |
| 空批量路径列表 | 422 | 位置为 `["body","file_paths"]` |
| 最后健康 | 200 | 服务仍正常 |

`finally` 实际执行：`docker stop -t 10` 退出 0、耗时 0.790 秒；容器为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`，两条关闭完成日志均存在。容器已普通删除并确认无残留，Windows TCP 监听表确认端口 52494 无监听，没有用连接超时作为释放证据。完整命令、输出、状态和快照保存在 `%TEMP%/RepoPilot-Day13-RuntimeHTTP-q62g75uq`。

#### 范围与提交状态

各批结束时均独立读回起始快照，41 个文件的集合、大小和 SHA-256 全部一致，5393 项忽略文件清单未变，分支、HEAD、空暂存区和原十一项改动保持不变；两项 Git 空白检查退出 0。以上“文件未变”只描述各验收批次，本次 README 更新是后续单独改动。

当前已完成两平台锁定开发环境和 Windows 经 Docker Desktop 访问当前运行镜像的本机链路。十三项 HTTP 中的批量请求仅验证无效输入，**有效 PR 批量读取与审查实网、Day 13 新提交对应的 Ubuntu CI 尚未验证**。Day 12 单文件实网与其历史 CI 不替代新批量接口验收；Ubuntu 原生纯运行环境、镜像发布、其他机器访问和生产部署也仍需单独验收。

以上 Day 13 本地记录保留提交前时点的状态；此后完成的提交、推送及远程 CI 另记如下，不追溯改写本地结果或当时未验证的结论。

### Day 13 提交、推送与 Backend CI #18 记录（历史，绑定指定提交）

以下依据此前批次保存并已读核的记录整理，**本次没有联网、重新查询 CI、安装依赖、运行测试或操作容器**。

- 功能提交：`14bf93ecf22216294ebd02bfbee402e699697012`，信息为 `feat: review multiple Python files from a pull request`。
- 直接父提交：`9dc8e171db51520f024266743cf873b51b08ca67`。普通本地提交执行一次、退出 0，恰好包含已审查的十二个文件，新增 2240 行、删除 40 行；提交 blob 与暂存版本一致，工作树文件内容未变。
- 普通 Git 推送执行一次、退出 0，使用完整 refspec `14bf93ecf22216294ebd02bfbee402e699697012:refs/heads/day4/github-api` 和 `--no-follow-tags`，未强制推送或发布镜像。
- 当时 Windows 已启用 `http://127.0.0.1:7892`，仅对该 Git 子进程临时指定代理，未修改持久 Git 或代理配置。推送前一次 Git 只读查询确认远端为父提交，推送后连接器实时确认远端为完整功能 SHA；该路径成功不证明此前连接故障根因已定位或修复。
- 运行：[Backend CI #18](https://github.com/tiezhi7/RepoPilot/actions/runs/45021279957)，Run ID `45021279957`，attempt `1`。
- 工作流 `.github/workflows/backend-ci.yml`，事件 `push`，分支 `day4/github-api`，`head_sha` 与上述功能提交一致；最终为 `completed / success`，Backend checks、Docker checks 及其步骤均成功。

#### Backend checks：远程实际记录

| 项目 | 该次日志结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5、CPython 3.12.16 x64 |
| 虚拟环境与 pip | 新建独立 `backend/.venv`，pip 26.1.2 来自该环境 |
| 项目依赖 | 从官方 PyPI 严格安装 Linux 开发锁 39 个包，使用 `--require-hashes --only-binary=:all:` |
| pip check | No broken requirements found |
| Ruff | All checks passed |
| 格式检查 | 28 files already formatted |
| mypy app | 6 个源文件通过 |
| pytest | **2504 passed in 15.04s**，未报告测试警告或跳过项 |
| app 行覆盖率 | **887/888，约 99.89%**，仅 `app/github_client.py:328` 未覆盖；终端整数列为 99%，未收集分支覆盖率 |

该结果属于此完整提交的 Ubuntu 开发环境；39 包开发锁不等于已单独验证 Ubuntu 原生纯运行环境，也不改变原 Windows 与 Debian 本地验收的时间、语句数或范围。

#### Docker checks：远程实际记录

Runner 为 Ubuntu 24.04.5，Docker CLI/Engine 28.0.4、buildx 0.39.0，宿主机 Python 3.12.16。构建成功，日志没有 `CACHED` 标记，虚拟环境创建、运行锁的 23 包严格安装和源码复制均实际执行，构建中的 `pip check` 通过；不据此断言所有环节绝无缓存。Build IID 与实际镜像 ID 一致：

```text
sha256:d57261e5f9ead44aa59d2f970e629f5d2006157fc2c6f7cf60fe43c620e6101d
```

按该镜像启动的容器归属和配置核对通过：默认 CMD/Entrypoint、用户 `10001:10001`、工作目录 `/app`、bridge 网络、无挂载，以及唯一动态映射 `127.0.0.1:32768 → 8000/tcp` 均符合配置。日志未单独查询输出容器内完整 Python 版本或系统信息，不能把宿主机版本当成该项查询结果。

原版脚本十三项真实 HTTP 全部通过，包含八路由 OpenAPI；空 code、PR 编号 0、文件页码 0、非法 PR 文件路径、空批量路径列表共五项返回 422，其余八项返回 200。错误位置断言全部通过，没有失败的就绪探测，未加载 Swagger CDN，也未执行有效上游 GitHub 查询。

清理步骤实际成功：`docker stop` 未进入失败分支，但日志未单独打印其数值退出码；容器为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。两条关闭完成日志存在，普通删除及删除后的残留检查通过。未发布镜像，没有把本地单独的失败反例当作该次远程工作流额外执行的步骤。

查询期间出现过连接器传输错误，Docker 日志读取也曾两次返回 `Transport closed`；随后通过同一连接器成功读取并核对两份实际 job 日志，没有重复推送或重新运行 CI。推送与 CI 验收结束时，41 个项目文件的集合、大小及 SHA-256、5393 项忽略文件清单均未变，工作区干净、暂存区为空，README 当时没有修改。命令、日志摘录和可独立读回的快照保存在 `%TEMP%/RepoPilot-Day13-Push-ihkxnvn3`，完整日志另见上述 GitHub 运行记录。

**范围：** CI #18 证明该功能提交的 Python 与 Docker 自动化检查通过，不证明有效 PR 批量读取与审查实网、其他机器访问限制、镜像发布或生产部署通过。本次 README 同步是后续单独改动，尚未提交，CI #18 不自动成为后续文档提交的验收结果。

### Day 13 有效 PR 批量文件最小实网验收记录

该次验收基于分支 `day4/github-api`、文档提交 `53887cf56b07f27edf2dc58a00719ffab792366f`，工作区干净；该提交已包含 Day 13 批量功能。复用此前保留并重新核实的 Windows AMD64 / CPython **3.14.6** 锁定开发 venv，39 个 Windows 开发锁包版本一致，锁外只有 pip 26.1.2，没有重新安装依赖或创建全新环境。

入口使用进程内 TestClient 调用真实应用路由和默认生产依赖，上游为真实 GitHub HTTPS；没有依赖覆盖、MockTransport、客户端/审查器替换或应用代理注入。只读观察确认实际 HTTPX 配置为 `verify=True`、`follow_redirects=False`、`trust_env=False`、默认 HTTPTransport，未发送 Authorization；connect 超时为 3 秒，read/write/pool 各为 5 秒。没有启动 Uvicorn、监听端口或容器。

实际只执行一次 `POST /api/v1/github/pull-request/batch-file-review`，没有应用请求重试：

```json
{
  "repository_url": "https://github.com/psf/requests",
  "pull_number": 4,
  "file_paths": ["requests/async.py", "test_requests.py"]
}
```

| 实网核对项 | 该次实际结果 |
| --- | --- |
| 应用响应 | HTTP 200，POST 耗时 **3.150 秒**；应用调用、前后健康与关闭观察阶段合计 **3.382 秒**，验收进程退出 0 |
| 返回结构 | 精确五字段 `repository_url`、`pull_number`、`head_repository_url`、`head_sha`、`files`，字段值、文件顺序及嵌套审查结果与独立参考完全一致 |
| 来源仓库 | `https://github.com/digitalxero/requests`，PR 响应声明为公开仓库 |
| 头提交 SHA | `f96157d259e43d9dfa9adeae54a9779004d35cf6`，两个 Contents 请求均显式固定为同一 SHA |
| 请求次数 | 应用恰好三次上游 GET，均为 200；未查询文件列表、默认分支或下载链接 |
| 下载与审查顺序 | 每份响应在下一次 GET 前关闭；整批下载及响应关闭完成后，两份完整源码各调用一次审查器 |
| 静态结果 | 两个文件均为 `language: python`、`issue_count: 0`、`issues: []`，合计 3,367 字节 |
| 健康与资源 | 请求前后 `/health` 均为 200、`status: ok`；三份上游响应、生产客户端及 TestClient 均关闭 |
| 观察与输出 | 没有观察器错误，依赖覆盖保持为空，运行观察钩子已恢复；stderr 为空，没有警告输出 |

应用实际请求的固定地址如下；均设置 `Accept-Encoding: identity`，不跟随重定向：

1. `https://api.github.com/repos/psf/requests/pulls/4`
2. `https://api.github.com/repos/digitalxero/requests/contents/requests/async.py?ref=f96157d259e43d9dfa9adeae54a9779004d35cf6`
3. `https://api.github.com/repos/digitalxero/requests/contents/test_requests.py?ref=f96157d259e43d9dfa9adeae54a9779004d35cf6`

独立参考读取另发出三次 GET，全部返回 200，**不计入应用的三次请求**；这两个阶段合计六次 GitHub GET。参考客户端仅对自身使用当时已启用的 Windows `http://127.0.0.1:7892` 代理，应用保持默认直连，未修改持久配置。参考读取严格校验 Contents 的 Base64、UTF-8、身份及大小，并从原始字节重算 Git blob SHA-1，与 API 的文件 SHA 一致；应用下载结果的大小与 SHA-256 再与该参考逐项比对：

| 文件 | 源码字节数 | SHA-256 | Git blob SHA-1 |
| --- | --- | --- | --- |
| `requests/async.py` | 1,030 | `da76bb677e50c5bec94fd2cca0091611eb3219be21e12db7ee493bb6b47d8368` | `d0d66c236a7417069a17257e16d2830da85c4324` |
| `test_requests.py` | 2,337 | `1340be7695e00df73a07c3a23d85f3963179af1119393232e1fce0b069d34bf7` | `20f6ab67d5ab060894f87d79491fdad68becf4a3` |

准备阶段曾有两次连接器失败，均未取得 PR 数据，不算 RepoPilot 的 HTTP 错误或应用请求结果。保存参考脚本也曾被审批传输错误阻止；后续保存应用脚本首次审批超时，命令未启动，按错误明确允许的一次重试后成功。恢复正常审批后才完成参考与应用操作，没有绕过审批，也没有因此重发应用请求。

源码只在内存中解码、计算哈希并交给既有 AST 审查器；没有执行、导入或保存完整下载源码。参考阶段的两次静态分析与应用阶段的两次审查分别计数。记录位于 `%TEMP%/RepoPilot-Day13-LiveBatch-ak_p4a_v`，包含 `reference.json`、`live-result.json`、`final-audit.json`、日志及可独立读回的快照；辅助脚本是可信验收代码，记录文件不含下载的完整源码。

该次实网验收收尾确认 41 个项目文件的集合、大小和 SHA-256、5393 项忽略文件清单全部未变；分支、HEAD、干净工作区及空暂存区保持不变，两项 Git 空白检查均退出 0。没有安装依赖、重跑测试、查询 CI、提交或推送。本次 README 同步发生在该验收之后，只读取保存的记录，没有重发上述请求。

**范围：** 本次证明上述 Windows 进程内应用流程能够按同一公开来源和固定 SHA 顺序读取这两个文件，并分别静态审查。零问题不是完整正确性或安全保证，不代表所有 PR、路径组合或网络环境始终可用；单个成功样本也不替代离线失败路径测试。它与 CI #18 的十三项本机 HTTP 分开记录，未验证有效 PR 批量请求经监听服务或容器端口访问。Ubuntu 原生纯运行环境、镜像发布、其他机器访问和生产部署仍待单独验收。此前符号链接识别边界、匿名限流、下载/TLS 故障及警告继续保留；旧记录中的“尚未验证”描述各自当时状态，不追溯改写。

### Day 14 本地实现与验收记录（提交前版本，历史）

以下保留上次 README 同步时整理的本地结果，**该次文档批次没有安装依赖、重跑测试、构建镜像、发送 HTTP 或查询 CI**。当时验收基线为 `day4/github-api` 的 HEAD `8241d3e13335726ef9c55aad6dfee2816dbdfa79` 加七项未提交改动，共 42 个项目文件；该旧 HEAD 本身不含 Day 14 规则。当时加入 README 后累计八项改动，功能和文档尚未提交或推送。此后完成的提交、推送和 CI #21 另节记录，不追溯改写本地结果。

#### 实现、定向回归及准备阶段记录

第一批仅修改 `schemas.py`、`rules.py` 并新增 `test_mutable_default_rule.py`。新规则返回问题列表，允许同一函数的多个默认值分别报告；原三个规则函数的 AST 比对一致，统一收集器仍只调用一次 `ast.walk`，`reviewer.py`、路由和 GitHub 客户端未修改。模型只追加新枚举值，没有把规则编号放宽为任意字符串。

实现前，列表默认值样例按预期失败，旧实现返回零问题。实现后，新规则与原审查器测试独立运行 **54 passed in 0.27s**；旧源码 API 独立回归 **37 passed in 0.72s**。此前组合运行输出 54 个成功标记后停滞，已中止，工具退出 1，没有通过汇总；辅助进程查询未取得结果，原因仍未定位，不能以拆分通过改写原结果。

第一批保存项目外快照时，正常审批先超时，明确允许的一次重试后审批流断开；两次命令均未启动，没有进程退出码或持久快照。该阶段使用会话内已读核的文件哈希基线核对范围，没有换通道执行受阻的保存操作。后续全量验收批次分别保存了新的独立快照，不补写或补证首批缺失的持久记录。

第二批仅补充源码 API、PR 批量 API 测试及冒烟脚本/测试，前三个文件逐字节未变。三份指定测试文件 **203 passed in 30.22s**，未报告警告或跳过项。新批量用例使用真实生产依赖、客户端和审查器，仅模拟上游传输，检查整批响应关闭后才审查、一次读取/审查、固定 SHA、逐文件计数与排序及客户端关闭。模拟 HTTP 服务则不导入应用或审查源码，用独立响应验证原版脚本的实际请求、失败结论和 `python -O` 行为。

定向阶段格式检查曾因换行排版退出 1，均只手动修正本批文件的排版，AST 比对确认断言逻辑未变，未削弱条件。Ruff、格式、当批 mypy 和 Git 空白检查的通过结果按各自批次保留；后两次全量验收如下另记，不将早期停滞归因于尚未证实的环境问题。

#### Windows 复用环境与 Debian 全新离线环境

Windows 为 AMD64 / CPython **3.14.6**，复用此前保留的 Day 12 锁定开发 venv。重新核对解释器、`sys.prefix`、导入搜索路径、未启用系统/用户 site-packages，以及 39 个 Windows 开发锁包的精确版本；锁外仅 pip 26.1.2，无 pip-tools。**没有重装依赖，也不是全新安装验收**。

Linux 使用本地固定基础镜像 `python@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337`，Docker CLI/Engine 29.8.0。实际为 Debian 12/bookworm、x86_64、glibc 2.36、CPython `3.12.16 (main, Oct 28 2026, 02:01:35) [GCC 12.2.0]`。准备时 Linux 引擎管道不可用，CLI 与 Desktop 状态查询退出 1；随后使用已安装的官方 CLI 启动现有 Docker Desktop，退出 0，再核对引擎与镜像成功，没有修改 Docker 配置或拉取镜像。

新开发容器从启动起使用 `--network none`，项目和 wheel 目录只读挂载，只有本批记录目录可写，未发布端口；安装与检查时只有 `lo` 回环接口。在新建的 `/tmp/repopilot-day14-dev` 中真实安装，`sys.base_prefix` 为 `/usr/local`，没有系统包或用户包。安装前重新核对已有 40 个 wheel 的完整字节哈希、包名、版本及历史官方 PyPI 来源记录：39 个匹配当前 Linux 开发锁，另一个是固定的 pip。通过 `--no-index --find-links /wheels --require-hashes --only-binary=:all:` 离线安装；安装报告逐包版本、文件来源与哈希全部一致，没有新下载、源码构建、pip-tools 或额外项目依赖。

两平台的项目依赖均沿用对应锁文件；Linux 的 uvloop 0.23.0 存在。各平台的五项检查均只执行一次，全部首次通过，退出码均为 0：

| 检查 | Windows / CPython 3.14.6 | Debian / CPython 3.12.16 |
| --- | --- | --- |
| pip check | No broken requirements found | No broken requirements found |
| Ruff | All checks passed | All checks passed |
| 格式检查 | 29 files already formatted | 29 files already formatted |
| mypy app | 6 个源文件通过 | 6 个源文件通过 |
| pytest | **2571 passed in 36.02s** | **2571 passed in 41.60s** |
| app 行覆盖率 | **870/871，约 99.89%** | **896/897，约 99.89%** |
| 规则模块行覆盖率 | 32/32 | 32/32 |

JUnit 报告均确认没有失败、错误或跳过项，pytest 未报告警告；规则 46、源码 API 43、批量 API 91 和冒烟 69 项均参与全量执行。两份覆盖率 JSON 都只列出 `app/github_client.py:328` 未覆盖；终端整数列显示 99%。不同平台的语句数按各自实际输出保留，不推测差异原因；未启用分支覆盖率或最低门槛，行覆盖率不证明所有组合和安全边界。

Linux 验收完成后，记录的 69 个测试端口在 `/proc/net/tcp` 和 `tcp6` 中均无 LISTEN 残留。本批开发容器正常停止，命令退出 0、耗时 0.184 秒；容器自身为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`，随后普通删除并确认无残留，没有操作其他容器、镜像或卷。基础镜像及 40 个 wheel 保留，wheel 字节未变。

记录分别位于 `%TEMP%/RepoPilot-Day14-WindowsAcceptance-022vbjgw` 和 `%TEMP%/RepoPilot-Day14-LinuxAcceptance-3sxyur25`，包含环境、命令、安装报告、日志、覆盖率、JUnit 与独立读回的前后快照。

#### 当时运行镜像与十四项真实 HTTP

构建及 HTTP 验收同样基于上述 HEAD 加七项未提交改动，不是只使用该旧提交中的源码。Docker CLI/Engine **29.8.0**、buildx **0.37.0**；实际构建命令只执行一次，退出 0，耗时 **92.265 秒**。工作目录、venv、运行锁复制及依赖安装层命中缓存，应用源码复制层实际执行，**不属于全新运行依赖安装验收**。Build IID 与 image inspect 的完整 ID 一致，镜像保留：

`sha256:a6ad196b928b23f1c5a3cdc2d7a46f207c9f154b2622e2bdf7d244b9c49f151f`

内容检查确认 Debian 12、Linux x86_64、glibc 2.36、CPython 3.12.16；解释器和 `sys.prefix` 指向 `/opt/venv`，实际 UID/GID 为 `10001:10001`。23 个运行包版本逐项匹配 Linux 运行锁，锁外只有 pip 26.1.2，无开发专用包或 pip-tools；`app.main` 来自 `/app/app/main.py`，六个源码文件和镜像内运行锁的集合、大小及字节哈希与主机快照一致。

容器保留默认 JSON CMD/Entrypoint、非 root 用户和 `/app` 工作目录，使用 bridge 网络、无挂载，唯一映射为 `127.0.0.1:50331 → 8000/tcp`。内容检查没有断开 bridge 网络。`pip check` 退出 0、无损坏依赖，同时保留 `/.cache/pip` 不可写、缓存自动禁用的 warning，没有过滤或修改镜像消除它。

Windows AMD64 / CPython 3.14.6 直接运行仓库原版标准库脚本，经宿主机端口访问真实 Uvicorn；仅执行一次完整冒烟，命令退出 0、耗时 **0.912 秒**。十四项全部通过：九项 200、五项 422，包含八路由 OpenAPI；新增可变默认参数样例恰好返回一个 `PY_MUTABLE_DEFAULT`、warning、第 2 行。没有失败的就绪探测，stderr 为空；没有使用 TestClient 或 MockTransport，没有加载 Swagger CDN，也没有执行有效上游 GitHub 查询。

`finally` 实际执行：`docker stop -t 10` 退出 0，耗时 **0.865 秒**；容器自身为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`，两条关闭完成日志均存在。容器已普通删除并确认无残留，没有强制删除；Windows TCP 监听表确认端口 50331 无监听，没有把连接超时当作释放证据。本批容器 ID 为 `129d88d8153811bc211e4bdc2bfc73393db7136d9eaa9a651528f30ce465c50d`，镜像及其本地标签保留，没有发布镜像。

构建、镜像与容器配置、内容、pip 警告、HTTP、关闭日志和快照位于 `%TEMP%/RepoPilot-Day14-RuntimeHTTP-lkw509d1`；`result.json` 记录实际结论。

#### 范围与当时提交状态

上述两平台全量及运行镜像验收结束时，均独立读回前后快照，42 个文件的集合、大小和 SHA-256、5393 项忽略文件清单全部未变，分支和 HEAD 不变、暂存区为空，仍恰好七项预期改动。Git 空白检查均退出 0，既有 LF/CRLF 提示保留。这里的“未变”描述各验收批次；当时 README 同步是此后的单独第八项改动，没有重跑验收。

**范围：** Windows 结果属于复用的锁定开发环境，Linux 结果属于 Debian 全新离线开发容器；十四项 HTTP 属于 Windows 经 Docker Desktop 访问当时运行镜像的本机链路。这些本地结果本身不替代 Ubuntu 原生纯运行环境或对应提交的远程 CI，也不代表有效 GitHub 业务查询经监听/容器端口、新版本 PR 实网、其他机器访问限制、镜像发布或生产部署通过。当时功能与文档尚未提交或推送，对应远程 CI 也未验证；后续 CI #21 如下独立记录。Day 4—Day 13 的历史正文、提交绑定、失败及警告保留。

### Day 14 提交、推送与远程 CI 验收记录（历史，绑定指定提交）

本节依据此前已保存的提交、推送、连接器查询和两个 job 的完整日志整理，**本次仅更新 README，没有重新推送、查询远程或执行验收**。功能提交为 `e2e4a20325cd6df08dc6c56cd62d0ca892c01fd6`，提交信息为 `feat: detect mutable default arguments`，直接父提交为 `8241d3e13335726ef9c55aad6dfee2816dbdfa79`；恰好包含八个已审查文件，新增 642 行、删除 24 行。

随后普通推送仅执行一次，使用完整 SHA 与 `refs/heads/day4/github-api` 的 refspec，Git 退出 0。Windows 已启用的本地代理只对该 Git 子进程临时生效，没有修改持久配置；没有强制推送、推送标签或发布镜像。查询准备阶段，编码分支 URL 曾被连接器参数校验拒绝，改用只读 Git 引用端点后成功；受限环境中的一次端口查询没有取得监听信息，经正常审批只读补查确认代理正在监听。没有重复推送。

推送后的实时查询确认，本地 HEAD、远端 `day4/github-api` 与 CI 的 `head_sha` 均为上述完整 SHA。匹配运行是 [Backend CI #21](https://github.com/tiezhi7/RepoPilot/actions/runs/45591150510)：Run ID `45591150510`，attempt `1`，事件 `push`，工作流 `.github/workflows/backend-ci.yml`，最终为 `completed / success`；Backend checks、Docker checks 的全部步骤均成功，没有重新运行 CI。

Backend checks 的实际日志结果如下：

| 项目 | CI #21 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5、CPython 3.12.16 x64 |
| 虚拟环境 | 独立 `backend/.venv`，pip 26.1.2 来自该环境 |
| 开发依赖 | 从官方 PyPI 严格安装 Linux 开发锁 39 包，启用哈希校验与仅 wheel 限制 |
| pip check | No broken requirements found |
| Ruff | All checks passed |
| 格式检查 | 29 files already formatted |
| mypy app | 6 个源文件通过 |
| pytest | **2571 passed in 18.35s**，未报告警告或跳过项 |
| app 行覆盖率 | **896/897，约 99.89%**；终端整数列为 99%，仅 `app/github_client.py:328` 未覆盖 |
| 规则模块行覆盖率 | **32/32，100%** |

x64 依据 Python 安装目标和实际 `x86_64` wheel 核实，日志没有单独运行 `uname -m`。覆盖率只测量行覆盖率，没有分支覆盖率或最低门槛；上述数字不证明全部输入组合或安全边界。

Docker checks 的 runner 同为 Ubuntu 24.04.5，Docker CLI/Engine **28.0.4**、buildx **0.39.0**、宿主机 Python **3.12.16**。镜像构建成功，日志没有 `CACHED` 标记，venv 创建、严格运行锁安装和源码复制均实际执行；不据此断言所有环节绝无缓存。运行依赖安装 23 包，构建中的 pip check 通过。Build IID 与 image inspect 的实际 ID 一致：

`sha256:4288aebfd46a0913e275a713c5d6d2b0efc2002cfd46b0ae942b439454ab74ce`

按该 ID 启动的容器通过归属与配置核对，保留默认 CMD/Entrypoint、用户 `10001:10001`、工作目录 `/app`，无挂载，唯一动态映射为 `127.0.0.1:32768 → 8000/tcp`。容器 ID 为 `b8866f4bb918a0217a8a2885e48e95506dfb04b036efbf75d06375eef0d6e95e`。

十四项真实 HTTP 全部通过，包含八路由 OpenAPI；九项返回 200，空 code 及四类非法 PR 输入共五项返回 422。可变默认参数样例返回一个 `PY_MUTABLE_DEFAULT`、warning、第 2 行；没有失败的就绪探测。这里使用的是 runner 宿主机经端口访问容器内 Uvicorn，不是 TestClient 或 MockTransport，也没有执行有效上游 GitHub 查询。

清理步骤实际执行并成功：`docker stop` 没有进入失败分支，其数值退出码未单独打印。容器自身为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`，日志包含 `Application shutdown complete` 与 `Finished server process`；普通删除及删除后的残留检查通过，没有强制删除。本次没有单独查询容器内完整 Python 版本或系统信息，也没有重新执行 Day 9 本地退出码 23 和 HTTP 500 两个独立反例。

该推送批次结束时，42 个项目文件的清单、大小和 SHA-256、5393 项忽略文件清单均未变；分支和本地 HEAD 未变，工作区干净、暂存区为空，两项 Git 空白检查均退出 0。完整推送输出、CI 元数据、两个 job 日志及独立读回的前后快照保存在 `%TEMP%/RepoPilot-Day14-Push-b9t3p6gw`。这些是此前推送批次的核对结果，本次 README 同步发生在其后。

**范围：** CI #21 证明该功能提交的 Ubuntu 开发环境和 Docker 自动化检查通过，不代表 Ubuntu 原生纯运行环境、有效 PR 业务经监听/容器端口的实网、镜像发布、其他机器访问限制或生产部署通过。本次 README 是后续独立修改，尚未提交；CI #21 不自动成为后续文档提交的 CI 结果。

### Day 15 本地实现与验收记录（提交前版本，历史）

以下保留上次 README 同步时整理的本地记录，**该次文档批次没有重新运行测试、安装、构建、HTTP 或查询远程**。当时版本为 HEAD `874fabd6e06feb4762e7d7bbc23623f4ecb5b96d` 加七项未提交改动，该旧 HEAD 本身不含 Day 15 功能；新增规则测试后共 43 个项目文件，当时 README 是第八项改动，尚未提交或推送，对应远程 CI 未验证。此后完成的提交、推送及 CI #23 另节记录，不追溯改写本地验收结果。

**规则与集成实现：** 追加严格枚举和 `PY_BROAD_EXCEPT_PASS` 节点规则，保留旧四个节点规则及一次 AST 遍历。37 项新规则测试与旧规则/审查器回归共 91 项通过；源码 API 定向回归为 43 项。随后补充 API、批量响应关闭断言和十五项冒烟；源码 API 50、批量 API 92、模拟服务 84 项，合计 **226 passed in 38.24s**。批量新用例在三次审查前均确认已有四个下载响应且全部关闭，三份源码各审查一次，依赖覆盖结束后恢复。没有修改路由、审查器、客户端、依赖、Docker 配置或 CI。

失败记录分别保留：旧实现未返回新问题时，预期失败用例为 1 failed、29 deselected；旧十四项脚本不能满足新增场景时，预期失败为 1 failed、82 deselected。规则批的一次源码 API 运行约 60 秒无输出后被终止并等待退出，原因未确定；验收器记录的 `124` 是超时标记，不是 pytest 自然退出码，外层工具退出 1。经正常审批单独运行后 **43 passed in 1.16s**。规则批格式检查首次退出 1，仅手动调整测试排版，AST 比较一致后四文件格式检查通过；集成批的 Ruff 与四文件格式检查首次通过。上述经过不追溯改写为首次全部成功。

**锁定开发环境：** Windows 复用已验证的 Day 12 venv，并非新安装；Debian 使用新容器和新 venv，从 40 个已缓存 wheel 严格离线安装。缓存的大小、真实哈希及包元数据重新核对，历史来源为官方 PyPI；本次未重新下载。容器从创建起 `--network none`，只有回环接口，项目和 wheel 目录只读，日志目录可写，未发布端口。pip 引导安装与 39 包开发锁安装分别记录，使用 `--no-index --find-links /wheels --require-hashes --only-binary=:all:`，没有源码构建或 pip-tools。

| 验收项 | Windows AMD64 | Debian 12 / Linux x86_64 |
| --- | --- | --- |
| 解释器 | CPython 3.14.6，复用隔离 venv | CPython 3.12.16，新 venv `/tmp/repopilot-day15-dev`，glibc 2.36 |
| 包集合 | 39 个开发锁包版本一致，锁外只有 pip 26.1.2，前后包集合未变 | 39 个开发锁包实际离线安装、版本和哈希一致，锁外只有 pip 26.1.2，包含 uvloop 0.23.0 |
| `pip check` | 退出 0，无损坏依赖 | 退出 0，无损坏依赖 |
| Ruff / 格式 / mypy | 均退出 0，30 files already formatted，6 个源文件通过 | 均退出 0，30 files already formatted，6 个源文件通过 |
| 全量 pytest | **2631 passed in 42.64s** | **2631 passed in 59.20s** |
| app 行覆盖率 | **874/875，约 99.8857%** | **900/901，约 99.8890%** |
| 唯一未覆盖行 | `app/github_client.py:328` | `app/github_client.py:328` |
| rules.py 行覆盖率 | 36/36，100% | 36/36，100% |

两平台的五项检查均各执行一次并通过，pytest 没有失败、错误、跳过或警告；新规则 37、源码 API 50、批量 API 92、模拟冒烟 84 项均参与执行。未启用分支覆盖率或最低门槛，不把约 99.89% 行覆盖率称为全部安全边界已证明，也不推测跨解释器语句数差异的原因。

Windows 的模拟服务测试通过各自 `finally` 中的线程退出及独占重新绑定端口断言，该批未另查最终系统端口表。Linux 另从 `/proc/net/tcp` 和 `tcp6` 确认记录的 84 个测试端口均无 LISTEN。Linux 容器通过正常 stop 停止，退出 0、耗时 0.297 秒；容器自身为 exited、ExitCode=0、OOMKilled=false，随后普通删除并确认无残留，基础镜像及缓存 wheel 保留且字节未变。两平台项目文件、5393 项忽略路径清单和空暂存区均保持不变。

Debian 使用已在本地的完整基础镜像摘要，无需拉取：
`python@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337`。容器完整 Python 版本为 `3.12.16 (main, Oct 28 2026, 02:01:35) [GCC 12.2.0]`；宿主机工具使用 Windows CPython 3.14.6，不与目标解释器混记。Windows 和 Linux 两批均未构建应用运行镜像、启动 Uvicorn 或访问 GitHub。

**运行镜像与十五项真实 HTTP：** Docker CLI/Engine 29.8.0、buildx 0.37.0，本次只构建一次，退出 0，耗时 93.719 秒。创建虚拟环境、工作目录、运行锁复制及依赖安装层命中缓存，应用源码复制层实际执行；不是全新运行依赖安装验收。Build IID 与 inspect 的完整镜像 ID 一致：
`sha256:7253355123972ede5e9bb04ba28784ef066c2d3ba306ac5d7ede17ad3e0fd4ae`，本地保留，未发布。

镜像核对为 Debian 12、Linux x86_64、glibc 2.36，完整 Python 版本同上；解释器与 `sys.prefix` 指向 `/opt/venv`，UID/GID 为 `10001:10001`，`app.main` 来自 `/app/app/main.py`。23 个运行锁包版本逐项一致，锁外只有 pip 26.1.2，没有开发专用包或 pip-tools；六个源码文件及运行锁的大小、字节哈希与主机快照一致。`pip check` 退出 0，无损坏依赖；保留 `/.cache/pip` 非当前用户所有或不可写、缓存自动禁用的警告，没有过滤或修改镜像消除它。内容检查使用 bridge 网络，并非断网检查。

容器保留默认 CMD/Entrypoint、用户、`/app` 工作目录；无挂载，唯一端口映射为 `127.0.0.1:50077 → 8000/tcp`。Windows CPython 3.14.6 直接运行仓库原版标准库脚本，完整 HTTP 冒烟仅一次，退出 0，耗时 0.519 秒，stderr 为空，没有失败的就绪探测。**十五项全部通过：十项 200、五项 422**，包括八路由 OpenAPI、第 2 行可变默认参数、第 3 行广泛捕获后仅 pass、源码不执行、空 code 及四种非法 PR 输入；没有加载 CDN、使用 TestClient/MockTransport 或执行有效 GitHub 查询。

`finally` 中正常 stop 退出 0，耗时 0.708 秒；容器为 Running=false、Status=exited、ExitCode=0、OOMKilled=false，两条关闭完成日志均存在，普通删除及无残留检查通过。Windows TCP 监听表另确认原端口 50077 无监听，没有把连接超时作为释放证据。镜像保留，仅处理本批容器。43 个项目文件的集合、大小、SHA-256 及忽略路径清单前后一致，分支、HEAD 和空暂存区未变，两项 Git 空白检查退出 0，既有 LF/CRLF 提示保留。

各批日志与快照保存在项目外 `%TEMP%` 下的 `RepoPilot-Day15-Rule-pvy1fv36`、`RepoPilot-Day15-Integration-q20ys488`、`RepoPilot-Day15-WindowsAcceptance-a4p0epb2`、`RepoPilot-Day15-LinuxAcceptance-bu2gi287`、`RepoPilot-Day15-RuntimeHTTP-lsn0297z` 目录；本批已读回核对。结论分别限于上述锁定环境和 Windows 经 Docker Desktop 访问本次镜像的本机链路；不代表 Ubuntu CI、有效 PR 经监听或容器端口访问、镜像发布、其他机器访问或生产部署已验收。

### Day 15 提交、推送与远程 CI 验收记录（历史，绑定指定提交）

Day 15 已创建普通本地提交 `19c428b804f73a3e834a310e9174c55c6ae517db`，信息为 `feat: flag broad exception handlers that only pass`，直接父提交为 `874fabd6e06feb4762e7d7bbc23623f4ecb5b96d`。提交恰好包含八个指定文件，新增 602 行、删除 26 行；八个提交 blob 与暂存快照一致，43 个工作树文件的内容未变。

随后通过 Windows 当时启用且监听已核实的回环代理完成一次限定分支的普通推送，退出码 0；代理仅对该 Git 子进程临时生效，未修改持久配置，未强制推送或推送 Docker 镜像。准备阶段一次连接器分支 URL 参数被拒绝，改用支持的 Git 引用只读接口后取得 SHA；受限环境一次 CIM 端口读取失败，经正常审批完成同一查询。没有重复推送或重跑 CI。

推送后实时查询确认，远端 `day4/github-api`、本地 HEAD 和 CI 的 `head_sha` 均为上述完整 SHA。对应 [Backend CI #23](https://github.com/tiezhi7/RepoPilot/actions/runs/45797406025)：Run ID `45797406025`，attempt `1`，事件 `push`，工作流 `.github/workflows/backend-ci.yml`，最终为 `completed / success`；Backend checks、Docker checks 的全部步骤均成功。以下依据当时读取并保存的实际日志，本批没有再次查询或执行。

Backend checks 的结果：

| 项目 | CI #23 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64 |
| 虚拟环境 | 独立 `backend/.venv`，pip 26.1.2 来自该环境 |
| 依赖安装 | 从官方 PyPI 严格安装 Linux 开发锁 39 包，启用 `--require-hashes --only-binary=:all:` |
| `pip check` | `No broken requirements found.` |
| Ruff | `All checks passed!` |
| 格式 | `30 files already formatted` |
| mypy | `Success: no issues found in 6 source files` |
| pytest | **2631 passed in 27.54s**，未报告测试警告或跳过项 |
| app 行覆盖率 | **901 条语句、1 条未覆盖，即 900/901、约 99.8890%**；终端显示 99%，唯一未覆盖行是 `app/github_client.py:328` |
| rules.py 行覆盖率 | 36 条语句、0 条未覆盖、100% |

未收集分支覆盖率，也没有最低覆盖率门槛；约 99.89% 不能写成 100%，也不证明所有安全边界均已验证。Windows 874/875、Debian 本地 900/901 和本次 Ubuntu 900/901 分别保留各自环境记录。

Docker checks 的 runner 同为 Ubuntu 24.04.5，Docker CLI/Engine **28.0.4**、buildx **0.39.0**、宿主机 Python **3.12.16**。构建成功，日志未见 `CACHED` 标记，创建虚拟环境、严格安装运行锁 23 包及复制源码均实际执行；不据此断言所有环节绝无缓存。构建中的 `pip check` 通过。Build IID 与实际本地镜像 ID 一致：
`sha256:1b1bbb71b100e2b6df3f3aefda73c0bdbf5dbcf84b8f6e92ace1faae8802720f`。

按该 ID 启动的容器通过归属与配置核对，保留默认 CMD/Entrypoint、用户 `10001:10001`、工作目录 `/app`，无挂载，唯一动态映射为 `127.0.0.1:32768 → 8000/tcp`。宿主机运行对应提交的原版标准库脚本，**十五项真实 HTTP 全部通过：十项 200、五项 422**；包含八路由 OpenAPI、第 2 行可变默认参数、第 3 行广泛捕获后仅 pass、源码不执行、空 code 和四种非法 PR 输入。本次没有失败的就绪探测，没有加载 CDN 或执行有效上游 GitHub 查询。

清理步骤实际成功：`docker stop` 未进入失败分支，其数值退出码未单独打印；容器自身为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。日志包含 `Application shutdown complete` 和 `Finished server process`，随后普通删除并通过残留检查。该远程 job 没有重新执行历史退出码 23、HTTP 500 独立反例，也没有单独查询容器内完整 Python 版本或系统信息。

收尾核对确认，43 个项目文件的集合、大小及 SHA-256 全部未变，5393 项忽略路径清单未变；分支和本地 HEAD 保持原样，工作区干净、暂存区为空，两项 Git 空白检查退出 0。日志、实时查询结果及前后快照保存在项目外 `%TEMP%/RepoPilot-Day15-Push-01ybtsyd`；本批已读回并核对保存日志的哈希，未重新执行验收。

**范围：** CI #23 证明该功能提交的 Ubuntu 开发环境与 Docker 自动化检查通过，不代表 Ubuntu 原生纯运行环境、有效 PR 业务经监听/容器端口的实网、镜像发布、其他机器访问限制或生产部署通过。此前本地超时、预期失败、格式调整和 pip 缓存警告仍保留；本次 README 是后续独立修改，尚未提交，CI #23 不自动成为后续文档提交的 CI 结果。

### Day 16 本地实现与验收记录（提交前版本）

验收对象是分支 `day4/github-api` 的 HEAD `f6d0d2da95d0f813b48283f96d01e7a5d2f0be17` 加当时七项工作区改动，共 44 个项目文件。文档依据已保存的日志和快照同步。当时尚未推送 Day 16 功能，后续 CI #25 的验收结果在下一节单独记录。

- 第一批新增规则、严格枚举及 77 项规则用例。新用例先复现旧实现的漏报，随后四份规则回归共通过 168 项，现有源码 API 通过 50 项。Ruff、格式和 mypy 通过。
- 第二批扩充集成测试和冒烟脚本。旧十五项脚本无法通过要求十六项的新用例，符合预期。源码 API 62 项、批量 API 93 项和模拟服务 99 项，合计 **254 passed in 49.40s**。四个文件通过 Ruff、格式及 Python 3.12 语法检查，冒烟脚本的帮助输出显示十六项。
- 第一批定向检查、第二批预期失败验证和 Windows 全量验收各遇到一次启动前的审批超时。各次均通过同一路径重试后完成。Windows 全量验收中的五项检查各实际执行一次。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用已有虚拟环境 | CPython 3.12.16，断网容器内创建新虚拟环境 |
| 依赖 | 39 个开发包版本与锁一致，另有 pip 26.1.2 | 从 40 个已核验的缓存 wheel 安装 39 个锁定依赖和 pip 26.1.2 |
| `pip check` | 通过 | 通过 |
| Ruff、格式、mypy | 通过，31 个文件格式合规，6 个源文件类型检查通过 | 通过，31 个文件格式合规，6 个源文件类型检查通过 |
| 全量 pytest | **2736 passed in 56.32s** | **2736 passed in 60.75s** |
| app 行覆盖率 | **887/888，约 99.89%** | **913/914，约 99.89%** |
| `rules.py` 行覆盖率 | 49/49 | 49/49 |

两平台测试均无失败、跳过或警告。唯一未覆盖行是 `app/github_client.py:328`。本次统计行覆盖率。99 项模拟服务测试逐项验证线程退出和端口重新绑定。Debian 容器在测试结束时另核对了 98 个不同端口，均无监听。Windows 的端口验证来自各测试的重新绑定断言。

Debian 使用与 Dockerfile 相同的固定基础镜像摘要，网络从启动起为 `none`。仓库及 wheel 缓存只读挂载。所有安装均经 SHA-256 和版本核对，缓存里的历史 `.part` 文件留在原处。容器正常停止，退出码 0，普通删除后确认无残留。

运行镜像使用 Docker CLI/Engine 29.8.0 和 buildx 0.37.0，构建一次成功，用时 **92.77 秒**。虚拟环境、工作目录、锁文件复制和依赖安装命中缓存，源码复制实际执行。镜像 ID 为 `sha256:679bc14987f742ca7bae3852924e6757c9ce6779dc618ca5c8fdf2de9d6e8ef0`，保留在本地。镜像内六个源码文件和运行锁的 SHA-256 均与宿主机一致。23 个运行依赖和 pip 26.1.2 通过逐包版本核对。`pip check` 退出 0，并报告 `/.cache/pip` 不可写，已自动禁用缓存。

容器使用默认启动配置、用户 `10001:10001` 和工作目录 `/app`。宿主机通过 `127.0.0.1:53853` 完成一轮真实 HTTP 冒烟，耗时 **0.621 秒**，**11 项返回 200，5 项返回 422**。新增样例返回一条 `PY_LITERAL_IDENTITY` warning，行号为 2。PR 场景均为非法输入验证。本次容器正常退出，退出码 0，关闭日志、普通删除、残留和端口释放检查均通过。

全量检查及容器验收前后的 44 个项目文件清单、大小和 SHA-256 一致。日志及快照保存在项目外 `%TEMP%` 下的 `RepoPilot-Day16-Rule-g0rvnjnc`、`RepoPilot-Day16-Integration-kbh_10zm`、`RepoPilot-Day16-WindowsAcceptance-w_cb8s7m`、`RepoPilot-Day16-LinuxAcceptance-cs31nf1e` 和 `RepoPilot-Day16-RuntimeHTTP-8ipcvm8b`。

### Day 16 提交、推送与远程 CI 验收记录（绑定指定提交）

Day 16 的功能提交为 `68cc0f72f1686f88ef184f6803b7ce66edd987ee`，提交信息为 `feat: flag identity comparisons with Python literals`，直接父提交为 `f6d0d2da95d0f813b48283f96d01e7a5d2f0be17`。提交包含审查过的八个文件，新增 670 行、删除 26 行，提交内容与暂存快照一致。

一次普通推送成功，Git 退出码为 0。使用当时已启用并确认可连接的 Windows 本机代理，仅通过命令行参数对本次 Git 进程生效。推送后只读查询确认，本地 HEAD、远端 `day4/github-api` 和 CI 的 `head_sha` 均为上述完整 SHA。

[Backend CI #25](https://github.com/tiezhi7/RepoPilot/actions/runs/46056613917) 的 Run ID 为 `46056613917`，attempt 为 `1`，由 `push` 触发。工作流为 `.github/workflows/backend-ci.yml`，最终状态为 `completed / success`，Backend checks 和 Docker checks 的全部步骤均成功。以下结果来自推送批次保存的实际日志。

| Backend checks | CI #25 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS，CPython 3.12.16 x64 |
| 依赖 | 独立 `backend/.venv`，pip 26.1.2，从官方 PyPI 按 Linux 开发锁安装 39 个包，启用 `--require-hashes --only-binary=:all:` |
| `pip check` | `No broken requirements found.` |
| Ruff、格式、mypy | 代码检查通过，31 个文件格式合规，6 个源文件类型检查通过 |
| pytest | **2736 passed in 22.43s**，未报告测试警告或跳过项 |
| app 行覆盖率 | **913/914，约 99.89%**。终端显示 99%，唯一未覆盖行是 `app/github_client.py:328` |
| `rules.py` 行覆盖率 | 49/49 |

本次统计的是行覆盖率。Windows 的 887/888、Debian 的 913/914 与本次 Ubuntu 的 913/914 分别对应各自验收环境。

Docker checks 使用 Ubuntu 24.04.5、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。镜像构建时实际创建了虚拟环境，按 Linux 运行锁严格安装 23 个依赖并复制应用源码，构建中的 `pip check` 通过。Build IID 和实际镜像 ID 均为 `sha256:fd3747644e41dc7358347821d05300aadf884fd57b5222b57a96af39d3df8f10`。

容器归属和配置核对通过，动态端口映射为 `127.0.0.1:32768 → 8000/tcp`。第一次就绪探测因连接重置失败，第二次返回 200。随后 **十六项真实 HTTP 检查全部通过，十一项返回 200，五项返回 422**。其中字面量身份比较样例在第 2 行报告一条 `PY_LITERAL_IDENTITY` warning，四个 PR 请求校验非法输入。

清理日志显示容器已退出，状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。`docker stop` 未进入失败分支，日志未单独打印该命令的退出码。应用完成关闭，容器普通删除，残留检查通过。

推送批次前后，44 个项目文件的清单、大小和 SHA-256 一致，工作区干净且暂存区为空。本次 CI 覆盖该功能提交的 Ubuntu 开发环境、镜像构建和容器回环 HTTP。有效 PR 经监听或容器访问、镜像发布、其他机器访问和生产部署仍各自待验收。

### Day 17 本地实现与验收记录（提交前版本）

验收对象是分支 `day4/github-api` 的 HEAD `f2840d44da9287d3b79e6b162844aa0880e77031` 加当时七项工作区改动，共 45 个项目文件。下列结果来自保存的日志和快照。当时尚未推送 Day 17 功能，后续 CI #27 的结果见下一节。

- 第一批新增规则、模型编号及源码 API 测试。首次受限环境的 TestClient 测试停滞后中止，经正常审批重跑，旧实现得到 12 项预期失败、11 项通过。实现后定向回归 **252 passed in 1.27s**。mypy 首次使用 `NUL` 作缓存路径时出现内部错误，改用项目外临时缓存后通过。
- 第二批增加 PR 批量审查用例和第十七项冒烟。旧脚本的三个用例按预期失败。源码 API 63 项、PR 批量 API 94 项及模拟服务 109 项合计 **266 passed in 67.58s**。格式检查曾发现新增测试的排版问题，调整后 AST 一致。最终脚本帮助、Python 3.12 语法检查、Ruff 与格式检查通过。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 核对 39 个开发包及 pip 26.1.2 | 从 40 个已核验的缓存 wheel 安装 39 个开发包及 pip 26.1.2 |
| `pip check`、Ruff、格式、mypy | 全部通过，32 个文件格式合规，6 个源文件通过类型检查 | 全部通过，32 个文件格式合规，6 个源文件通过类型检查 |
| 全量 pytest | **2769 passed in 94.56s** | **2769 passed in 101.07s** |
| app 行覆盖率 | **900/901，约 99.89%** | **926/927，约 99.89%** |
| `rules.py` 行覆盖率 | 62/62 | 62/62 |

两平台均无失败、跳过或测试警告。唯一未覆盖行是 `app/github_client.py:328`。此次统计行覆盖率。两个环境均执行全部 109 项模拟服务测试。Debian 容器另核对了 107 个不同端口，均无监听。

Debian 使用与 Dockerfile 相同的固定基础镜像，自启动起无外部网络，项目和缓存以只读方式挂载。40 个 wheel 均校验了 SHA-256，19 个历史 `.part` 文件保留在原处。验收容器退出码为 0，普通删除后无残留。

运行镜像使用 Docker CLI/Engine 29.8.0 和 buildx 0.37.0。首次审批超时，构建命令未启动。经同一审批流程重试后实际构建一次，耗时 **98.205 秒**。虚拟环境、工作目录、锁文件复制和依赖安装命中缓存，应用源码复制实际执行。镜像保留在本地，ID 为 `sha256:eaf8c7df0f1ac1bfc8376273213aec3da73d8d0efdd8b3043a15c98ee6eb577a`。镜像内 23 个运行依赖、pip 26.1.2、六个源码文件和运行锁均通过核对。`pip check` 通过，同时报告 `/.cache/pip` 不可写，缓存已自动禁用。

运行容器保留默认启动配置，用户为 `10001:10001`，工作目录为 `/app`。宿主机通过 `127.0.0.1:56729` 运行一轮冒烟，耗时 **0.977 秒**，首次就绪探测成功。**17 项真实 HTTP 检查全部通过，12 项返回 200，5 项返回 422**。重复字符串键样例报告一条 warning，行号为 3。PR 场景只验证非法输入。容器正常退出，退出码为 0，关闭日志、普通删除、残留和宿主机端口检查均通过。

上述三次验收前后，45 个项目文件的集合、大小和 SHA-256 一致。日志与快照保存在项目外 `%TEMP%` 下的 `RepoPilot-Day17-WindowsAcceptance-8953a45c9fa34f658b7af9b1c51596fc`、`RepoPilot-Day17-LinuxAcceptance-9aee8e3cfda24735b19d1fc3c8db3d90` 和 `RepoPilot-Day17-RuntimeHTTP-e291e0046e754549a90cc8f06f26746f`。本次 README 同步使用这三份已有记录。

### Day 17 提交、推送与远程 CI 验收记录（绑定指定提交）

Day 17 的功能提交为 `d5302c8ec45509dc1c3bec9e7518cf4b45957450`，提交信息为 `feat: flag duplicate dictionary string keys`，直接父提交为 `f2840d44da9287d3b79e6b162844aa0880e77031`。提交含复核过的八个文件，新增 398 行、删除 22 行，提交内容与暂存内容逐项一致。

首次使用本机代理推送时，Git 在 Schannel TLS 握手阶段退出 128。随后确认远端仍是父提交，同路径重试也在只读预检阶段退出 128，未执行推送。用 Git 的 OpenSSL 后端完成只读对照后，普通推送成功，退出码为 0。本机代理和 OpenSSL 仅通过命令行参数对相应 Git 进程生效，证书校验保持开启。上述对照确认了可用路径，握手失败的根因仍未确定。

推送后确认，远端 `day4/github-api` 与本地 HEAD 均为上述完整 SHA。[Backend CI #27](https://github.com/tiezhi7/RepoPilot/actions/runs/46165012939) 的 `head_sha` 相同。该运行的 Run ID 为 `46165012939`，attempt 为 `1`，由 `push` 触发，工作流为 `.github/workflows/backend-ci.yml`。最终状态为 `completed / success`，Backend checks 和 Docker checks 的全部步骤均成功。下列结果来自推送批次读取的实际日志。

| Backend checks | CI #27 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS，CPython 3.12.16 x64 |
| 依赖 | 独立 `backend/.venv`，pip 26.1.2，从官方 PyPI 按 Linux 开发锁安装 39 个包，启用 `--require-hashes --only-binary=:all:` |
| `pip check` | `No broken requirements found.` |
| Ruff、格式、mypy | 全部通过，32 个文件格式合规，6 个源文件通过类型检查 |
| pytest | **2769 passed in 21.54s**，未报告测试警告或跳过项 |
| app 行覆盖率 | **926/927，约 99.89%**。终端显示 99%，唯一未覆盖行是 `app/github_client.py:328` |
| `rules.py` 行覆盖率 | 62/62 |

Windows 的 900/901、Debian 的 926/927 与本次 Ubuntu 的 926/927 均为相应环境的行覆盖率。

Docker checks 使用 Ubuntu 24.04.5、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 CPython 3.12.16。构建时实际创建虚拟环境、按 Linux 运行锁安装 23 个依赖并复制应用源码，构建中的 `pip check` 通过。Build IID 与实际镜像 ID 均为 `sha256:33c130c4be1fe6b6ec4d63cb39b65f5908600e51f5d6bc05c1cd9202a42f8d6a`。

容器归属与配置核对通过，动态端口映射为 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测成功。**17 项真实 HTTP 检查全部通过，12 项返回 200，5 项返回 422**。重复字符串键样例返回一条 warning，行号为 3。四个 PR 请求只验证非法输入。

清理步骤通过。容器状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。`docker stop` 未进入失败分支，日志未单独打印命令退出码。应用关闭日志完整，容器普通删除后通过残留检查。

推送批次前后，45 个项目文件的清单、大小与 SHA-256 一致，工作区干净、暂存区为空。CI #27 的验收范围是该功能提交的 Ubuntu 开发环境、镜像构建与容器回环 HTTP。有效 PR 经监听或容器访问、镜像发布和部署仍待各自验收。

### Day 18 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `1c1aa33186da7a857cbead74c7c676e09b11f4ff` 加七项工作区改动，共 46 个项目文件。第一批增加 `PY_FINALLY_RETURN`、模型编号和定向测试。加入实现前，新规则用例按预期有 7 项失败。第二批接入批量 API 回归和第十八项冒烟，四份定向测试合计 **286 passed in 86.74s**。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包与锁文件一致，pip 26.1.2 | 从本地 wheel 缓存按哈希安装 39 个锁定开发包，pip 26.1.2 |
| `pip check`、Ruff、格式检查、mypy | 全部通过，33 个文件格式合规，6 个源文件通过类型检查 | 全部通过，33 个文件格式合规，6 个源文件通过类型检查 |
| 全量 pytest | **2789 passed in 62.64s** | **2789 passed in 60.42s** |
| app 行覆盖率 | **905/906，约 99.89%** | **931/932，约 99.89%** |
| `rules.py` 行覆盖率 | 67/67 | 67/67 |

两平台均无失败、跳过或测试警告。两边唯一未覆盖行均为 `app/github_client.py:328`。本次统计的是行覆盖率。Debian 的开发验收容器仅有回环网络接口，项目和 wheel 缓存均为只读挂载。容器退出码为 0，退出后确认无残留。

运行镜像使用 Docker CLI/Engine 29.8.0 与 buildx 0.37.0，实际构建一次，耗时 **104.696 秒**。工作目录、虚拟环境、运行锁复制和依赖安装命中缓存，源码复制实际执行。本地保留的镜像 ID 为 `sha256:97a73eb34bd58ec78af5b8864f6a193ae771cd43afde7042f072f69c5b41a9fb`。

镜像内运行环境为 Debian 12、x86_64、CPython 3.12.16，解释器在 `/opt/venv`，用户和组均为 `10001`。23 个运行包与锁文件一致，另有 pip 26.1.2。六个源码文件和运行锁的 SHA-256 与宿主机一致。`pip check` 通过，日志保留了 `/.cache/pip` 不可写、缓存自动禁用的提示。

容器使用默认启动配置、bridge 网络且无挂载。Windows 宿主机通过 `127.0.0.1:55141 → 8000/tcp` 运行一次冒烟，首次就绪探测成功，脚本耗时 **1.578 秒**。**18 项真实 HTTP 全部通过，13 项返回 200，5 项返回 422。** `finally` 样例在第 5 行报告恰好一条 `PY_FINALLY_RETURN` warning。PR 场景覆盖非法输入。`docker stop -t 10` 退出 0，耗时 **1.238 秒**，容器自身退出码为 0。关闭日志完整，容器普通删除后无残留，Windows TCP 监听表确认端口已释放。

两平台全量检查和运行镜像验收前后，46 个项目文件的集合、大小及 SHA-256 一致。记录位于项目外 `%TEMP%` 下的 `RepoPilot-Day18-WindowsAcceptance-da4dc71e28f44d949d62f22d5e6d5117`、`RepoPilot-Day18-LinuxAcceptance-31f41dd5de3040b8bba8a1d97eb27aeb` 和 `RepoPilot-Day18-RuntimeHTTP-66myf2fd`。验收时 Day 18 功能尚未提交。后续推送及远程 CI 结果见下节。

### Day 18 提交、推送与远程 CI 验收记录（绑定指定提交）

Day 18 的功能提交为 `e3ddd4dc51e1bf1913c7c23abcfda1ec4726d613`，提交信息为 `feat: flag direct returns in finally blocks`，直接父提交为 `1c1aa33186da7a857cbead74c7c676e09b11f4ff`。提交含通过审查的八个文件，新增 387 行、删除 23 行。

使用 Windows 已启用的本机代理核对了远端父提交，随后一次普通推送成功，退出码为 0。代理只对本次 Git 命令生效。远端 `day4/github-api` 和 CI 的 `head_sha` 均为上述完整 SHA。此次运行为 `.github/workflows/backend-ci.yml` 的 Run ID `46692545716`，由 `push` 触发，attempt 为 `1`，最终状态为 `completed / success`，两个 job 的全部步骤均成功。[Backend CI #29](https://github.com/tiezhi7/RepoPilot/actions/runs/46692545716)

| Backend checks | CI #29 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS，CPython 3.12.16 x64，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从官方 PyPI 安装 Linux 开发锁的 39 个包，启用 `--require-hashes --only-binary=:all:` |
| `pip check` | `No broken requirements found.` |
| Ruff 与格式检查 | `All checks passed!`，33 个文件格式合规 |
| mypy | 6 个源文件通过 |
| pytest | **2789 passed in 32.86s**，未报告失败、跳过或测试警告 |
| app 行覆盖率 | **931/932，约 99.89%**，唯一未覆盖行为 `app/github_client.py:328`，`rules.py` 为 67/67 |

Docker checks 在 Ubuntu 24.04.5 LTS 上使用 Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。构建日志显示虚拟环境创建、严格运行锁安装和源码复制均实际执行，构建中的 `pip check` 通过。Build IID 与实际镜像 ID 相同，均为 `sha256:88e4c39c6f4aa153c7e23b51c77a95fe9fd7c9464b413f42017bef272ba39f02`。

工作流按该镜像 ID 启动容器，核对归属、默认启动配置、用户 `10001:10001`、工作目录 `/app`、无挂载和唯一动态映射 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测连接重置，第二次返回 200。**十八项真实 HTTP 检查全部通过，13 项返回 200，5 项返回 422。** `finally` 样例在第 5 行报告恰好一条 `PY_FINALLY_RETURN` warning。四个 PR 场景验证非法输入。

清理步骤通过。容器状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。`docker stop` 未进入失败分支，日志未单独打印该命令的退出码。应用关闭日志完整，普通删除和残留检查通过。

日志读取曾遇到连接器传输错误及匿名 HTTP 403，随后通过连接器取得两个 job 的完整日志。推送批次前后，46 个项目文件的清单、大小及 SHA-256 一致，工作区干净、暂存区为空。CI #29 的结果对应上述功能提交的 Ubuntu 开发环境、镜像构建和容器回环 HTTP。有效 PR 实网、镜像发布与部署各自验收。

### Day 19 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `070ae873bee9d3a56049c052ecf2f160dc61a839` 加七项工作区改动，共 47 个项目文件。第一批增加 `PY_FINALLY_LOOP_CONTROL`、模型编号和测试。实现前新规则用例按预期有 7 项失败，实现后规则和审查器测试通过 33 项，源码及 PR 批量 API 回归通过 160 项。第二批新增 PR 批量专项和第十九项冒烟，旧脚本在 7 项新断言上按预期失败，更新后五份定向回归 **303 passed in 62.75s**。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包与锁文件一致，pip 26.1.2 | 从本地 wheel 缓存按哈希安装 39 个锁定开发包，pip 26.1.2 |
| `pip check`、Ruff、格式检查、mypy | 全部通过，34 个文件格式合规，6 个源文件通过类型检查 | 全部通过，34 个文件格式合规，6 个源文件通过类型检查 |
| 全量 pytest | **2806 passed in 61.75s** | **2806 passed in 48.01s** |
| app 行覆盖率 | **910/911，约 99.89%** | **936/937，约 99.89%** |
| `rules.py` 行覆盖率 | 72/72 | 72/72 |

两边均未报告失败、跳过或测试警告。唯一未覆盖行仍是 `app/github_client.py:328`，报告仅统计行覆盖率。首次 Debian 检查发现 Docker Desktop 未运行，未创建容器。引擎启动后，临时容器以只读方式挂载项目和 wheel 缓存，仅有回环网络接口。全量检查完成后容器退出码为 0，确认无残留。

运行镜像使用 Docker CLI/Engine 29.8.0 与 buildx 0.37.0，构建一次，耗时 **87.41 秒**。工作目录、虚拟环境、运行锁复制和依赖安装命中缓存，源码复制实际执行。本机保留的镜像 ID 为 `sha256:f3f653d45c7f8ebb4a2b1acd4c58a14662f378045e63d78406662992647943e8`。

镜像内为 Debian 12、x86_64、CPython 3.12.16，解释器在 `/opt/venv`，用户和组均为 `10001`。23 个运行包与锁文件一致，另有 pip 26.1.2。六个源码文件和运行锁的 SHA-256 与宿主机一致。`pip check` 通过，保留 `/.cache/pip` 不可写、缓存自动禁用的提示。

容器使用默认启动配置、bridge 网络且无挂载。宿主机经 `127.0.0.1:55321 → 8000/tcp` 运行一次冒烟，首次就绪探测成功，脚本耗时 **0.645 秒**。**十九项真实 HTTP 全部通过，14 项返回 200，5 项返回 422。** 新场景在直接 `continue` 的第 5 行报告一条 `PY_FINALLY_LOOP_CONTROL` warning。四个 PR 场景验证非法输入。`docker stop -t 10` 退出 0，耗时 **0.694 秒**。容器自身退出码为 0，关闭日志完整。普通删除后无残留，Windows TCP 监听表确认端口已释放。

两平台全量检查和运行镜像验收前后，47 个项目文件的集合、大小和 SHA-256 一致。记录位于项目外 `%TEMP%` 下的 `RepoPilot-Day19-WindowsAcceptance-0382eabae0104758a5e3741ab0541360`、`RepoPilot-Day19-LinuxAcceptance-50e2b57e61f146e7a5315b4f94173dc4` 和 `RepoPilot-Day19-RuntimeHTTP-o6wu3wus`。验收时 Day 19 功能尚未提交。后续推送及远程 CI 结果见下节。

### Day 19 提交、推送与远程 CI 验收记录（绑定指定提交）

Day 19 的功能提交为 `3fc980bc4895110329df15f24f68db5c3e7352ef`，提交信息为 `feat: flag direct loop control in finally blocks`，直接父提交为 `070ae873bee9d3a56049c052ecf2f160dc61a839`。提交含通过复核的八个文件，新增 348 行、删除 30 行。

使用 Windows 已启用的本机代理核对远端父提交，随后一次普通推送成功，退出码为 0。代理只对本次 Git 命令生效。远端 `day4/github-api` 和 CI 的 `head_sha` 均为上述完整 SHA。工作流 `.github/workflows/backend-ci.yml` 由 `push` 触发，Run ID 为 `47169104711`，第 1 次尝试的最终状态为 `completed / success`，两个 job 的全部步骤成功。[Backend CI #31](https://github.com/tiezhi7/RepoPilot/actions/runs/47169104711)

| Backend checks | CI #31 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS，CPython 3.12.16 x64，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从官方 PyPI 安装 Linux 开发锁的 39 个包，启用 `--require-hashes --only-binary=:all:` |
| `pip check` | `No broken requirements found.` |
| Ruff 与格式检查 | `All checks passed!`，34 个文件格式合规 |
| mypy | 6 个源文件通过 |
| pytest | **2806 passed in 23.92s**，未报告失败、跳过或测试警告 |
| app 行覆盖率 | **936/937，约 99.89%**，唯一未覆盖行是 `app/github_client.py:328`，`rules.py` 为 72/72 |

Docker checks 在 Ubuntu 24.04.5 LTS 上使用 Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。构建日志显示虚拟环境创建、严格运行锁安装和源码复制均实际执行，构建中的 `pip check` 通过。Build IID 与本次镜像 ID 同为 `sha256:ff67064a853bbe8e82f6746642ddc4a4b5a1498adb4fe8ea9e5dfd6802c3cee2`。

工作流按镜像 ID 启动容器，核对归属、默认启动配置、用户 `10001:10001`、工作目录 `/app`、无挂载和唯一端口映射 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测返回 200。**十九项真实 HTTP 检查全部通过，14 项返回 200，5 项返回 422。** 直接 `continue` 的样例在第 5 行返回一条 `PY_FINALLY_LOOP_CONTROL` warning，四个 PR 场景验证非法输入。

清理步骤通过。容器状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。日志未单独打印 `docker stop` 命令的数值退出码。应用关闭日志完整，普通删除和残留检查均通过。

推送前后，47 个项目文件的清单、大小和 SHA-256 一致，工作区干净，暂存区为空。CI #31 验证该功能提交的 Ubuntu 开发环境、镜像构建与容器回环 HTTP。有效 PR 实网、镜像发布与部署各自验收。

### Day 20 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `1a5fbe8344296912af70be846762f52b6a827eb8` 加当时七项工作区改动，共 48 个文件。先增加规则、枚举和规则测试，再补充源码 API、PR 批量 API 及冒烟。规则实现前，新用例按预期有 7 项失败。实现后规则和审查器测试通过 58 项，源码和批量 API 回归通过 162 项。最后一次五份定向回归通过 334 项，耗时 55.36 秒。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，锁定开发环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包与锁文件一致，pip 26.1.2 | 从本地 wheel 按哈希安装 39 个锁定开发包，pip 26.1.2 |
| `pip check`、Ruff、格式检查、mypy | 全部通过，35 个文件格式合规，6 个源文件通过类型检查 | 全部通过，35 个文件格式合规，6 个源文件通过类型检查 |
| 全量 pytest | **2825 passed in 65.71s** | **2825 passed in 42.46s** |
| app 行覆盖率 | **914/915，约 99.89%** | **940/941，约 99.89%** |
| `rules.py` 行覆盖率 | 76/76 | 76/76 |

唯一未覆盖行是 `app/github_client.py:328`。报告统计行覆盖率。Debian 准备阶段遇到 PyPI 下载超时，最终取得官方源的完整 wheel 并逐项核对锁文件哈希。后续安装及检查在断网容器内运行，临时容器已清理。

运行镜像使用 Docker CLI/Engine 29.8.0、buildx 0.37.0，构建一次，耗时 **94.113 秒**。虚拟环境与依赖安装命中缓存，源码复制实际执行。构建 IID 与本地保留的镜像 ID 一致，为 `sha256:f9376a1cde756f92ab5b2e664bf88398c9b6f0bc77d002b9dc417d8ba66e3e37`。

容器内为 Debian 12、x86_64、glibc 2.36、CPython 3.12.16。服务以 `10001:10001` 在 `/app` 运行，`23` 个运行包与锁文件一致，另有 pip 26.1.2。六个应用文件及运行锁的 SHA-256 与主机一致。`pip check` 通过，保留因 `/.cache/pip` 不可写而禁用缓存的警告。

容器使用默认启动配置、bridge 网络且无挂载，仅发布 `127.0.0.1:65158 → 8000/tcp`。Windows CPython 3.14.6 运行原版脚本一次，耗时 **0.719 秒**，首次就绪探测成功。**二十项真实 HTTP 全部通过，15 项返回 200，5 项返回 422。** 异常类型样例的第 3 行返回一条 `PY_EXCEPT_BOOLEAN_OPERATOR` warning。四个 PR 场景验证非法输入。

`docker stop -t 10` 退出 0，耗时 **0.642 秒**。容器自身退出码为 0，关闭日志完整。普通删除后无残留，Windows TCP 监听表确认端口已释放。验收前后 48 个项目文件的清单、大小和 SHA-256 一致。记录保存在项目外的 `RepoPilot-Day20-RuntimeHTTP-g4k00fua`。验收时功能尚未提交。后续提交与远程 CI 结果见下节。

### Day 20 提交、推送与远程 CI 验收记录（绑定指定提交）

Day 20 的功能提交为 `034fa78bc083f9478cbcb24ca69d26a15f5cd435`，提交信息为 `feat: flag boolean operators in exception handlers`，直接父提交为 `1a5fbe8344296912af70be846762f52b6a827eb8`。提交包含八个复核过的文件，新增 314 行、删除 22 行。

用只读查询核对远端父提交后，一次普通推送成功，退出码为 0。Windows 本机代理仅对本次 Git 命令生效。远端 `day4/github-api` 和 CI 的 `head_sha` 均为上述完整 SHA。工作流 `.github/workflows/backend-ci.yml` 由 `push` 触发，Run ID 为 `47383001711`，第 1 次尝试以 `completed / success` 结束，两个 job 的全部步骤成功。日志查询曾短暂中断，重试后已读取两个 job 的实际日志。[Backend CI #33](https://github.com/tiezhi7/RepoPilot/actions/runs/47383001711)

| Backend checks | CI #33 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从官方 PyPI 安装 Linux 开发锁的 39 个包，启用 `--require-hashes --only-binary=:all:` |
| `pip check` | `No broken requirements found.` |
| Ruff 和格式检查 | `All checks passed!`，35 个文件格式合规 |
| mypy | 6 个源文件通过 |
| pytest | **2825 passed in 24.12s**，未报告失败、跳过或测试警告 |
| app 行覆盖率 | **940/941，约 99.89%**，唯一未覆盖行是 `app/github_client.py:328`，`rules.py` 为 76/76 |

Docker checks 使用 Ubuntu 24.04.5 LTS、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。构建日志显示创建虚拟环境、按运行锁安装依赖和复制源码均实际执行，构建中的 `pip check` 通过。Build IID 与实际镜像 ID 同为 `sha256:d3f4a6bee5b6fc372fe13fb7411f6ad512bfb05e032736e3913c88d8983f3802`。

工作流核对本次容器归属、默认启动配置、用户 `10001:10001`、工作目录 `/app`、无挂载及唯一端口映射 `127.0.0.1:32768 → 8000/tcp`。前两次就绪探测遇到连接重置，第三次返回 200。**二十项真实 HTTP 检查全部通过，15 项返回 200，5 项返回 422。** 新增样例在第 3 行返回一条 `PY_EXCEPT_BOOLEAN_OPERATOR` warning，四个 PR 场景验证非法输入。

容器为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。关闭日志完整，普通删除及残留检查通过。日志未单独打印 `docker stop` 命令的数值退出码。推送前后，48 个项目文件的清单、大小和 SHA-256 一致，工作区干净。CI #33 的验收范围为 Ubuntu 开发环境、镜像构建和容器回环 HTTP。有效 PR 实网、镜像发布及生产部署各自验收。

### Day 21 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `3134471f5c28b1932ee82374244f68e2524da1bf` 加七项工作区改动，共 49 个项目文件。规则实现前，15 项新测试中有 7 项按预期失败。实现后，规则和审查器回归通过 36 项，四份源码及文件审查 API 回归通过 305 项。旧冒烟脚本在 7 项新检查上按预期失败，补齐批量 API 和冒烟后，五份定向回归通过 313 项，耗时 59.68 秒。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包与锁文件一致，pip 26.1.2 | 按锁文件从本地缓存安装 39 个 wheel，哈希后续逐项核对一致，pip 26.1.2 |
| `pip check`、Ruff、格式检查、mypy | 全部通过，36 个文件格式合规，6 个源文件通过类型检查 | 全部通过，36 个文件格式合规，6 个源文件通过类型检查 |
| 全量 pytest | **2846 passed in 68.67s** | **2846 passed in 69.07s** |
| app 行覆盖率 | **920/921，约 99.89%** | **946/947，约 99.89%** |
| `rules.py` 行覆盖率 | 82/82 | 82/82 |

两边均未报告失败、跳过或测试警告。唯一未覆盖行是 `app/github_client.py:328`，报告只统计行覆盖率。Debian 容器内仅有回环接口，项目和 wheel 缓存以只读方式挂载，临时容器已清理。日志保存在项目外的 `RepoPilot-Day21-Acceptance-1796411494674`。

使用 Docker CLI/Engine 29.8.0 与 buildx 0.37.0 构建一次，耗时 **94.979 秒**。虚拟环境和运行依赖安装命中缓存，应用源码重新复制。构建 IID 与本地保留镜像的 ID 一致，为 `sha256:8e026983593368ca5097259f31394ad86124e6aa7139953821c43e7f5d7a21f4`。

运行镜像为 Debian 12、x86_64、glibc 2.36、CPython 3.12.16，服务使用 `10001:10001` 和工作目录 `/app`。23 个运行包与锁文件一致，另有 pip 26.1.2。六个应用文件和运行锁的 SHA-256 与主机一致。`pip check` 通过，同时记录了非 root 用户无法写入 `/.cache/pip` 后禁用缓存的提示。

容器使用默认启动配置、bridge 网络且无挂载，只发布 `127.0.0.1:52918 → 8000/tcp`。Windows CPython 3.14.6 首次就绪探测即成功，原版冒烟脚本运行一次，耗时 **0.648 秒**。**二十一项真实 HTTP 检查全部通过，16 项返回 200，5 项返回 422。** 新增样例第 2 行返回一条 `PY_ASSERT_TUPLE` warning，四个 PR 场景验证非法输入。

`docker stop -t 10` 退出 0，耗时 **0.599 秒**。容器自身退出码为 0，关闭日志完整。普通删除及残留检查通过，Windows TCP 监听表确认端口已释放。验收前后 49 个项目文件的清单、大小和 SHA-256 一致。日志保存在项目外的 `RepoPilot-Day21-RuntimeHTTP-v8z6kw15`。验收时功能尚未提交。后续提交与远程 CI 结果见下节。


### Day 21 提交、推送与远程 CI 验收记录（绑定指定提交）

Day 21 的功能提交为 `cfc1a06de1cf8601dec402954a8303ba61b9b2f7`，提交信息为 `feat: flag nonempty tuple assertions`，直接父提交为 `3134471f5c28b1932ee82374244f68e2524da1bf`。提交包含八个复核过的文件，新增 293 行、删除 23 行。

用只读查询核对远端父提交后，一次普通推送成功，退出码为 0。Windows 本机代理只对本次 Git 命令生效。远端 `day4/github-api` 和 CI 的 `head_sha` 均为上述完整 SHA。工作流 `.github/workflows/backend-ci.yml` 由 `push` 触发，Run ID 为 `47418364648`，第 1 次尝试以 `completed / success` 结束，两个 job 的全部步骤成功。查询曾短暂中断，重试后已核对两个 job 的实际日志。[Backend CI #35](https://github.com/tiezhi7/RepoPilot/actions/runs/47418364648)

| Backend checks | CI #35 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从官方 PyPI 安装 Linux 开发锁的 39 个包，启用 `--require-hashes --only-binary=:all:` |
| `pip check` | `No broken requirements found.` |
| Ruff 和格式检查 | `All checks passed!`，36 个文件格式合规 |
| mypy | 6 个源文件通过 |
| pytest | **2846 passed in 30.74s**，未报告失败、跳过或测试警告 |
| app 行覆盖率 | **946/947，约 99.89%**，唯一未覆盖行是 `app/github_client.py:328`，`rules.py` 为 82/82 |

Docker checks 使用 Ubuntu 24.04.5 LTS、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。构建日志显示虚拟环境创建、按运行锁安装依赖和源码复制均实际执行，构建中的 `pip check` 通过。Build IID 与实际镜像 ID 同为 `sha256:8c514bd1c5374fdcc703dad575d9c438c7eb5d1951d5e5605555c37918e7fb02`。

工作流核对本次容器归属、默认启动配置、用户 `10001:10001`、工作目录 `/app`、无挂载及唯一映射 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测返回 200。**二十一项真实 HTTP 检查全部通过，16 项返回 200，5 项返回 422。** 新增样例的第 2 行返回一条 `PY_ASSERT_TUPLE` warning，四个 PR 场景验证非法输入。

容器状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。关闭日志完整，普通删除和残留检查通过。日志未单独打印 `docker stop` 命令的数值退出码。推送前后，49 个项目文件的清单、大小和 SHA-256 一致，工作区干净。CI #35 验证 Ubuntu 开发环境、镜像构建和容器回环 HTTP。有效 PR 实网、镜像发布和生产部署分别验收。

### Day 22 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `44915c0db65b5599c985a1b08e9c8c39d496e7ca` 加七项工作区改动，共 50 个项目文件。规则实现前，17 项新测试中有 9 项按预期失败。实现后，规则和审查器回归通过 40 项，四份源码及文件审查 API 回归通过 307 项。实现前的冒烟对照因自动审批超时未启动。补齐批量 API 和冒烟后，经正常审批跑完五份定向回归，**321 项通过，耗时 66.21 秒**。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包与锁文件一致，pip 26.1.2 | 按锁安装 39 个本地 wheel，下载报告和锁文件哈希逐项匹配，pip 26.1.2 |
| `pip check`、Ruff、格式检查、mypy | 全部通过，37 个文件格式合规，6 个源文件通过类型检查 | 全部通过，37 个文件格式合规，6 个源文件通过类型检查 |
| 全量 pytest | **2869 passed in 79.32s** | **2869 passed in 89.30s** |
| app 行覆盖率 | **924/925，约 99.89%** | **950/951，约 99.89%** |
| `rules.py` 行覆盖率 | 86/86 | 86/86 |

两边均未报告失败、跳过或测试警告。唯一未覆盖行是 `app/github_client.py:328`，报告只统计行覆盖率。Debian 容器只启用回环网络接口，以只读方式挂载项目和 wheel 缓存，检查完成后已清理。日志保存在项目外的 `RepoPilot-Day22-Acceptance-1796466651720`。

使用 Docker CLI/Engine 29.8.0 与 buildx 0.37.0 构建一次，耗时 **93.768 秒**。虚拟环境和运行依赖安装命中缓存，源码复制实际执行。构建 IID 与本地保留的镜像 ID 同为 `sha256:0f283c2f98329e25c7615025b4ac66106fabc55763f328b108ad0fad45641c7f`。

运行镜像为 Debian 12、x86_64、glibc 2.36、CPython 3.12.16。服务以 `10001:10001` 在 `/app` 运行。23 个运行包与锁文件一致，另有 pip 26.1.2。六个应用文件及运行锁的 SHA-256 与主机一致。`pip check` 通过，同时记录了因 `/.cache/pip` 不可写而禁用缓存的提示。

容器使用默认启动配置、bridge 网络且无挂载，只发布 `127.0.0.1:55264 → 8000/tcp`。Windows CPython 3.14.6 首次就绪探测即成功，冒烟脚本执行一次，耗时 **0.763 秒**。**二十二项真实 HTTP 检查全部通过，17 项返回 200，5 项返回 422。** 新增样例第 2 行返回一条 `PY_RAISE_LITERAL` error，四个 PR 场景验证非法输入。

`docker stop -t 10` 退出 0，耗时 **0.693 秒**。容器自身退出码为 0，关闭日志完整。普通删除及残留检查通过，Windows TCP 监听表确认端口已释放。验收前后 50 个项目文件的清单、大小和 SHA-256 一致。日志保存在项目外的 `RepoPilot-Day22-RuntimeHTTP-oaqzgku0`。验收时功能尚未提交。后续提交与远程 CI 结果见下节。


### Day 22 提交、推送与远程 CI 验收记录（绑定指定提交）

Day 22 功能提交为 `aae7ddd61b93b00587efaec4b9df19bdfa857631`，提交信息为 `feat: flag raising constant literals`，直接父提交为 `44915c0db65b5599c985a1b08e9c8c39d496e7ca`。提交包含八个复核过的文件，新增 271 行、删除 23 行。

推送前的连接器查询曾中断，首次只读 Git 查询因 TLS 握手失败退出 128。随后只读查询确认远端仍指向父提交。首次推送命令因审批服务 403 未启动，经同一审批流程重试后，实际普通推送执行一次并退出 0。Windows 本机代理仅对该 Git 命令生效。

远端 `day4/github-api` 和 CI 的 `head_sha` 均匹配上述完整 SHA。工作流 `.github/workflows/backend-ci.yml` 由 `push` 触发，Run ID 为 `47518489207`，第 1 次尝试以 `completed / success` 结束，两个 job 的全部步骤成功。[Backend CI #37](https://github.com/tiezhi7/RepoPilot/actions/runs/47518489207)

| Backend checks | CI #37 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从官方 PyPI 安装 Linux 开发锁的 39 个包，启用 `--require-hashes --only-binary=:all:` |
| `pip check` | `No broken requirements found.` |
| Ruff 和格式检查 | `All checks passed!`，37 个文件格式合规 |
| mypy | 6 个源文件通过 |
| pytest | **2869 passed in 33.41s**，未报告失败、跳过或测试警告 |
| app 行覆盖率 | **950/951，约 99.89%**，唯一未覆盖行是 `app/github_client.py:328`，`rules.py` 为 86/86 |

Docker checks 使用 Ubuntu 24.04.5 LTS、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。构建日志显示虚拟环境创建、按运行锁安装依赖和源码复制均实际执行，构建中的 `pip check` 通过。Build IID 与实际镜像 ID 同为 `sha256:1dcbf4ab188e62a6624459d7096dd24e7f82fc83a7696ddf76216ac3676b1692`。

工作流核对本次容器归属、默认启动配置、用户 `10001:10001`、工作目录 `/app`、无挂载及唯一映射 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测遇到连接重置，第二次返回 200。**二十二项真实 HTTP 检查全部通过，17 项返回 200，5 项返回 422。** 新增样例第 2 行报告一条 `PY_RAISE_LITERAL`，级别为 `error`。四个 PR 场景验证非法输入。

容器状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。关闭日志完整，普通删除和残留检查通过。日志未单独打印 `docker stop` 命令的数值退出码。推送前后，50 个项目文件的清单、大小和 SHA-256 一致，工作区干净。CI #37 的验收范围为 Ubuntu 开发环境、镜像构建和容器回环 HTTP。有效 PR 实网、镜像发布和生产部署分别验收。

### Day 23 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `393c97368822743adc109a69f5bae53db7bf98f2` 加八项工作区改动，共 51 个项目文件。规则实现前，17 项新测试中有 8 项按预期失败。实现后规则和审查器回归通过 42 项，四份源码及文件审查 API 回归通过 309 项。API 回归首次因自动审批超时未启动，经正常审批重试后完成。旧冒烟脚本在 7 项新断言上按预期失败，更新后六份定向回归 **344 项通过，耗时 70.12 秒**。批量 API 测试的一处排版已调整，调整前后的 AST 一致。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包与锁文件一致，pip 26.1.2 | 按锁安装 39 个本地 wheel，包版本和哈希逐项匹配，pip 26.1.2 |
| `pip check`、Ruff、格式检查、mypy | 全部通过，38 个文件格式合规，6 个源文件通过类型检查 | 全部通过，38 个文件格式合规，6 个源文件通过类型检查 |
| 全量 pytest | **2892 passed in 88.31s** | **2892 passed in 95.55s** |
| app 行覆盖率 | **928/929，约 99.89%** | **954/955，约 99.90%** |
| `rules.py` 行覆盖率 | 90/90 | 90/90 |

两边均未报告失败、跳过或测试警告。唯一未覆盖行是 `app/github_client.py:328`，报告只统计行覆盖率。Debian 容器仅有回环网络接口，项目和 wheel 缓存以只读方式挂载，检查结束后容器已清理。日志保存在项目外的 `RepoPilot-Day23-Acceptance-1796488102989`。

使用 Docker CLI/Engine 29.8.0 与 buildx 0.37.0 构建一次，耗时 **91.468 秒**。虚拟环境和运行依赖安装命中缓存，源码复制实际执行。构建 IID 与本地保留的镜像 ID 一致，为 `sha256:54916b1f58af462f38b96129d89148c6d007e9cdf8df1a0d1e393bf483781822`。

运行镜像为 Debian 12、x86_64、glibc 2.36、CPython 3.12.16，服务以 `10001:10001` 在 `/app` 运行。23 个运行包与锁文件一致，另有 pip 26.1.2。六个应用文件和运行锁的 SHA-256 与主机一致。`pip check` 通过，保留因 `/.cache/pip` 不可写而禁用缓存的提示。

容器使用默认启动配置、bridge 网络且无挂载，只发布 `127.0.0.1:52919 → 8000/tcp`。Windows CPython 3.14.6 首次就绪探测即成功，原版冒烟脚本执行一次，耗时 **0.674 秒**。**二十三项真实 HTTP 检查全部通过，18 项返回 200，5 项返回 422。** 新增样例第 3 行返回一条 `PY_RAISE_CAUSE_LITERAL`，级别为 `error`。四个 PR 场景验证非法输入。

`docker stop -t 10` 退出 0，耗时 **0.790 秒**。容器自身退出码为 0，关闭日志完整。普通删除和残留检查通过，Windows TCP 监听表确认端口已释放。验收前后 51 个项目文件的清单、大小和 SHA-256 一致。日志保存在项目外的 `RepoPilot-Day23-RuntimeHTTP-156dlg8q`。

### Day 23 远程 CI 记录（功能提交）

功能提交为 `ffebf0ee47490b36b04e16b8f46798a8210c7aaf`。经本机代理的只读 Git 查询在 TLS 握手阶段失败。直连查询确认远端原先指向父提交 `393c97368822743adc109a69f5bae53db7bf98f2`，随后一次普通推送成功，退出码为 0。持久 Git 和代理配置保持原样。

推送后的 GitHub API 查询确认，远端 `day4/github-api` 与 CI 的 `head_sha` 均匹配上述完整 SHA。工作流 `.github/workflows/backend-ci.yml` 由 `push` 触发，Run ID 为 `47552603814`，第 1 次尝试以 `completed / success` 结束。两个 job 的全部步骤均为 `success`。[Backend CI #39](https://github.com/tiezhi7/RepoPilot/actions/runs/47552603814)

| Job | GitHub API 确认成功的主要步骤 |
| --- | --- |
| [Backend checks](https://github.com/tiezhi7/RepoPilot/actions/runs/47552603814/job/145775468216) | 创建虚拟环境、安装开发依赖、依赖兼容性检查、Ruff、格式检查、mypy、测试与覆盖率 |
| [Docker checks](https://github.com/tiezhi7/RepoPilot/actions/runs/47552603814/job/145775467838) | 构建运行镜像、启动并核对本次容器、真实 HTTP 冒烟、停止与删除容器 |

日志接口返回 HTTP 403，连接器也未能取得日志。远程测试数量、覆盖率数值、镜像 ID 和各 HTTP 响应的明细未核实。上节中的测试数量、覆盖率和镜像 ID 继续绑定各自的本地验收。有效 PR 实网、镜像发布和生产部署分别验收。


### Day 24 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `6fc49aa0b9a4159fed696cf6ea9b4dfc2b33dc78` 加七项工作区改动，共 52 个项目文件。实现前 17 项新断言按预期失败，实现后规则回归通过 118 项、接口回归通过 311 项。首次 mypy 检查出现内部错误，改用项目外临时缓存后通过。

更新前的冒烟脚本在 7 项新增断言上按预期失败。接入新场景后，规则、接口及模拟 HTTP 的六份定向回归 **355 项通过，耗时 76.30 秒**。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包与锁文件一致，pip 26.1.2 | 按锁安装 39 个本地 wheel，包版本和哈希逐项匹配，pip 26.1.2 |
| `pip check`、Ruff、格式检查、mypy | 全部通过，39 个文件格式合规，6 个源文件通过类型检查 | 全部通过，39 个文件格式合规，6 个源文件通过类型检查 |
| 全量 pytest | **2924 passed in 87.74s** | **2924 passed in 87.79s** |
| app 行覆盖率 | **932/933，约 99.89%** | **958/959，约 99.90%** |
| `rules.py` 行覆盖率 | 94/94 | 94/94 |

两边均未报告失败、跳过或测试警告。唯一未覆盖行是 `app/github_client.py:328`，报告只统计行覆盖率。Debian 容器仅有回环网络接口，项目和 wheel 缓存以只读方式挂载，检查结束后容器已清理。验收日志保存在项目外的 `RepoPilot-Day24-Acceptance-1796541531550`。

使用 Docker CLI/Engine 29.8.0 与 buildx 0.37.0 构建一次，耗时 **114.173 秒**。虚拟环境和运行依赖安装命中缓存，源码复制实际执行。Build IID 与本地保留的镜像 ID 一致，为 `sha256:566c61348f90d927bc9a2c662aed384bfdff68896a8f6e235a6ed0561e54d673`。

运行镜像使用 Debian 12、x86_64、glibc 2.36、CPython 3.12.16。服务以 `10001:10001` 在 `/app` 运行，23 个运行包逐项匹配锁文件，另有 pip 26.1.2。六个源码文件和运行锁的字节哈希与工作区一致。`pip check` 通过，保留 `/.cache/pip` 不可写的缓存提示。

容器使用默认启动配置、bridge 网络且无挂载，只发布 `127.0.0.1:63690 → 8000/tcp`。首次就绪探测即成功，冒烟脚本执行一次，耗时 **1.170 秒**。**二十四项真实 HTTP 检查全部通过，19 项返回 200，5 项返回 422。** 新增样例在第 4 行报告一条 `PY_EXCEPT_LITERAL`，级别为 `error`。四个 PR 场景验证非法输入。

`docker stop -t 10` 退出 0，耗时 **0.989 秒**。容器自身退出码为 0，关闭日志完整，普通删除及残留检查通过。Windows TCP 监听表确认端口已释放，52 个项目文件的清单、大小和 SHA-256 均未变化。记录保存在项目外的 `RepoPilot-Day24-RuntimeHTTP-07cxi0sw`。

### Day 24 远程 CI 记录（功能提交）

功能提交为 `c97e0bde05b5a6a12ed4b148308581a6a7cfc97b`。直连查询确认远端原先指向其父提交，随后一次普通推送退出 0。两次本机 CI 查询均因自动审批超时而未启动。GitHub 连接器恢复后确认远端 `day4/github-api` 与上述 SHA 一致，两个 job 的检出日志也显示相同的 SHA。

工作流 `.github/workflows/backend-ci.yml` 由 `push` 触发，Run ID 为 `47631510058`，最终状态为 `completed / success`。Backend checks 和 Docker checks 的全部步骤均成功。[Backend CI #41](https://github.com/tiezhi7/RepoPilot/actions/runs/47631510058)

| Backend checks | CI #41 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从官方 PyPI 安装 Linux 开发锁的 39 个包，使用 `--require-hashes --only-binary=:all:` |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，39 个文件符合格式要求，6 个源文件通过类型检查 |
| pytest | **2924 passed in 27.64s**，未报告失败、跳过或测试警告 |
| app 行覆盖率 | **958/959，约 99.90%**，唯一未覆盖行是 `app/github_client.py:328`，`rules.py` 为 94/94 |

Docker checks 使用 Ubuntu 24.04.5 LTS、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。日志确认虚拟环境创建、严格运行锁安装和源码复制均实际执行，构建中的 `pip check` 通过。Build IID 与实际镜像 ID 一致，为 `sha256:878b90b629a1dcac6f2694e5a8cf716a7902b09295134435b25b91bb2729faa9`。

容器配置核对通过，宿主机端口映射为 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测遇到连接重置，第二次成功。**二十四项真实 HTTP 检查全部通过，19 项返回 200，5 项返回 422。** 其中新增用例核对第 4 行的 `PY_EXCEPT_LITERAL`，四个 PR 请求验证非法输入。

清理步骤成功。容器退出状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`，两条应用关闭日志均存在。功能提交、本地验收和后续文档提交分别按各自版本记录。有效 PR 实网、镜像发布和生产部署分别验收。


### Day 25 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `85d9e557e94c55a55979b6a0efaea61ee211df58` 加七项工作区改动，共 52 个项目文件。元组场景实现前有 3 项测试按预期失败，另有 27 项通过。实现后规则回归通过 88 项，接口回归通过 313 项。旧冒烟脚本在 8 项新增断言上按预期失败，更新后六份定向回归 **366 项通过，耗时 85.90 秒**。接口回归和冒烟定向测试的首次调用分别因自动审批超时未启动，重试后实际执行。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包与锁文件一致，pip 26.1.2 | 按锁安装 39 个本地 wheel，包版本和哈希逐项匹配，pip 26.1.2 |
| `pip check`、Ruff、格式检查、mypy | 均通过，39 个文件符合格式要求，6 个源文件通过类型检查 | 均通过，39 个文件符合格式要求，6 个源文件通过类型检查 |
| 全量 pytest | **2935 passed in 106.56s** | **2935 passed in 105.35s** |
| app 行覆盖率 | **935/936，约 99.89%** | **961/962，约 99.90%** |
| `rules.py` 行覆盖率 | 97/97 | 97/97 |

两边均未报告失败、跳过或测试警告。唯一未覆盖行是 `app/github_client.py:328`，报告仅统计行覆盖率。Debian 容器仅有回环网络接口，项目和 wheel 缓存以只读方式挂载，验收结束后容器已清理。日志保存在项目外的 `RepoPilot-Day25-Acceptance-1796569759961`。

使用 Docker CLI/Engine 29.8.0、buildx 0.37.0 构建一次，耗时 **94.157 秒**。虚拟环境和运行依赖安装命中缓存，源码复制实际执行。Build IID 与本地保留的镜像 ID 一致，为 `sha256:9fec6999c13f42131755928f07b75d3139ac14fc15bf04398837ed30bcff8d05`。

运行镜像使用 Debian 12、Linux x86_64、glibc 2.36 和 CPython 3.12.16。服务以 `10001:10001` 在 `/app` 运行。23 个运行包逐项匹配锁文件，另有 pip 26.1.2。六个应用源码文件和运行锁的字节哈希与工作区一致。`pip check` 通过，日志保留 `/.cache/pip` 不可写的提示。

容器使用默认启动配置、bridge 网络且无挂载，只发布 `127.0.0.1:60260 → 8000/tcp`。首次就绪探测成功，原版冒烟脚本执行一次，耗时 **0.833 秒**。**二十五项真实 HTTP 检查全部通过，20 项返回 200，5 项返回 422。** 元组样例依次在第 5、6 行各返回一条 `PY_EXCEPT_LITERAL`，级别为 `error`。四个 PR 场景验证非法输入。

`docker stop -t 10` 退出 0，耗时 **0.785 秒**。容器自身退出码为 0，关闭日志完整，普通删除及残留检查通过。Windows TCP 监听表确认端口已释放，52 个项目文件的清单、大小和 SHA-256 均未变化。记录保存在项目外的 `RepoPilot-Day25-RuntimeHTTP-0_4hjb92`。


### Day 25 远程 CI 记录（功能提交）

功能提交为 `df953fa7dddea6b98c64cbf8d5da572ae82e5aaf`。直连的只读查询约 300 秒后超时。随后通过 Windows 已启用的本机代理核对远端仍指向预期父提交，再执行一次普通推送，退出码为 0。代理设置仅对本次 Git 查询和推送生效。

GitHub 连接器确认远端 `day4/github-api` 与上述 SHA 一致，两个 job 的检出日志也显示相同的 SHA。工作流 `.github/workflows/backend-ci.yml` 由 `push` 触发，Run ID 为 `47683577234`，最终状态为 `completed / success`。Backend checks 和 Docker checks 的全部步骤均成功。[Backend CI #43](https://github.com/tiezhi7/RepoPilot/actions/runs/47683577234)

| Backend checks | CI #43 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从官方 PyPI 安装 Linux 开发锁的 39 个包，使用 `--require-hashes --only-binary=:all:` |
| `pip check`、Ruff、格式检查和 mypy | 均通过，39 个文件符合格式要求，6 个源文件通过类型检查 |
| pytest | **2935 passed in 29.21s**，未报告失败、跳过或测试警告 |
| app 行覆盖率 | **961/962，约 99.90%**，唯一未覆盖行是 `app/github_client.py:328`，`rules.py` 为 97/97 |

Docker checks 使用 Ubuntu 24.04.5 LTS、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。日志确认虚拟环境创建、严格运行锁安装和源码复制均实际执行，构建中的 `pip check` 通过。Build IID 与实际镜像 ID 一致，为 `sha256:93541525d69efc3eb15b1c83afe452e1474d7d9d9035e27fa7adfbf223bae10a`。

容器配置核对通过，宿主机端口映射为 `127.0.0.1:32768 → 8000/tcp`。前两次就绪探测遇到连接重置，第三次成功。**二十五项真实 HTTP 检查全部通过，20 项返回 200，5 项返回 422。** 新增场景检查第 5、6 行依次返回两条 `PY_EXCEPT_LITERAL`，四个 PR 请求验证非法输入。

清理步骤成功。容器退出状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`，两条应用关闭日志均存在。本地验收、功能提交与后续文档提交各自绑定对应记录。有效 PR 实网、镜像发布和生产部署分别验收。

### Day 26 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `318d4077e076eb61c65d88368e6706ed855667d8` 加八项工作区改动，共 53 个项目文件。规则实现前有 11 项测试按预期失败，另有 8 项通过。实现后规则回归通过 107 项，接口回归通过 315 项。旧冒烟脚本在 7 项新增断言上按预期失败，更新后六份定向回归 **378 项通过，耗时 79.84 秒**。两处测试排版调整经 AST 比较确认测试逻辑一致。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包与锁文件一致，pip 26.1.2 | 按锁安装 39 个本地 wheel，包版本和哈希逐项匹配，pip 26.1.2 |
| `pip check`、Ruff、格式检查、mypy | 均通过，40 个文件符合格式要求，6 个源文件通过类型检查 | 均通过，40 个文件符合格式要求，6 个源文件通过类型检查 |
| 全量 pytest | **2960 passed in 90.08s** | **2960 passed in 77.50s** |
| app 行覆盖率 | **939/940，约 99.89%** | **965/966，约 99.90%** |
| `rules.py` 行覆盖率 | 101/101 | 101/101 |

两边均未报告失败、跳过或测试警告。唯一未覆盖行是 `app/github_client.py:328`，报告仅统计行覆盖率。Debian 容器仅有回环网络接口，项目和 wheel 缓存以只读方式挂载，验收结束后容器已清理。日志保存在项目外的 `RepoPilot-Day26-Acceptance-1796586872411`。

使用 Docker CLI/Engine 29.8.0、buildx 0.37.0 构建一次，耗时 **91.678 秒**。虚拟环境和运行依赖安装命中缓存，源码复制实际执行。Build IID 与本地保留的镜像 ID 一致，为 `sha256:80f7c8eee256b7a7232113ad25844e6dd77218a967136a88e6f1bf4b42e27c6e`。

运行镜像使用 Debian 12、Linux x86_64、glibc 2.36 和 CPython 3.12.16。服务以 `10001:10001` 在 `/app` 运行。23 个运行包逐项匹配锁文件，另有 pip 26.1.2。六个应用源码文件和运行锁的字节哈希与工作区一致。`pip check` 通过，日志保留 `/.cache/pip` 不可写的提示。

容器使用默认启动配置、bridge 网络且无挂载，只发布 `127.0.0.1:54862 → 8000/tcp`。首次就绪探测成功，原版冒烟脚本执行一次，耗时 **0.735 秒**。**二十六项真实 HTTP 检查全部通过，21 项返回 200，5 项返回 422。** 列表样例在第 4 行返回一条 `PY_EXCEPT_CONTAINER_LITERAL`，级别为 `error`。四个 PR 场景验证非法输入。

`docker stop -t 10` 退出 0，耗时 **0.609 秒**。容器自身退出码为 0，关闭日志完整，普通删除及残留检查通过。Windows TCP 监听表确认端口已释放，53 个项目文件的清单、大小和 SHA-256 均未变化。记录保存在项目外的 `RepoPilot-Day26-RuntimeHTTP-tfubl8ae`。


### Day 26 远程 CI 记录（功能提交）

功能提交 `379d8eadbd312c8d53640b617c72e707b4615b3b` 已推送到 `day4/github-api`。直连预查超时，随后用 Windows 已启用的本机代理核对父提交，一次普通推送成功。代理仅对当次 Git 命令生效。推送后只读查询确认远端 SHA 与功能提交一致。

`.github/workflows/backend-ci.yml` 由 `push` 触发，Run ID 为 `47777157801`，第 1 次运行，最终状态为 `completed / success`。Backend checks 和 Docker checks 的 `head_sha` 均匹配上述提交，全部步骤成功。[Backend CI #45](https://github.com/tiezhi7/RepoPilot/actions/runs/47777157801)

| Backend checks | CI #45 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从 PyPI 按 Linux 开发锁安装，使用 `--require-hashes --only-binary=:all:` |
| `pip check`、Ruff、格式检查和 mypy | 均通过，40 个文件符合格式要求，6 个源文件通过类型检查 |
| pytest | **2960 passed in 37.16s** |
| app 行覆盖率 | **965/966，1 条未覆盖**，日志总计显示 99% |

Docker checks 使用 Ubuntu 24.04.5 LTS、buildx 0.39.1 和宿主机 Python 3.12.16。运行锁安装与构建中的 `pip check` 通过，Build IID 与实际镜像 ID 一致，为 `sha256:8859658b847b5a34401f04df81d3c9e5dfac58b72c729794ee479f5f9693243e`。

容器配置核对通过，唯一宿主机映射为 `127.0.0.1:32768 → 8000/tcp`。**二十六项真实 HTTP 检查全部通过，21 项返回 200，5 项返回 422。** 新增容器字面量场景通过，按脚本要求在第 4 行返回一条 `PY_EXCEPT_CONTAINER_LITERAL`，级别为 `error`。四个 PR 请求验证非法输入。

清理步骤通过，容器状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`，两条应用关闭日志均存在。上面的本地结果仍绑定提交前工作区，CI #45 绑定功能提交。有效 PR 实网、镜像发布和生产部署各自验收。

### Day 27 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `51a42564240f282fbdd7df591ec5a2240cf68f3b` 加七项工作区改动，共 54 个项目文件。实现前 9 项新规则测试按预期失败，另有 8 项通过。实现后定向回归 **142 项通过**。第一次回归卡在 Windows 测试客户端的本机回环初始化，结束进程后经正常审批重跑通过。mypy 首次使用的缓存参数报错，改用 Python 提供的系统空设备路径后通过。

两个新 API 用例先通过，旧冒烟脚本在 7 项新增断言上按预期失败。首次测试审批连接中断，测试命令未启动，重试后完成。补齐脚本后，六份定向回归 **378 项通过，耗时 78.07 秒**。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包版本匹配锁文件，pip 26.1.2 | 从缓存安装 39 个开发包的 wheel，版本及 SHA-256 与锁文件逐项匹配，pip 26.1.2 |
| `pip check`、Ruff、格式检查和 mypy | 均通过，41 个文件符合格式要求，6 个源文件通过类型检查 | 均通过，41 个文件符合格式要求，6 个源文件通过类型检查 |
| 全量 pytest | **2983 passed in 92.19s** | **2983 passed in 76.47s** |
| app 行覆盖率 | **943/944，约 99.89%** | **969/970，约 99.90%** |
| `rules.py` 行覆盖率 | 105/105 | 105/105 |

两边均未报告失败、跳过或测试警告。唯一未覆盖行是 `app/github_client.py:328`，本次统计行覆盖率。Debian 开发环境的容器只有回环接口，项目和 wheel 只读挂载，检查结束后容器已清理。日志保存在项目外的 `RepoPilot-Day27-Acceptance-1796641699722`。

使用 Docker CLI/Engine 29.8.0、buildx 0.37.0 构建一次，耗时 **105.661 秒**。虚拟环境与依赖安装层命中缓存，源码复制层实际执行。保存前置快照的首次自动审批超时，重试后实际构建才启动。Build IID 与保留的本地镜像 ID 一致，为 `sha256:ffe103af145d60498a9ca039e81eb184a7dbc0e55f9da06f11056b054644ca7c`。

运行镜像为 Debian 12、Linux x86_64、glibc 2.36 和 CPython 3.12.16。服务在 `/app` 以 `10001:10001` 运行。23 个运行包与锁文件逐项匹配，另有 pip 26.1.2。六个应用源码文件与运行锁的字节哈希均匹配本机快照。`pip check` 通过，日志保留 `/.cache/pip` 不可写的警告。

容器使用默认启动配置、bridge 网络且无挂载，唯一映射为 `127.0.0.1:54635 → 8000/tcp`。首次就绪探测成功，冒烟脚本执行一次，耗时 **0.688 秒**。**二十七项真实 HTTP 检查全部通过，22 项返回 200，5 项返回 422。** 新样例在第 3 行报告一条 `PY_RAISE_CONTAINER_LITERAL`，级别为 `error`。四个 PR 请求验证非法输入。

`docker stop -t 10` 退出 0，耗时 **0.760 秒**。容器自身退出码为 0，关闭日志完整，普通删除和残留查询通过。Windows 监听表确认端口已释放。验收期间 54 个项目文件的清单、大小和 SHA-256 一致。记录保存在项目外的 `RepoPilot-Day27-RuntimeHTTP-6lkv9xl9`。

### Day 27 远程 CI 记录（功能提交）

功能提交 `74a8fa101054260b7e5fd585e9d68c86210333b4` 已推送到 `day4/github-api`。使用 Windows 已启用的本机代理先核对父提交，随后执行一次普通推送，退出码为 0。代理仅对当次 Git 命令生效。推送后只读查询确认远端 SHA 与功能提交一致。

`.github/workflows/backend-ci.yml` 由 `push` 触发，Run ID 为 `47836799270`，第 1 次运行，最终状态为 `completed / success`。Backend checks 和 Docker checks 的 `head_sha` 均匹配上述提交，全部步骤成功。[Backend CI #47](https://github.com/tiezhi7/RepoPilot/actions/runs/47836799270)

| Backend checks | CI #47 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从 PyPI 按 Linux 开发锁安装，使用 `--require-hashes --only-binary=:all:` |
| `pip check`、Ruff、格式检查和 mypy | 均通过，41 个文件符合格式要求，6 个源文件通过类型检查 |
| pytest | **2983 passed in 30.78s** |
| app 行覆盖率 | **969/970，1 条未覆盖**，日志总计显示 99%。未覆盖行是 `app/github_client.py:328`，`rules.py` 为 105/105 |

Docker checks 使用 Ubuntu 24.04.5 LTS、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。日志确认虚拟环境创建、运行锁安装和源码复制均实际执行，构建中的 `pip check` 通过。Build IID 与实际镜像 ID 一致，为 `sha256:8d7ac1259f4ad9bfe910e21b9b5eb3ce5ac138a6a87a6f24a9bb8cdde20826fd`。

容器配置核对通过，唯一宿主机映射为 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测遇到连接重置，随后返回 200。**二十七项真实 HTTP 检查全部通过，22 项返回 200，5 项返回 422。** 新增场景在第 3 行报告一条 `PY_RAISE_CONTAINER_LITERAL`，级别为 `error`。四个 PR 请求验证非法输入。

清理步骤成功，容器为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`，两条应用关闭日志均存在，普通删除和残留查询通过。CI 状态查询曾因网络错误重试，Docker 日志下载超时后通过 GitHub 连接器核实。上面的本地结果绑定提交前工作区，CI #47 绑定功能提交。有效 PR 实网、镜像发布和生产部署各自验收。

### Day 28 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `8dca21e704088d25748c912829bd76efac73236d` 加八项工作区改动，共 55 个项目文件。实现前 9 项新规则测试按预期失败，另有 8 项通过。规则实现后 **160 项定向测试通过**。两个新增 API 用例通过，旧冒烟脚本在 7 项新增断言上按预期失败。补齐脚本后，七份定向回归 **401 项通过，耗时 88.81 秒**。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包版本匹配锁文件，pip 26.1.2 | 从缓存安装 39 个开发包的 wheel，版本及 SHA-256 与锁文件逐项匹配，pip 26.1.2 |
| `pip check`、Ruff、格式检查和 mypy | 均通过，42 个文件符合格式要求，6 个源文件通过类型检查 | 均通过，42 个文件符合格式要求，6 个源文件通过类型检查 |
| 全量 pytest | **3006 passed in 99.22s** | **3006 passed in 84.12s** |
| app 行覆盖率 | **947/948，约 99.89%** | **973/974，约 99.90%** |
| `rules.py` 行覆盖率 | 109/109 | 109/109 |

两边均未报告失败、跳过或测试警告。唯一未覆盖行是 `app/github_client.py:328`，本次统计行覆盖率。Debian 开发容器只有回环接口，项目和 wheel 只读挂载，检查后已清理。准备验收目录时首次审批超时，重试后完成。日志保存在项目外的 `RepoPilot-Day28-Acceptance-1796733810738`。

使用 Docker CLI/Engine 29.8.0、buildx 0.37.0 构建一次，耗时 **92.977 秒**。虚拟环境与依赖安装层命中缓存，源码复制层实际执行。构建输出的 Build IID 与保留的本地镜像 ID 一致，为 `sha256:2bf483ca29322043159d3c8064822358cab93b3cb15c981c0fe3b8684ee2b0ac`。

运行镜像为 Debian 12、Linux x86_64、glibc 2.36 和 CPython 3.12.16。服务在 `/app` 以 `10001:10001` 运行。23 个运行包与锁文件逐项匹配，另有 pip 26.1.2。六个应用源码文件与运行锁的字节哈希均匹配本机快照。`pip check` 通过，日志保留 `/.cache/pip` 不可写的警告。

容器使用默认启动配置、bridge 网络且无挂载，唯一映射为 `127.0.0.1:56093 → 8000/tcp`。首次就绪探测成功，冒烟脚本执行一次，耗时 **0.837 秒**。**二十八项真实 HTTP 检查全部通过，23 项返回 200，5 项返回 422。** 新增场景在第 3 行报告一条 `PY_RAISE_CAUSE_CONTAINER_LITERAL`，级别为 `error`。四个 PR 请求验证非法输入。

`docker stop -t 10` 退出 0，耗时 **0.698 秒**。容器自身退出码为 0，关闭日志完整，普通删除和残留查询通过。Windows 监听表确认端口已释放。验收期间 55 个项目文件的清单、大小和 SHA-256 一致。记录保存在项目外的 `RepoPilot-Day28-RuntimeHTTP-a5tu7jw9`。

### Day 28 远程 CI 记录（功能提交）

功能提交 `66ea47446ad86c317032dbc74e0ebb2e20bb3063` 已推送到 `day4/github-api`。使用 Windows 已启用的本机代理核对父提交后执行一次普通推送，退出码为 0。代理仅对当次 Git 命令生效。推送后只读查询确认远端 SHA 与功能提交一致。

`.github/workflows/backend-ci.yml` 由 `push` 触发，Run ID 为 `48118884370`，第 1 次运行，最终状态为 `completed / success`。Backend checks 和 Docker checks 的 `head_sha` 均匹配上述提交，全部步骤成功。[Backend CI #49](https://github.com/tiezhi7/RepoPilot/actions/runs/48118884370)

| Backend checks | CI #49 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从 PyPI 按 Linux 开发锁安装，使用 `--require-hashes --only-binary=:all:` |
| `pip check`、Ruff、格式检查和 mypy | 均通过，42 个文件符合格式要求，6 个源文件通过类型检查 |
| pytest | **3006 passed in 31.48s** |
| app 行覆盖率 | **973/974，1 条未覆盖**，日志总计显示 99%。未覆盖行是 `app/github_client.py:328`，`rules.py` 为 109/109 |

Docker checks 使用 Ubuntu 24.04.5 LTS、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。日志确认虚拟环境创建、运行锁安装和源码复制均执行，构建中的 `pip check` 通过。Build IID 与实际镜像 ID 一致，为 `sha256:c332ae7eebab427980c06165aa92592be4662b1a8a8aa7bb8c79e3c51ce9bfe7`。

容器配置核对通过，唯一宿主机映射为 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测成功。**二十八项真实 HTTP 检查全部通过，23 项返回 200，5 项返回 422。** 新增场景在第 3 行报告一条 `PY_RAISE_CAUSE_CONTAINER_LITERAL`，级别为 `error`。四个 PR 请求验证非法输入。

清理步骤成功，容器为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`，两条应用关闭日志均存在，普通删除和残留查询通过。状态查询遇到两次网络错误，重试后核实结果。提交前的本地验收和 CI #49 各自绑定对应版本。有效 PR 实网、镜像发布和生产部署各自验收。

### Day 29 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `d235bf892132f3b641fd4fdeba5fedc184c0e6b0` 加当时六项工作区改动，共 55 个项目文件。实现前 13 项推导式用例复现漏报，原有 46 项通过。规则实现后 141 项定向测试通过。接入源码 API、PR 批量 API 和冒烟后，五份定向回归 **406 项通过，耗时 92.15 秒**。首轮格式检查指出一处换行问题，首次 mypy 调用遇到 PowerShell 引号错误，两项均修正后通过。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包的版本匹配锁文件，pip 26.1.2 | 39 个开发包的 wheel 从本地缓存离线安装，版本及 SHA-256 逐项匹配锁文件，pip 26.1.2 |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，42 个文件符合格式要求，6 个源文件通过类型检查 | 全部通过，42 个文件符合格式要求，6 个源文件通过类型检查 |
| 全量 pytest | **3025 passed in 102.06s** | **3025 passed in 87.45s** |
| app 行覆盖率 | **947/948，约 99.89%** | **973/974，约 99.90%** |
| `rules.py` 行覆盖率 | 109/109 | 109/109 |

两边均未报告失败、跳过或测试警告。唯一未覆盖行是 `app/github_client.py:328`。此处统计行覆盖率。Debian 开发容器只有回环接口，项目和 wheel 只读挂载，验收后已清理。完整日志保存在项目外的 `RepoPilot-Day29-Acceptance-1796785213100`。

运行镜像使用 Docker CLI/Engine 29.8.0 和 buildx 0.37.0 构建一次，退出 0，耗时 **97.138 秒**。依赖安装层命中缓存，源码复制层实际执行。Build IID 与保留的本地镜像 ID 一致，为 `sha256:d30bc3bb317389990b201bb9d4cca7c7ef0f88f6be28d0eedb3ddc9fe10980a7`。

运行镜像为 Debian 12、Linux x86_64、glibc 2.36 和 CPython 3.12.16。服务在 `/app` 以 `10001:10001` 运行，23 个运行包逐项匹配锁文件，另有 pip 26.1.2。六个应用源码文件和运行锁的字节哈希均与宿主机快照一致。`pip check` 通过，保留 `/.cache/pip` 不可写的警告。

容器使用默认启动配置、bridge 网络且无挂载，唯一映射为 `127.0.0.1:54855 → 8000/tcp`。首次就绪探测成功。宿主机执行一次原版冒烟脚本，退出 0，耗时 **1.054 秒**。**二十九项真实 HTTP 检查全部通过，24 项返回 200，5 项返回 422。** 新增集合推导式样例在第 3 行报告一条 `PY_MUTABLE_DEFAULT`，级别为 `warning`。

`docker stop -t 10` 退出 0，耗时 **0.832 秒**。容器自身退出码为 0，关闭日志完整，普通删除和残留查询通过，Windows 监听表确认端口已释放。验收期间 55 个项目文件的清单、大小及 SHA-256 一致。日志保存在项目外的 `RepoPilot-Day29-RuntimeHTTP-pr4salpi`。

这些本地结果绑定提交前工作区。有效 PR 的 GitHub 上游访问、镜像发布和部署另行验收。

### Day 29 远程 CI 记录（功能提交）

功能提交 `69f251c3fe6c464d456a64bcf990ff02aff93bbe` 已通过一次普通推送更新 `day4/github-api`，推送命令退出 0。推送后的 Git 只读复查超时，随后通过 GitHub API 确认远端分支指向该完整 SHA。

`.github/workflows/backend-ci.yml` 由 `push` 触发。Run ID 为 `48265318650`，第 1 次运行，最终为 `completed / success`。运行的 `head_sha` 与功能提交一致，Backend checks 和 Docker checks 的所有步骤均成功。[Backend CI #51](https://github.com/tiezhi7/RepoPilot/actions/runs/48265318650)

| Backend checks | CI #51 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从 PyPI 按 Linux 开发锁安装 39 个包，使用 `--require-hashes --only-binary=:all:` |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，42 个文件符合格式要求，6 个源文件通过类型检查 |
| pytest | **3025 passed in 46.88s** |
| app 行覆盖率 | **973/974**，日志显示 99%。唯一未覆盖行为 `app/github_client.py:328`，`rules.py` 为 109/109 |

Docker checks 使用 Ubuntu 24.04.5 LTS、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。虚拟环境创建、严格安装运行锁和源码复制均实际执行，构建中的 `pip check` 通过。Build IID 与实际镜像 ID 一致，为 `sha256:7a74e9476015a88968eb2ef0a11de44cc5900fcbafd6150431da7c300bb7efc3`。

容器配置核对通过，唯一宿主机端口映射为 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测因连接重置失败，第二次成功。**二十九项真实 HTTP 检查全部通过，24 项返回 200，5 项返回 422。** 多行集合推导式样例在第 3 行报告一条 `PY_MUTABLE_DEFAULT`，级别为 `warning`。四个 PR 请求验证非法输入。

容器正常关闭，`Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。关闭日志完整，普通删除和残留查询通过。本地验收绑定提交前工作区，CI #51 绑定功能提交。有效 PR 实网、镜像发布和生产部署另行验收。

### Day 30 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `ad1555ec1e65b45526bd154d027eb161fc279ebc` 加六项工作区改动，共 55 个项目文件。规则实现前有 7 项测试复现漏报，另有 20 项通过。实现后 **296 项定向回归通过**，耗时 3.61 秒。接入 API 和冒烟测试时，旧冒烟脚本在 7 项新增断言上按预期失败。更新脚本后，五份定向回归 **380 项通过**，耗时 102.46 秒。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包版本匹配锁文件，pip 26.1.2 | 39 个开发包从本地缓存离线安装，wheel 的版本及 SHA-256 逐项匹配锁文件，pip 26.1.2 |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，42 个文件符合格式要求，6 个源文件通过类型检查 | 全部通过，42 个文件符合格式要求，6 个源文件通过类型检查 |
| 全量 pytest | **3039 passed in 125.01s** | **3039 passed in 125.66s** |
| app 行覆盖率 | **953/954** | **979/980** |
| `rules.py` 行覆盖率 | 115/115 | 115/115 |

两边均未报告失败、跳过或测试警告。唯一未覆盖行是 `app/github_client.py:328`。此处统计行覆盖率。Debian 开发容器只有回环接口，项目和 wheel 只读挂载，验收后已清理。日志保存在项目外的 `RepoPilot-Day30-Acceptance-1796812191247`。

运行镜像使用 Docker CLI/Engine 29.8.0 和 buildx 0.37.0 构建一次，退出 0，耗时 **96.041 秒**。依赖安装层命中缓存，源码复制层实际执行。Build IID 与保留的本地镜像 ID 一致，为 `sha256:6d8c93c895283d10088558217c8849fdf5f476f8c2f2846bed6452ea49d8af02`。

运行镜像为 Debian 12、Linux x86_64、glibc 2.36 和 CPython 3.12.16。服务在 `/app` 以 `10001:10001` 运行。23 个运行包逐项匹配锁文件，另有 pip 26.1.2。六个应用源码文件和运行锁的字节哈希均与宿主机快照一致。`pip check` 通过，日志保留 `/.cache/pip` 不可写的警告。

容器使用默认启动配置、bridge 网络且无挂载，唯一映射为 `127.0.0.1:61086 → 8000/tcp`。首次就绪探测成功。宿主机执行一次原版冒烟脚本，退出 0，耗时 **1.003 秒**。**三十项真实 HTTP 检查全部通过，25 项返回 200，5 项返回 422。** 新增字典推导式样例在第 4 行报告一条 `PY_EXCEPT_CONTAINER_LITERAL`，级别为 `error`。

`docker stop -t 10` 退出 0，耗时 **0.810 秒**。容器自身退出码为 0，关闭日志完整，普通删除和残留查询通过。Windows 监听表确认端口已释放。验收期间 55 个项目文件的清单、大小和 SHA-256 一致。日志保存在项目外的 `RepoPilot-Day30-RuntimeHTTP-_is98x1m`。

这些本地结果绑定提交前工作区。四个 PR 冒烟请求只检查非法输入。

### Day 30 远程 CI 记录（功能提交）

功能提交 `abac04f5fabbc9533b16df6346311d6c12a24a8d` 已通过一次普通推送更新 `day4/github-api`，推送命令退出 0。代理在推送前的只读核对中遇到 TLS 握手错误，首次直连命令因自动审批超时未启动。重试直连后，核对远端父提交通过并完成推送。推送后通过 GitHub API 确认远端分支指向该完整 SHA。

`.github/workflows/backend-ci.yml` 由 `push` 触发。Run ID 为 `48360917147`，第 1 次运行，最终为 `completed / success`。运行的 `head_sha` 与功能提交一致，Backend checks 和 Docker checks 的所有步骤均成功。[Backend CI #53](https://github.com/tiezhi7/RepoPilot/actions/runs/48360917147)

| Backend checks | CI #53 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从 PyPI 按 Linux 开发锁安装 39 个包，使用 `--require-hashes --only-binary=:all:` |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，42 个文件符合格式要求，6 个源文件通过类型检查 |
| pytest | **3039 passed in 49.46s** |
| app 行覆盖率 | **979/980**，日志显示 99%。唯一未覆盖行为 `app/github_client.py:328`，`rules.py` 为 115/115 |

Docker checks 使用 Ubuntu 24.04.5 LTS、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。虚拟环境创建、严格安装运行锁和源码复制均实际执行，构建中的 `pip check` 通过。Build IID 与实际镜像 ID 一致，为 `sha256:83d59bf8a465bf1180ac4f045feb0295dc969d5533eb9ac0d15f76589836f4aa`。

容器配置核对通过，唯一宿主机端口映射为 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测成功。**三十项真实 HTTP 检查全部通过，25 项返回 200，5 项返回 422。** 多行字典推导式在第 4 行报告一条 `PY_EXCEPT_CONTAINER_LITERAL`，级别为 `error`。四个 PR 请求验证非法输入。

容器正常关闭，`Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。关闭日志完整，普通删除和残留查询通过。本地验收绑定提交前工作区，CI #53 绑定功能提交。有效 PR 实网、镜像发布和生产部署另行验收。

### Day 31 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `f3b49ba8a079114dbf842e3d58787a40c942a99d` 加六项工作区改动，共 55 个项目文件。规则实现前有 5 项测试复现漏报，另有 19 项通过。实现后 **266 项定向回归通过**，耗时 5.17 秒。旧冒烟脚本在 7 项新增断言上按预期失败。更新脚本后，五份定向回归 **383 项通过**，耗时 100.23 秒。首次定向回归命令因自动审批超时未启动，重试后完成。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包的版本匹配锁文件，pip 26.1.2 | 从本地缓存离线安装 39 个开发包，wheel 的版本及 SHA-256 逐项匹配锁文件，pip 26.1.2 |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，42 个文件符合格式要求，6 个源文件通过类型检查 | 全部通过，42 个文件符合格式要求，6 个源文件通过类型检查 |
| 全量 pytest | **3052 passed in 124.91s** | **3052 passed in 122.43s** |
| app 行覆盖率 | **959/960** | **985/986** |
| `rules.py` 行覆盖率 | 121/121 | 121/121 |

两边均未报告失败、跳过或测试警告。唯一未覆盖行是 `app/github_client.py:328`。Debian 开发容器只有回环接口，项目和 wheel 只读挂载，验收后容器已清理。日志保存在项目外的 `RepoPilot-Day31-Acceptance-1796889554336`。

运行镜像使用 Docker CLI/Engine 29.8.0 和 buildx 0.37.0 构建一次，退出码为 0，耗时 **92.756 秒**。依赖安装层命中缓存，源码复制层实际执行。Build IID 与保留的本地镜像 ID 一致，为 `sha256:94113c1de1895156f247178d3a582aa94e3085e5f43fdc71bae213970de727be`。

运行镜像为 Debian 12、Linux x86_64、glibc 2.36 和 CPython 3.12.16。服务在 `/app` 以 `10001:10001` 运行。23 个运行包逐项匹配锁文件，另有 pip 26.1.2。六个应用源码文件和运行锁的字节哈希均与宿主机快照一致。`pip check` 通过，日志保留 `/.cache/pip` 不可写的警告。

容器使用默认启动配置、bridge 网络且无挂载，唯一映射为 `127.0.0.1:60645 → 8000/tcp`。首次就绪探测成功。宿主机执行一次冒烟脚本，退出码为 0，耗时 **1.106 秒**。**三十一项真实 HTTP 检查全部通过，26 项返回 200，5 项返回 422。** 新增集合推导式样例在第 3 行报告一条 `PY_RAISE_CONTAINER_LITERAL`，级别为 `error`。

`docker stop -t 10` 退出码为 0，耗时 **0.737 秒**。容器自身退出码为 0，关闭日志完整，普通删除和残留查询通过。Windows 监听表确认端口已释放。验收期间 55 个项目文件的清单、大小和 SHA-256 一致。日志保存在项目外的 `RepoPilot-Day31-RuntimeHTTP-qcmsrnn4`。

四个 PR 冒烟请求只检查非法输入。

### Day 31 远程 CI 记录（功能提交）

推送前核对远端分支指向预期父提交。一次普通推送成功，将 `day4/github-api` 更新至 `9f13cc02d658a5d513de42acf116c9b3c97242a2`。推送后通过 GitHub API 核对远端分支的完整 SHA。

`.github/workflows/backend-ci.yml` 由 `push` 触发。Run ID 为 `48515924373`，第 1 次运行，最终为 `completed / success`。运行的 `head_sha` 与功能提交一致，Backend checks 和 Docker checks 的所有步骤均成功。[Backend CI #55](https://github.com/tiezhi7/RepoPilot/actions/runs/48515924373)

| Backend checks | CI #55 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从 PyPI 按 Linux 开发锁安装 39 个包，使用 `--require-hashes --only-binary=:all:` |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，42 个文件符合格式要求，6 个源文件通过类型检查 |
| pytest | **3052 passed in 34.74s**，没有报告跳过项或警告 |
| app 行覆盖率 | **985/986**，日志显示 99%。唯一未覆盖行为 `app/github_client.py:328`，`rules.py` 为 121/121 |

Docker checks 使用 Ubuntu 24.04.5 LTS、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。构建日志记录了虚拟环境创建、按运行锁严格安装和源码复制，镜像内 `pip check` 通过。Build IID 与实际镜像 ID 一致，为 `sha256:6a4590685e76bc6bb451eec84853aa180bd15f9399a448329c28740b0fda7cdc`。

容器配置核对通过，唯一宿主机端口映射为 `127.0.0.1:32768 → 8000/tcp`。前两次就绪探测连接重置，随后服务就绪。**三十一项真实 HTTP 检查全部通过，26 项返回 200，5 项返回 422。** 新增集合推导式样例在第 3 行报告一条 `PY_RAISE_CONTAINER_LITERAL`，级别为 `error`。四个 PR 请求验证非法输入。

容器正常关闭，`Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。关闭日志完整，普通删除和残留查询通过。本地验收绑定提交前工作区，CI #55 绑定功能提交。有效 PR 实网、镜像发布和生产部署分别验收。

### Day 32 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `03456a6cf63b237659b56a7d91a4e02bf8750a44` 加七项工作区改动，共 55 个项目文件。

- 实现前 **5 个用例复现漏报，19 个通过**。更新规则后，规则与审查器 **393 项定向回归通过**，耗时 0.98 秒。
- 源码和 PR 批量 API 的相关四份回归 **234 项通过**，耗时 2.27 秒。首轮卡在 Windows TestClient 初始化本机回环连接，已中止。经正常权限流程重跑后通过。PR 测试使用模拟传输，并阻断真实上游请求和 DNS。
- 原冒烟脚本在 **7 项**新断言上按预期失败。加入第 32 项后，五份定向回归 **404 项通过**，耗时 105.68 秒。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包的版本匹配锁文件，pip 26.1.2 | 从本地缓存离线安装 39 个开发包，wheel 的版本及 SHA-256 匹配，pip 26.1.2 |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，42 个文件符合格式要求，6 个源文件通过类型检查 | 全部通过，42 个文件符合格式要求，6 个源文件通过类型检查 |
| 全量 pytest | **3064 passed in 109.35s** | **3064 passed in 95.52s** |
| app 行覆盖率 | **965/966** | **991/992** |
| `rules.py` 行覆盖率 | 127/127 | 127/127 |

两边的覆盖率报告均显示 99%，唯一未覆盖的行是 `app/github_client.py:328`。本次统计行覆盖率。Debian 容器只有回环接口，项目和 wheel 缓存只读挂载。容器退出码为 0，自动删除和残留检查通过。两次全量验收日志保存在项目外。

Docker CLI/Engine 29.8.0 和 buildx 0.37.0 使用固定的 Debian 12 基础镜像执行一次运行镜像构建，退出码为 0，耗时 **89.026 秒**。依赖安装层命中缓存，源码复制层实际执行。Build IID 与本地镜像 ID 一致，为 `sha256:98edb63a9bb21d06a3adecf4b4e774e3df01d98e4013d30303e1dec74d52fd16`。

运行镜像使用 Debian 12、Linux x86_64、glibc 2.36 和 CPython 3.12.16。应用在 `/app` 以 `10001:10001` 运行。23 个运行包逐项匹配锁文件，另有 pip 26.1.2。六个应用源码文件和运行锁的字节哈希均与宿主机快照一致。`pip check` 通过，日志保留了 `/.cache/pip` 不可写的警告。

容器使用默认启动配置、bridge 网络且无挂载，唯一映射为 `127.0.0.1:62391 → 8000/tcp`。首次就绪探测成功。宿主机运行一次原版脚本，退出码为 0，耗时 **0.814 秒**。**三十二项真实 HTTP 检查全部通过，27 项返回 200，5 项返回 422。** 新增字典推导式样例在第 3 行报告一条 `PY_RAISE_CAUSE_CONTAINER_LITERAL`，级别为 `error`。四个 PR 请求验证非法输入。

`docker stop -t 10` 退出码为 0，耗时 **0.714 秒**。容器正常退出，退出码为 0，关闭日志完整，普通删除和残留查询通过。Windows 监听表确认端口释放。三批本地验收期间，55 个项目文件的清单、大小和 SHA-256 一致。

以上结果对应提交前工作区。功能提交的远程 CI 按其完整 SHA 单独验收。

### Day 32 远程 CI 记录（功能提交）

推送前核对远端分支指向预期父提交。一次普通推送成功，将 `day4/github-api` 更新至 `7dd1fa0cd4d7f2386890befc9c129fa21071b3d7`。推送后通过 GitHub API 核对远端分支的完整 SHA。

`.github/workflows/backend-ci.yml` 由 `push` 触发。Run ID 为 `48541762441`，第 1 次运行，最终为 `completed / success`。运行的 `head_sha` 与功能提交一致，Backend checks 和 Docker checks 的所有步骤均成功。[Backend CI #57](https://github.com/tiezhi7/RepoPilot/actions/runs/48541762441)

| Backend checks | CI #57 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从 PyPI 按 Linux 开发锁安装 39 个包，使用 `--require-hashes --only-binary=:all:` |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，42 个文件符合格式要求，6 个源文件通过类型检查 |
| pytest | **3064 passed in 36.09s**，没有报告跳过项或警告 |
| app 行覆盖率 | **991/992**，日志显示 99%。唯一未覆盖的行是 `app/github_client.py:328`，`rules.py` 为 127/127 |

Docker checks 使用 Ubuntu 24.04.5 LTS、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。构建日志记录了虚拟环境创建、按运行锁严格安装 23 个包和源码复制，镜像内 `pip check` 通过。Build IID 与实际镜像 ID 一致，为 `sha256:c5ce4109a0e2a52357b90ec14180757233c5b21e41505e0e4debe04a6105920c`。

容器配置核对通过，唯一宿主机端口映射为 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测成功。**三十二项真实 HTTP 检查全部通过，27 项返回 200，5 项返回 422。** 新增字典推导式样例在第 3 行报告一条 `PY_RAISE_CAUSE_CONTAINER_LITERAL`，级别为 `error`。四个 PR 请求验证非法输入。

容器正常关闭，`Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。关闭日志完整，普通删除和残留查询通过。本地验收绑定提交前工作区，CI #57 绑定功能提交。有效 PR 实网、镜像发布和生产部署需单独验收。

### Day 33 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `bdd657138a726515ec31c539cb6fb9e5cbe61600` 加八项工作区改动，含新增的规则测试文件，共 56 个项目文件。

- 实现前 **6 个用例复现漏报，9 个通过**。新增规则和响应枚举后，规则、审查器及源码 API 定向回归 **485 项通过**，耗时 1.73 秒。
- 接入两个 API 的新用例后，四份离线回归 **231 项通过**，耗时 3.35 秒。PR 用例使用模拟传输，并阻断真实上游请求和 DNS。
- 原冒烟脚本在 **7 项**新断言上按预期失败。加入第 33 项后，五份定向回归 **405 项通过**，耗时 101.39 秒。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包的版本匹配锁文件，pip 26.1.2 | 从本地缓存离线安装 39 个开发包，wheel 的版本及 SHA-256 匹配，pip 26.1.2 |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，43 个文件符合格式要求，6 个源文件通过类型检查 | 全部通过，43 个文件符合格式要求，6 个源文件通过类型检查 |
| 全量 pytest | **3085 passed in 112.70s** | **3085 passed in 90.21s** |
| app 行覆盖率 | **969/970** | **995/996** |
| `rules.py` 行覆盖率 | 131/131 | 131/131 |

两平台报告均显示 99% 行覆盖率，唯一未覆盖的行是 `app/github_client.py:328`。Debian 启动参数禁用了外部网络，并只读挂载项目和 wheel 缓存。容器内只发现回环接口，容器退出码为 0，自动删除和残留检查通过。镜像核对及容器启动的首次审批分别遇到传输中断和超时，经正常重试后完成。运行中的独立 `inspect` 因审批传输中断未执行。

Docker CLI/Engine 29.8.0 和 buildx 0.37.0 使用固定的 Debian 12 基础镜像完成一次运行镜像构建，退出码为 0，耗时 **98.245 秒**。首次审批传输中断时构建未启动。实际构建的依赖安装层命中缓存，源码复制层重新执行。Build IID 与本地镜像 ID 一致，为 `sha256:540693cbf4bd71fda6f89f2adbeb355e8fa941d769b73a8e29c31c8953229abd`。

运行镜像使用 Debian 12、Linux x86_64、glibc 2.36 和 CPython 3.12.16。应用在 `/app` 以 `10001:10001` 运行。23 个运行包逐项匹配锁文件，另有 pip 26.1.2。六个应用源码文件和运行锁的字节哈希均与宿主机快照一致。`pip check` 通过，日志保留了 `/.cache/pip` 不可写的警告。

容器使用默认启动配置、bridge 网络且无挂载，唯一映射为 `127.0.0.1:49373 → 8000/tcp`。首次就绪探测成功。宿主机运行一次原版脚本，退出码为 0，耗时 **0.843 秒**。**三十三项真实 HTTP 检查全部通过，28 项返回 200，5 项返回 422。** 新增的 `except*` 样例在第 4 行报告一条 `PY_EXCEPT_GENERATOR_EXPRESSION`，级别为 `error`。四个 PR 请求验证非法输入。

`docker stop -t 10` 退出码为 0，耗时 **0.647 秒**。容器正常退出，退出码为 0，关闭日志完整，普通删除和残留查询通过。Windows 监听表确认端口释放。三批本地验收期间，56 个项目文件的清单、大小和 SHA-256 一致。验收日志保存在项目外。

以上结果对应提交前工作区。功能提交的远程 CI 按其完整 SHA 单独验收。

### Day 33 远程 CI 记录（功能提交）

首次命令因 PowerShell 语法错误未执行 Git。修正后在本次 Git 进程中临时使用本机代理，先核对预期父提交，再执行一次普通推送。推送返回 `cannot lock ref`，退出码为 1。GitHub 报告远端分支当时已指向目标提交。

随后通过 GitHub API 确认远端 `day4/github-api` 的完整 SHA 为 `c962d2e2d3f0a4e93e052a53c6ff8bb117bba3dd`。本机远程跟踪引用当时仍显示 `ahead 1`，远端状态以实时查询为准。

`.github/workflows/backend-ci.yml` 由 `push` 触发。Run ID 为 `48622815397`，第 1 次运行，最终为 `completed / success`。运行的 `head_sha` 与功能提交一致，Backend checks 和 Docker checks 的所有步骤均成功。[Backend CI #59](https://github.com/tiezhi7/RepoPilot/actions/runs/48622815397)

| Backend checks | CI #59 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从 PyPI 按 Linux 开发锁安装 39 个包，使用 `--require-hashes --only-binary=:all:` |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，43 个文件符合格式要求，6 个源文件通过类型检查 |
| pytest | **3085 passed in 41.37s**，没有报告跳过项或警告 |
| app 行覆盖率 | **995/996**，日志显示 99%。唯一未覆盖的行是 `app/github_client.py:328`，`rules.py` 为 131/131 |

Docker checks 使用 Ubuntu 24.04.5 LTS、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。构建日志记录了虚拟环境创建、按运行锁严格安装 23 个包和源码复制，镜像内 `pip check` 通过。Build IID 与实际镜像 ID 一致，为 `sha256:29dd087458dcfd040ca73e8579314e6752706fccb1f8c0c6b52ac69a672b9d04`。

容器配置核对通过，唯一宿主机端口映射为 `127.0.0.1:32768 → 8000/tcp`。前两次就绪探测连接重置，随后服务就绪。**三十三项真实 HTTP 检查全部通过，28 项返回 200，5 项返回 422。** 新增 `except*` 样例在第 4 行报告一条 `PY_EXCEPT_GENERATOR_EXPRESSION`，级别为 `error`。四个 PR 请求验证非法输入。

容器正常关闭，`Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。关闭日志完整，普通删除和残留查询通过。本地验收绑定提交前工作区，CI #59 绑定功能提交。有效 PR 实网、镜像发布和生产部署需单独验收。

### Day 34 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `0ca152a08f612edf23ca5d4f5c7a735f6b17194b` 加八项工作区改动，共 57 个项目文件。以下结果来自文档更新前的实际运行。

- 新规则实现前 **6 个用例复现漏报，7 个通过**。实现后规则和审查器回归 **419 项通过**，原有两个离线 API 测试文件 **190 项通过**。首轮合并测试停在 TestClient 健康检查前，分开运行后通过。
- 加入源码和 PR 批量 API 的完整响应测试后，两个离线 API 文件 **192 项通过**，耗时 2.25 秒。首次自动审批超时时测试进程未启动。
- 冒烟脚本更新前，**7 项**定向断言复现旧脚本漏检。更新后，冒烟脚本及两个 API 的回归 **370 项通过**，耗时 110.70 秒。首次回归审批超时时命令未启动。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用项目内锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包的版本匹配 Windows 开发锁，pip 26.1.2 | 用哈希匹配的本地 wheel 安装 39 个开发包及 pip 26.1.2 |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，44 个文件符合格式要求，6 个源文件通过类型检查 | 全部通过，44 个文件符合格式要求，6 个源文件通过类型检查 |
| 全量 pytest | **3103 passed in 121.76s** | **3103 passed in 106.36s** |
| app 行覆盖率 | **973/974** | **999/1000** |
| `rules.py` 行覆盖率 | 135/135 | 135/135 |

两平台的报告均显示 99%，唯一未覆盖的行是 `app/github_client.py:328`。本次统计行覆盖率。Debian 容器全程断网，只读挂载源码快照和 wheel，容器内只有回环接口。核对了 46 份输入文件的大小和 SHA-256。首次 Docker 只读查询审批超时，重试成功。开发容器退出码为 0，普通删除和残留检查通过。

Docker CLI/Engine 29.8.0 和 buildx 0.37.0 使用固定 Debian 12 基础镜像完成一次本机运行镜像构建，耗时 **97.277 秒**，退出码为 0。虚拟环境和依赖安装层命中缓存，应用源码复制层实际执行。Build IID 和保留的本机镜像 ID 均为 `sha256:66ff20ece0b28daaa57480f2166b01380936712b98928ddaa6471f8267f1ac79`。

运行镜像使用 Debian 12、Linux x86_64、glibc 2.36 和 CPython 3.12.16。应用在 `/app` 以 `10001:10001` 运行，解释器位于 `/opt/venv`。23 个运行包逐项匹配运行锁，另有 pip 26.1.2。六个应用源码文件和运行锁的字节哈希均与宿主机快照一致。`pip check` 通过，并保留 `/.cache/pip` 不可写的警告。

容器使用镜像默认启动配置、bridge 网络且无挂载。唯一映射为 `127.0.0.1:58582 → 8000/tcp`。原版脚本实际运行一次，耗时 **1.048 秒**，退出码为 0，首次就绪探测成功。**三十四项真实 HTTP 检查通过，29 项返回 200，5 项返回 422。** 新增样例在第 3 行报告一条 `PY_RAISE_GENERATOR_EXPRESSION`，级别为 `error`。四个 PR 请求验证非法输入。

`docker stop -t 10` 退出码为 0，耗时 **0.779 秒**。容器正常退出，关闭日志完整。普通删除和残留查询通过，Windows 监听表确认端口释放。三次本地验收期间，57 个项目文件的清单、大小和 SHA-256 一致。验收日志保存在项目外。

以上结果覆盖两套锁定开发环境及本机回环 HTTP。功能提交的 CI 验收见下节。

### Day 34 远程 CI 记录（功能提交）

功能提交 `c6b3f9b3ab46b459b8c9b9499129a9f87f1f6f96` 的直接父提交是 `0ca152a08f612edf23ca5d4f5c7a735f6b17194b`。首次通过本机代理普通推送时，Git 报告 `schannel: server closed abruptly (missing close_notify)`，退出码为 128。远端查询确认分支仍在父提交。随后进程级 HTTP/1.1 尝试在 `ls-remote` 阶段收到 `Empty reply from server`，推送命令未启动。

Git 直连核对父提交后，使用同一个完整 refspec 普通推送，退出码为 0。GitHub 查询随后确认远端 `day4/github-api` 指向上述功能提交。代理和 HTTP 版本设置只对相应 Git 进程生效。

`.github/workflows/backend-ci.yml` 由 `push` 触发，Run ID 为 `48829681445`，第 1 次运行，最终状态为 `completed / success`。远端分支、本地 HEAD 和 CI 的 `head_sha` 一致。Backend checks 和 Docker checks 的所有步骤均成功。[Backend CI #61](https://github.com/tiezhi7/RepoPilot/actions/runs/48829681445)

| Backend checks | CI #61 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从 PyPI 按 Linux 开发锁安装 39 个包，使用 `--require-hashes --only-binary=:all:` |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，44 个文件符合格式要求，6 个源文件通过类型检查 |
| pytest | **3103 passed in 44.51s** |
| app 行覆盖率 | **999/1000**，日志显示 99%。唯一未覆盖处为 `app/github_client.py:328`，`rules.py` 为 135/135 |

Docker checks 使用 Ubuntu 24.04.5 LTS、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。构建日志确认虚拟环境创建、按运行锁严格安装 23 个包以及复制源码均实际执行。镜像内 `pip check` 通过，Build IID 与实际镜像 ID 一致，为 `sha256:889a0bbf59e19db45418ad6716acddf3e52b06f478698d9e70d5a017f5e6e616`。

容器配置核对通过，唯一宿主机端口映射为 `127.0.0.1:32768 → 8000/tcp`。第一次就绪探测连接重置，第二次成功。**三十四项真实回环 HTTP 检查全部通过，29 项返回 200，5 项返回 422。** 新增用例在第 3 行报告一条 `PY_RAISE_GENERATOR_EXPRESSION`，级别为 `error`。四个 PR 请求验证非法输入。

容器正常退出，`Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。关闭日志完整，普通删除及残留检查通过。CI 查询曾遇到连接器传输错误，运行状态通过 GitHub 公开 API 核实，随后读到了两个 job 的日志。有效 PR 实网、镜像发布和生产部署需单独验收。

### Day 35 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `bded1376d20e299c3538b3fb81357e6a9f1cbd80` 加九项工作区改动，共 58 个项目文件。以下结果来自文档更新前的实际运行。

- 新规则实现前，**7 个用例复现漏报，7 个边界用例通过**。实现后，规则和审查器测试 **431 项通过**，两个离线 API 文件 **192 项通过**。
- 补上源码审查和 PR 批量审查的完整响应后，两个离线 API 文件 **194 项通过**，耗时 2.59 秒。
- 旧冒烟脚本在 **7 个定向用例**中出现预期失败。加入第 35 项后，这些用例纳入 Windows 全量回归。四个错误响应均在 `python -O` 下被拒绝。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用项目内锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包的版本匹配 Windows 开发锁，pip 26.1.2 | 按哈希从本地 wheel 安装 39 个开发包及 pip 26.1.2 |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，45 个文件符合格式要求，6 个源文件通过类型检查 | 全部通过，45 个文件符合格式要求，6 个源文件通过类型检查 |
| 全量 pytest | **3121 passed in 119.65s** | **3121 passed in 75.78s** |
| app 行覆盖率 | **977/978** | **1003/1004** |
| `rules.py` 行覆盖率 | 139/139 | 139/139 |

两平台报告均显示 99% 行覆盖率，唯一未覆盖处是 `app/github_client.py:328`。Debian 验收前启动了 Docker Desktop 的 Linux 引擎。首次容器启动审批超时，重试后完成验收。实际容器全程断网，只读挂载源码快照和 wheel，核对了 47 份输入文件的大小和 SHA-256。开发容器以退出码 0 正常退出并删除。

Docker CLI/Engine 29.8.0 和 buildx 0.37.0 使用固定 Debian 12 基础镜像构建一次运行镜像，耗时 **92.795 秒**，退出码为 0。依赖层命中缓存，应用源码复制层实际执行。Build IID 与保留的本机镜像 ID 一致，为 `sha256:b8340590cd08709bf86d0f407a5f93a978b7506f3fa88a0cdc7940e46c20ed07`。

运行镜像使用 Debian 12、Linux x86_64、glibc 2.36 和 CPython 3.12.16，应用以 `10001:10001` 运行。23 个运行包匹配锁文件，另有 pip 26.1.2。六个应用源码文件和运行锁的哈希与宿主机一致。`pip check` 通过，日志记录了 `/.cache/pip` 不可写的警告。

容器采用默认启动配置和 bridge 网络，唯一映射为 `127.0.0.1:59831 → 8000/tcp`。原版冒烟脚本运行一次，耗时 **0.753 秒**，首次就绪探测成功。**三十五项真实 HTTP 检查通过，30 项返回 200，5 项返回 422。** 新增样例在第 3 行报告一条 `PY_RAISE_CAUSE_GENERATOR_EXPRESSION`，级别为 `error`。四个 PR 请求验证非法输入。

`docker stop -t 10` 退出码为 0，耗时 **0.590 秒**。容器正常退出，关闭日志完整，普通删除和残留查询通过。Windows 监听表确认端口释放。三次本地验收期间，58 个项目文件的清单、大小和 SHA-256 一致。验收日志保存在项目外。

### Day 35 远程 CI 记录（功能提交）

功能提交 `92ac04db67f22271cb3ea5aa1d59577ed186754e` 的直接父提交是 `bded1376d20e299c3538b3fb81357e6a9f1cbd80`。推送前通过 GitHub 确认远端已包含该父提交，因此这一轮只推送了 Day 35 的一个提交。使用本机已启用的回环代理完成一次普通推送，退出码为 0。代理配置只对相应 Git 命令生效。

`.github/workflows/backend-ci.yml` 由 `push` 触发，Run ID 为 `49142117528`，最终状态为 `completed / success`。远端 `day4/github-api`、本地 HEAD 及两个 job 日志记录的检出 SHA 一致。Backend checks 和 Docker checks 的所有步骤均成功。[Backend CI #63](https://github.com/tiezhi7/RepoPilot/actions/runs/49142117528)

| Backend checks | CI #63 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从 PyPI 按 Linux 开发锁安装 39 个包，使用 `--require-hashes --only-binary=:all:` |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，45 个文件符合格式要求，6 个源文件通过类型检查 |
| pytest | **3121 passed in 48.75s** |
| app 行覆盖率 | **1003/1004**，日志显示 99%。唯一未覆盖处为 `app/github_client.py:328`，`rules.py` 为 139/139 |

Docker checks 使用 Ubuntu 24.04.5 LTS、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。构建创建了虚拟环境，按 Linux 运行锁安装了 23 个包并复制了源码，镜像内 `pip check` 通过。Build IID 与实际镜像 ID 一致，为 `sha256:bdd2499a2881d6383934204125e6d29dd7ca121383a4cea35f866b78735de9bb`。

容器配置核对通过，唯一端口映射为 `127.0.0.1:32768 → 8000/tcp`。前两次就绪探测连接被重置，第三次成功。**三十五项真实回环 HTTP 检查全部通过，30 项返回 200，5 项返回 422。** 新增用例在第 3 行报告一条 `PY_RAISE_CAUSE_GENERATOR_EXPRESSION`，级别为 `error`。四个 PR 请求验证非法输入。

容器正常退出，`Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。关闭日志完整，普通删除及残留检查通过。有效 PR 经服务访问、镜像发布和生产部署需单独验收。

### Day 36 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `5c9ab3ebb2e2d009d6674ef123e93efd6cc5a167` 加八项工作区改动，共 59 个项目文件。以下为文档更新前的实际结果。

- 规则接入前，**7 个用例复现漏报，5 个边界用例通过**。接入后，新增 **12 项规则测试**、规则和审查器及两份 API 的 **636 项测试**均通过。OpenAPI 枚举断言同步加入了新编号。
- 补齐源码审查与 PR 批量审查的完整响应后，两份离线 API 测试 **196 项通过**，耗时 2.34 秒。
- 旧冒烟脚本在 **7 个定向用例**中出现预期失败。补上新检查后，模拟回环服务上的 **186 项测试通过**，耗时 128.62 秒。四个错误响应在 `python -O` 下均被拒绝。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用项目内锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包匹配 Windows 开发锁，pip 26.1.2 | 按 SHA-256 从本地 wheel 安装 39 个开发包及 pip 26.1.2 |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，46 个文件符合格式要求，6 个源文件通过类型检查 | 全部通过，46 个文件符合格式要求，6 个源文件通过类型检查 |
| 全量 pytest | **3138 passed in 137.05s** | **3138 passed in 79.60s** |
| app 行覆盖率 | **981/982** | **1007/1008** |
| `rules.py` 行覆盖率 | 143/143 | 143/143 |

两个平台的行覆盖率报告均显示 99%，唯一未覆盖处是 `app/github_client.py:328`。Windows 临时 JSON 和 JUnit 文件在进程退出后无法重新读取，结果依据本次终端输出。Debian 容器只保留 `lo` 回环接口，源码快照和 wheel 目录以只读方式挂载，核对了 55 个输入文件。开发容器以退出码 0 退出并删除。覆盖率 JSON 首次读取时遇到空键，调整解析方式后核对通过。

Docker CLI/Engine 29.8.0 和 buildx 0.37.0 使用固定 Debian 12 基础镜像构建一次运行镜像，耗时 **99.433 秒**，退出码为 0。依赖层命中缓存，源码复制层实际执行。Build IID 与保留的本机镜像 ID 一致，为 `sha256:3eb2786dea908e794f07a597397d6009388f4873bea9e933d83b948517f52811`。

运行镜像为 Debian 12、Linux x86_64、glibc 2.36 和 CPython 3.12.16，应用以 `10001:10001` 运行。23 个运行包匹配锁文件，另有 pip 26.1.2。六个源码文件及运行锁的哈希与宿主机一致。`pip check` 通过，保留了 `/.cache/pip` 不可写的警告。

容器使用镜像默认配置和 bridge 网络，无挂载。唯一端口映射为 `127.0.0.1:56412 → 8000/tcp`。原版冒烟脚本实际运行一次，耗时 **0.868 秒**，首次就绪探测通过。**三十六项真实回环 HTTP 检查通过，31 项返回 200，5 项返回 422。** 新增样例在第 3 行报告一条 `PY_RAISE_FSTRING`，级别为 `error`。四个 PR 请求验证非法输入。

`docker stop -t 10` 退出码为 0，耗时 **0.741 秒**。关闭日志完整，容器自身退出码为 0。普通删除及残留检查通过，Windows 监听表确认端口已释放。三项本地验收期间，59 个项目文件的清单、大小及 SHA-256 一致。功能提交的远程 CI 见下一节。

### Day 36 远程 CI 记录（功能提交）

功能提交 `4217ec1d4309db2db459f36eaa52578508f2ff77` 的直接父提交是 `5c9ab3ebb2e2d009d6674ef123e93efd6cc5a167`。推送前核对远端分支已指向父提交。通过本机回环代理完成一次普通推送，退出码为 0，代理设置只对相应的 Git 命令生效。首次 GitHub 连接器查询遇到传输错误，重查成功。

`.github/workflows/backend-ci.yml` 由 `push` 触发，Run ID 为 `49258812942`，最终状态为 `completed / success`。远端 `day4/github-api`、本地 HEAD 和两个 job 日志中的检出 SHA 一致。Backend checks 和 Docker checks 的所有步骤均成功。[Backend CI #65](https://github.com/tiezhi7/RepoPilot/actions/runs/49258812942)

| Backend checks | CI #65 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从 PyPI 按 Linux 开发锁安装 39 个包，使用 `--require-hashes --only-binary=:all:` |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，46 个文件符合格式要求，6 个源文件通过类型检查 |
| pytest | **3138 passed in 39.72s** |
| app 行覆盖率 | **1007/1008**，日志显示 99%。唯一未覆盖处为 `app/github_client.py:328`，`rules.py` 为 143/143 |

Docker checks 使用 Ubuntu 24.04.5 LTS、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。虚拟环境创建、按运行锁安装 23 个包及源码复制均实际执行。`pip check` 通过，Build IID 与实际镜像 ID 一致，为 `sha256:839d435455a706facb24ae6714568b9917d82c35699667fa4f6f6c477c4a123b`。

容器配置核对通过，唯一端口映射为 `127.0.0.1:32768 → 8000/tcp`。前两次就绪探测连接重置，第三次成功。**三十六项真实回环 HTTP 检查全部通过，31 项返回 200，5 项返回 422。** 新增用例在第 3 行报告一条 `PY_RAISE_FSTRING`，级别为 `error`。四个 PR 请求验证非法输入。

容器正常退出，`Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。关闭日志完整，普通删除和残留检查通过。有效 PR 经服务访问、镜像发布和生产部署需单独验收。

### Day 37 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `8d9e29be3bbcf064f7a71d151c3c134753c4aeff` 加九项工作区改动，共 60 个项目文件。以下结果来自文档更新前的实际运行。

- 接入规则前，**8 个用例复现漏报，6 个边界用例通过**。接入后，新增 **14 项规则用例**全部通过，规则、审查器及两份 API 测试共 **650 项通过**。
- 增加源码审查及 PR 批量审查的完整响应后，两份离线 API 测试共 **198 项通过**，耗时 2.40 秒。
- 旧冒烟脚本在 **7 个定向用例**中出现预期失败。更新后，模拟回环服务上的 **190 项测试通过**，耗时 132.37 秒。四个错误响应在 `python -O` 下均被拒绝。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用项目内锁定虚拟环境 | CPython 3.12.16，断网容器中新建虚拟环境 |
| 依赖 | 39 个开发包匹配 Windows 开发锁，pip 26.1.2 | 按 SHA-256 从本地 wheel 安装 39 个开发包及 pip 26.1.2 |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，47 个文件符合格式要求，6 个源文件通过类型检查 | 全部通过，47 个文件符合格式要求，6 个源文件通过类型检查 |
| 全量 pytest | **3156 passed in 155.22s** | **3156 passed in 70.30s** |
| app 行覆盖率 | **985/986** | **1011/1012** |
| `rules.py` 行覆盖率 | 147/147 | 147/147 |

两个平台的报告均显示 99% 行覆盖率，唯一未覆盖处是 `app/github_client.py:328`。Windows 的覆盖率和 JUnit 结果在进程退出前核对，临时文件随后无法重新读取。Debian 验收的首次命令因 PowerShell 转义错误未启动容器。修正后完成一次实际验收。容器只有 `lo` 回环接口，源码和 wheel 目录以只读方式挂载，核对了 56 个输入文件。开发容器以退出码 0 退出并删除。

运行镜像的首次审批超时，构建命令未启动。重试后，Docker CLI/Engine 29.8.0 和 buildx 0.37.0 成功构建一次，耗时 **104.520 秒**。依赖安装层命中缓存，源码复制层实际执行。Build IID 与保留的本机镜像 ID 一致，为 `sha256:04a335a8986b7952d2f88ddc4fea4584cdce0ea505b26766b6ba0d00f10bd2c6`。

第一次容器验收引用了错误的探针路径，在发出 HTTP 请求前中止。`docker stop -t 10` 返回 0，容器自身退出码为 137，日志没有关闭完成记录。该容器已删除并确认端口释放。修正探针后复用同一镜像，完整验收只执行了一次构建和一次 HTTP 冒烟。

运行镜像为 Debian 12、Linux x86_64、glibc 2.36 和 CPython 3.12.16，应用以 `10001:10001` 运行。23 个运行包匹配运行锁，另有 pip 26.1.2。镜像内六个 Python 源码文件及运行锁的哈希与宿主机一致。`pip check` 通过，保留了 `/.cache/pip` 不可写的警告。

复验容器使用镜像默认配置及 bridge 网络，无挂载。唯一映射为 `127.0.0.1:63670 → 8000/tcp`。首次就绪探测通过，冒烟耗时 **0.802 秒**。**三十七项真实回环 HTTP 检查通过，32 项返回 200，5 项返回 422。** 新增样例在第 3 行报告一条 `PY_RAISE_CAUSE_FSTRING`，级别为 `error`。四个 PR 请求验证非法输入。

复验容器的 `docker stop -t 10` 退出码为 0，耗时 **0.682 秒**。容器自身也以退出码 0 退出，有完整的关闭日志。普通删除、残留查询和 Windows 端口释放检查均通过。三项本地验收前后，60 个项目文件的清单、大小和 SHA-256 一致。功能提交的远程 CI 见下一节。

### Day 37 远程 CI 记录（功能提交）

功能提交 `4b2be9e738c11f3e8a3cee1e6131a98f3b761da4` 的直接父提交是 `8d9e29be3bbcf064f7a71d151c3c134753c4aeff`。推送前确认远端分支指向父提交。通过本机回环代理完成一次普通推送，退出码为 0。OpenSSL 后端和证书校验设置只对本次 Git 进程生效。

`.github/workflows/backend-ci.yml` 由 `push` 触发，Run ID 为 `49445913071`，最终状态为 `completed / success`。远端 `day4/github-api`、本地 HEAD 和两个 job 日志中的检出 SHA 一致。Backend checks 和 Docker checks 的所有步骤均成功。[Backend CI #67](https://github.com/tiezhi7/RepoPilot/actions/runs/49445913071)

| Backend checks | CI #67 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从 PyPI 按 Linux 开发锁安装 39 个包，使用 `--require-hashes --only-binary=:all:` |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，47 个文件符合格式要求，6 个源文件通过类型检查 |
| pytest | **3156 passed in 41.23s** |
| app 行覆盖率 | **1011/1012**，日志显示 99%。唯一未覆盖处为 `app/github_client.py:328`，`rules.py` 为 147/147 |

Docker checks 使用 Ubuntu 24.04.5 LTS、Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。虚拟环境创建、按运行锁安装 23 个包及源码复制均实际执行。`pip check` 通过，Build IID 与实际镜像 ID 一致，为 `sha256:228466ca37bcadf849137785d02abb96f9a77be4fd24029922f52240ee93d38c`。

容器配置核对通过，唯一端口映射为 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测通过。**三十七项真实回环 HTTP 检查全部通过，32 项返回 200，5 项返回 422。** 新增用例在第 3 行报告一条 `PY_RAISE_CAUSE_FSTRING`，级别为 `error`。四个 PR 请求验证非法输入。

容器正常退出，`Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。关闭日志完整，普通删除和残留检查通过。有效 PR 经服务访问、镜像发布和生产部署需单独验收。

### Day 38 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 的 HEAD `e545b239e244934ab8f3b76f0cd48348fcb88c30` 加文档更新前的七项工作区改动，共 61 个项目文件。以下结果均来自先前实际运行。

- 接入规则前，10 项用例复现漏报，9 项边界用例通过。接入后，19 项新规则用例全部通过，规则、审查器和 API 回归共 671 项通过。
- 加入源码与 PR 批量接口的响应核对后，两份离线 API 测试共 **200 项通过**，耗时 2.39 秒。批量测试先确认四个上游响应全部关闭，再检查三份源码的独立结果。
- 冒烟脚本更新前，7 项定向测试按预期失败。更新后，模拟回环服务上的 **194 项测试通过**，耗时 137.15 秒。四个反例核对脚本在 `python -O` 下也会拒绝漏报、错误的规则编号、级别或行号。

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 环境 | CPython 3.14.6，复用锁定虚拟环境 | CPython 3.12.16，断网容器内新建虚拟环境 |
| 依赖 | 39 个开发包匹配 Windows 开发锁，pip 26.1.2 | 从本地 wheel 按固定哈希安装 39 个开发包及 pip 26.1.2 |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，48 个文件符合格式，6 个源文件通过类型检查 | 全部通过，48 个文件符合格式，6 个源文件通过类型检查 |
| 全量 pytest | **3181 passed in 146.56s** | **3181 passed in 81.87s** |
| `app` 行覆盖率 | **989/990（99.90%）** | **1015/1016（99.90%）** |
| `rules.py` 行覆盖率 | 151/151 | 151/151 |

两个平台均无失败、跳过或测试警告，唯一未覆盖处是 `app/github_client.py:328`。覆盖率表按实际行数计算，终端报告显示整数 99%。Windows 的 JUnit 与覆盖率数据在进程退出前读取。Debian 容器只有 `lo` 接口，源码快照和 wheel 目录只读挂载，核对了 57 个后端输入文件。开发容器以退出码 0 退出并删除。

Docker CLI/Engine 29.8.0 与 buildx 0.37.0 构建运行镜像一次，耗时 **97.000 秒**。虚拟环境和依赖安装层命中缓存，应用源码复制层实际执行。Build IID 与保留的本机镜像 ID 一致，为 `sha256:56ba4f1d914d6115b73516abaf560294db7efff6a4592e60072e36ea82f0d85d`。

运行容器使用镜像默认 CMD 和 Entrypoint、bridge 网络和 `/app` 工作目录，无挂载。镜像内为 Debian 12、Linux x86_64、glibc 2.36 和 CPython 3.12.16，虚拟环境位于 `/opt/venv`，UID/GID 为 `10001:10001`。23 个运行包匹配锁文件，另有 pip 26.1.2。六个源码文件及运行锁的哈希与主机快照一致。`pip check` 通过，保留 `/.cache/pip` 不可写的警告。

唯一端口映射为 `127.0.0.1:51284 → 8000/tcp`。首次就绪探测通过，原版冒烟脚本运行一次，耗时 **0.900 秒**。**三十八项真实回环 HTTP 检查全部通过，33 项返回 200，5 项返回 422。** 新增 `except*` 样例在第 4 行报告一条 `PY_EXCEPT_FSTRING`，级别为 `error`。四个 PR 请求验证非法输入。

`docker stop -t 10` 返回 0，耗时 **0.667 秒**。服务记录了完整关闭日志，容器以退出码 0 退出，普通删除及 Windows 监听表检查均通过。三项本地验收前后，61 个项目文件的集合、大小和 SHA-256 一致。功能提交的远程 CI 见下一节。

### Day 38 远程 CI 记录（功能提交）

功能提交 `1ecd2635e42360338fa9957b45ce36546db72007` 的直接父提交是 `e545b239e244934ab8f3b76f0cd48348fcb88c30`。首次审批超时，Git 进程尚未启动。审批重试通过后，普通推送执行一次，退出码为 0。

推送到 `day4/github-api` 后，`push` 事件触发 `.github/workflows/backend-ci.yml`，Run ID 为 `49561848494`。本地 HEAD、当时的远端分支和两个任务检出的 SHA 均与上述功能提交一致。工作流状态为 `completed / success`，Backend checks 与 Docker checks 的所有步骤均通过。[Backend CI #69](https://github.com/tiezhi7/RepoPilot/actions/runs/49561848494)

| Backend checks | CI #69 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立虚拟环境 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从 PyPI 按 Linux 开发锁安装 39 个包，启用 `--require-hashes --only-binary=:all:` |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，48 个文件符合格式要求，6 个源文件通过类型检查 |
| pytest | **3181 passed in 41.84s** |
| `app` 行覆盖率 | **1015/1016（约 99.90%）**，日志显示 99%。唯一未覆盖处为 `app/github_client.py:328`，`rules.py` 为 151/151 |

Docker checks 在 Ubuntu 24.04.5 LTS 上使用 Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。构建日志确认创建了虚拟环境、按 Linux 运行锁安装了 23 个包并复制了源码。`pip check` 通过。构建输出的镜像 ID 与运行器核对的镜像 ID 一致，均为 `sha256:53a20ced5047855b316348f91ba807b576c9c2dabd621f81b85ba11f4abfd938`。

容器配置核对通过，唯一端口映射为 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测成功。**三十八项真实回环 HTTP 检查全部通过，33 项返回 200，5 项返回预期的 422。** 多行 `except*` 样例返回 200，脚本核对了第 4 行的一条 `PY_EXCEPT_FSTRING`，级别为 `error`。四个 PR 请求只验证了非法输入。

容器停止后状态为 `exited`，`ExitCode=0`、`OOMKilled=false`。日志记录了应用关闭和服务进程退出，普通删除及残留检查通过。

### Day 39 本地实现与验收记录（提交前版本）

本地验收基于 `day4/github-api` 的 `9e226a0cecaa3c64ddeeed9ae417864f76fd082f` 加六项未提交改动，涉及规则、冒烟脚本和四份测试。以下结果来自功能提交前的工作区。提交后的 CI #71 结果单独记录在下一节。

#### 从漏报到接口验证

- 旧实现运行更新后的规则测试时，11 项失败、23 项通过。修复后 34 项全部通过，24 个设计样例均符合预期。规则、审查器及相关接口回归先通过 688 项，补充三个接口用例后通过 691 项。
- 源码接口在第 5、6、7、7 行依次返回四条问题，第 6 行的 `None` 仍由 `PY_EXCEPT_LITERAL` 报告。PR 批量接口用模拟的 GitHub 响应验证三个文件各自返回 2、1、0 条问题，并核对响应与客户端关闭。
- 更新冒烟脚本前，三个成功流程测试和七个反例测试都在旧脚本上失败。更新后，回环模拟服务上的 **201 项测试通过**，耗时 165.35 秒。七个反例验证 `python -O` 下也能拒绝全部漏报、漏掉第二条、计数与列表不符、错误编号、错误级别、错误行号和行号逆序。
- 进程内辅助核对首次在 `TestClient` 退出上下文后的关闭断言处失败。显式调用 `close()` 后复核通过，接口返回 HTTP 200，问题行号为 5 和 6。

#### 两个平台的全量检查

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 解释器 | CPython 3.14.6，复用项目虚拟环境 | CPython 3.12.16，断网容器内新建虚拟环境 |
| 依赖 | 39 个开发包版本匹配 Windows 开发锁，另有 pip 26.1.2 | 从本地 wheel 安装 39 个开发包及 pip 26.1.2，逐包核对版本与哈希 |
| `pip check`、Ruff、格式检查、mypy | 全部通过，48 个文件符合格式，6 个源文件通过类型检查 | 全部通过，48 个文件符合格式，6 个源文件通过类型检查 |
| 全量 pytest | **3206 passed in 168.92s** | **3206 passed in 92.94s** |
| `app` 行覆盖率 | **991/992（99.90%）** | **1017/1018（99.90%）** |
| `rules.py` 行覆盖率 | 153/153 | 153/153 |

两边均无失败、错误、跳过或测试警告。唯一未覆盖处仍是 `app/github_client.py:328`。表中百分比按实际行数计算，终端显示整数 99%。未收集分支覆盖率。Debian 开发容器仅启用回环接口 `lo`，以只读方式挂载源码副本和安装包，核对了 57 个后端文件和 40 个 wheel，退出码为 0，随后普通删除。

#### Docker 运行镜像与本机 HTTP

Docker CLI 和 Engine 均为 29.8.0，buildx 为 0.37.0。构建一次，耗时 **96.045 秒**。虚拟环境、运行锁复制和依赖安装层命中缓存，应用源码复制层实际执行。构建输出与本地镜像检查得到相同的镜像 ID，镜像已保留。

```text
sha256:d1a5e93c969b07f0ee62960b4c904004d4a3e0e80ac8fcb318b66454acb0cbbf
```

容器使用默认启动命令、用户 `10001:10001`、工作目录 `/app` 和 bridge 网络，无挂载。容器内为 Debian 12、x86_64、glibc 2.36、CPython 3.12.16。`/opt/venv` 中 23 个运行包与 Linux 运行锁逐项匹配，锁外仅有 pip 26.1.2。六个源码文件和运行锁的哈希与宿主机一致。`pip check` 通过，并保留了非 root 用户无法写入 `/.cache/pip`、pip 自动禁用缓存的警告。

Windows 宿主机通过唯一映射 `127.0.0.1:55194 → 8000/tcp` 运行一次冒烟脚本，耗时 **0.980 秒**，首次就绪探测成功。**39 项真实 HTTP 检查全部通过**，其中 34 项返回 200，空 `code` 和四项非法 PR 输入返回 422。服务端的 39 条访问记录与请求方法、路径和状态码逐项一致。元组样例在第 5、6 行各报告一条 `PY_EXCEPT_FSTRING` 错误。

`docker stop -t 10` 返回 0，耗时 **0.659 秒**。服务记录了完整关闭日志，容器状态为 `exited`、`ExitCode=0`、`OOMKilled=false`。普通删除后未发现残留，Windows 监听表确认原端口已释放。三个验收阶段前后，61 个项目文件的集合、大小和 SHA-256 均一致。本机验收未覆盖有效 GitHub 上游查询、镜像发布或生产部署。

### Day 39 远程 CI 记录（功能提交）

[功能提交 `108be83a97f1eb5134cc3a1642511f461964b336`](https://github.com/tiezhi7/RepoPilot/commit/108be83a97f1eb5134cc3a1642511f461964b336) 的直接父提交是 `9e226a0cecaa3c64ddeeed9ae417864f76fd082f`。向 `day4/github-api` 普通推送一次，Git 退出码为 0。推送时的本地 HEAD、推送后的远端分支、工作流的 `head_sha` 和两个任务检出的提交一致。

`push` 事件触发了 `.github/workflows/backend-ci.yml`。[Backend CI #71](https://github.com/tiezhi7/RepoPilot/actions/runs/49764595093) 的 Run ID 为 `49764595093`，第 1 次运行即完成，结果为 `completed / success`。Backend checks 和 Docker checks 的所有步骤均通过。

| Backend checks | CI #71 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立虚拟环境 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从 PyPI 按 Linux 开发锁安装 39 个包，启用 `--require-hashes --only-binary=:all:` |
| `pip check`、Ruff、格式检查和 mypy | 全部通过，48 个文件符合格式要求，6 个源文件通过类型检查 |
| pytest | **3206 passed in 54.04s** |
| `app` 行覆盖率 | **1017/1018（约 99.90%）**，日志显示 99%。唯一未覆盖处为 `app/github_client.py:328`，`rules.py` 为 153/153。未收集分支覆盖率 |

Docker checks 在 Ubuntu 24.04.5 LTS 上使用 Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。构建时创建了虚拟环境，按 Linux 运行锁安装了 23 个包，执行了 `pip check` 并复制了应用源码。构建输出与运行器核对的镜像 ID 一致，均为 `sha256:ab6573bf8f20895fe9ad8bc5728425b446a1b1ebd272f569cc8be0bc601fe787`。

容器配置核对通过，唯一端口映射为 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测遇到连接重置，随后探测成功。**39 项真实回环 HTTP 检查全部通过**，其中 34 项返回 200，空 `code` 和四项非法 PR 输入按预期返回 422。第 13 项检查确认异常类型元组中的两个 f-string 分别在第 5、6 行触发 `PY_EXCEPT_FSTRING`，级别均为 `error`。

容器停止后状态为 `exited`，`ExitCode=0`、`OOMKilled=false`。日志记录了应用关闭和服务进程退出，普通删除及残留检查通过。此次 CI 未通过容器发起有效的 GitHub 上游查询，也未发布镜像或执行生产部署。

### Day 40 本地实现与验收记录（提交前版本）

本地验收基于 `day4/github-api` 的 `bbaad3bd2e97aa3bad1280693c0389a6f351bc68` 加七项未提交改动，涉及规则、冒烟脚本和五份测试。该提交本身不含 Day 40 功能。以下保留提交前的验收结果，功能提交的 CI #73 结果见下一节。

#### 规则与接口

- 源码接口分别用 `except` 和 `except*` 验证混合元组。第 5 行按顺序报告列表、常量 `None`、f-string 和集合推导式，第 6 行再报告字典。列表里的 f-string 不会额外产生一条异常类型错误。
- PR 批量接口使用模拟的 GitHub 响应。三个文件各返回 2、1、0 条问题，第一个文件的问题在第 4、5 行，第二个文件的问题在第 3 行。测试还核对文件顺序，并确认四个上游响应和客户端均已关闭。
- 冒烟脚本新增八个错误响应样例。在 `python -O` 下，全部漏报、少报第二条、多报一条、计数与列表不符、规则编号错误、级别错误、第二条行号错误或两条顺序颠倒，都会让脚本失败并停止后续请求。

#### 两个平台的全量检查

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 锁定开发环境 | CPython 3.14.6，开发锁中的 39 个包 | CPython 3.12.16，开发锁中的 39 个包 |
| 全量 pytest | **3235 passed in 164.36s** | **3235 passed in 81.45s** |
| `app` 行覆盖率 | **987/988（99.90%）** | **1013/1014（99.90%）** |
| `rules.py` 行覆盖率 | 149/149 | 149/149 |

两个平台唯一未覆盖的行都是 `app/github_client.py:328`。表中的百分比按已覆盖行数与可执行行数计算，未收集分支覆盖率。

Debian 开发容器仅启用回环接口 `lo`，从本地 wheel 在新虚拟环境中安装依赖。安装包哈希核对、`pip check`、Ruff 和格式检查均通过，48 个文件符合格式，mypy 检查的 6 个源文件均通过。容器退出码为 0，随后普通删除。

#### Docker 运行镜像与本机 HTTP

Docker CLI 和 Engine 均为 29.8.0，buildx 为 0.37.0。构建一次，耗时 **89.296 秒**。虚拟环境、运行锁复制和依赖安装层命中缓存，应用源码复制层重新执行。构建输出与本地镜像检查得到相同的镜像 ID，镜像已保留。

```text
sha256:ad3bb96fa99e3de6ee932479672c9a8702b987a045f363704c26479acfad74ca
```

容器使用默认启动命令、用户 `10001:10001`、工作目录 `/app` 和 bridge 网络，无挂载。容器内为 Debian 12、x86_64、glibc 2.36、CPython 3.12.16。`/opt/venv` 中的 23 个运行包逐项匹配 Linux 运行锁，锁外仅有 pip 26.1.2。六个源码文件和运行锁的 SHA-256 均与宿主机一致。`pip check` 通过，同时提示非 root 用户无法写入 `/.cache/pip`，pip 已自动禁用缓存。

Windows 宿主机用 CPython 3.14.6 经唯一映射 `127.0.0.1:49775 → 8000/tcp` 运行一次原版脚本，耗时 **1.135 秒**，首次就绪探测成功。**40 项真实 HTTP 检查全部通过**。35 项返回 200，空 `code` 和四项非法 PR 输入返回 422。第 16 项在第 5、6 行各报告一条 `PY_EXCEPT_CONTAINER_LITERAL` 错误。服务端共记录 40 个请求，状态码顺序与脚本输出一致。

`docker stop -t 10` 退出码为 0，耗时 **0.650 秒**。日志确认应用和服务进程均已关闭。容器状态为 `exited`、`ExitCode=0`、`OOMKilled=false`。普通删除后未发现残留，Windows 监听表确认端口 49775 已释放。验收前后 61 个项目文件的清单、大小和 SHA-256 均一致。

本地验收仅覆盖上述开发环境和本机容器链路。当时尚未提交或推送 Day 40 改动，也未通过容器查询有效的 GitHub 上游数据、发布镜像或执行生产部署。

### Day 40 远程 CI 记录（功能提交）

[功能提交 `cb3101d3f116e03caaf4f9bd897146688a3bb47a`](https://github.com/tiezhi7/RepoPilot/commit/cb3101d3f116e03caaf4f9bd897146688a3bb47a) 的直接父提交是 `bbaad3bd2e97aa3bad1280693c0389a6f351bc68`。向 `day4/github-api` 普通推送一次，Git 退出码为 0。推送前后的 `git ls-remote` 查询确认，远端分支从父提交前进到功能提交。这三条 Git 命令临时使用 Windows 已启用的本机代理，未修改持久配置。

`push` 事件触发了 `.github/workflows/backend-ci.yml`。[Backend CI #73](https://github.com/tiezhi7/RepoPilot/actions/runs/50056957404) 的 Run ID 为 `50056957404`，第 1 次运行结果为 `completed / success`。Backend checks 的 14 个步骤和 Docker checks 的 11 个步骤均成功。推送时的本地 HEAD、推送后的远端分支、工作流的 `head_sha` 和两个任务检出的提交完全一致。

GitHub 连接器查询期间曾发生传输错误。随后成功取得运行详情和两个任务的完整日志，未重复推送或重跑 CI。

#### Backend checks

| 检查 | CI #73 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、Python 3.12.16 x64，独立虚拟环境 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从 PyPI 使用 `--require-hashes --only-binary=:all:` 安装 39 个包，版本逐项匹配 Linux 开发锁 |
| 依赖与代码检查 | `pip check` 和 Ruff 均通过，48 个文件符合格式要求，mypy 检查的 6 个源文件均通过 |
| pytest | **3235 passed in 59.69s**，未报告跳过项或测试警告 |
| `app` 行覆盖率 | **1013/1014（约 99.90%）**，终端显示 99%。唯一未覆盖处为 `app/github_client.py:328`。`rules.py` 为 149/149，未收集分支覆盖率 |

#### Docker checks

Ubuntu 24.04.5 LTS 运行器使用 Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。构建日志记录了虚拟环境创建、依赖安装和应用源码复制。23 个运行包的版本逐项匹配 Linux 运行锁，镜像构建中的 `pip check` 通过。构建输出和运行器核对的镜像 ID 均为 `sha256:dd378b19a138b0e902ffaa2facc3f0f2ace3491cc9df2b0185d53e1f772bf8eb`。

容器归属和配置核对通过。容器沿用镜像的启动命令、用户 `10001:10001` 和工作目录 `/app`，无挂载，唯一端口映射为 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测遇到连接重置，第二次成功。

**40 项真实回环 HTTP 检查全部通过**，其中 35 项返回 200，空 `code` 和四项非法 PR 输入按预期返回 422。第 16 项确认异常类型元组里的列表字面量和集合推导式分别在第 5、6 行触发 `PY_EXCEPT_CONTAINER_LITERAL`，两条问题的级别均为 `error`。

停止后容器状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。日志确认应用关闭和服务进程退出，普通删除及残留检查均通过。`ExitCode=0` 是容器自身的退出码，日志未单独打印 `docker stop` 的数值退出码。

CI #73 只验证上述功能提交。此次容器冒烟未发起有效的 GitHub 上游查询，工作流未发布镜像或执行生产部署。

### Day 41 本地实现与验收记录（提交前版本）

本地验收基于 `day4/github-api` 分支的 `c63e0f03fb5f17e66e4ef6e88ed111bd022b8cea` 加六项未提交改动，包括规则、冒烟脚本和四份测试。该提交本身只记录 Day 40 的 CI 结果。以下保留提交前的本地验收结果，功能提交的 CI #75 结果见下一节。

#### 规则与接口

- 扩展规则前，生成器规则测试中 9 项失败、19 项通过。将生成器检查并入异常类型元素检查后，28 项全部通过。原有的直接写法仍只报告一次。
- 源码接口分别用 `except` 和 `except*` 验证混合元组。第 5 行依次报告常量、生成器表达式、f-string 和列表，列表内部的生成器不重复报告。另一条生成器错误定位到第 6 行。
- PR 批量接口用模拟的 GitHub 响应验证三个文件。第一个文件报告第 4、5 行，第二个文件报告第 3 行，第三个文件中的生成器位于函数参数和星号展开处，结果为零问题。文件顺序、源码输入、四个上游响应及客户端关闭情况均通过检查。
- 冒烟脚本新增八个错误响应样例。在 `python -O` 下，全部漏报、少报第二条、多报一条、计数与列表不符、规则编号错误、级别错误、第二条行号错误或顺序颠倒，都会让脚本以退出码 1 停止，后续请求不再发送。

#### 两个平台的全量检查

| 检查 | Windows AMD64 | Debian 12 / Linux AMD64 |
| --- | --- | --- |
| 开发环境 | CPython 3.14.6，复用项目虚拟环境 | CPython 3.12.16，新建容器内虚拟环境 |
| 全量 pytest | **3259 passed in 172.07s** | **3259 passed in 85.65s** |
| `app` 行覆盖率 | **985/986（99.90%）** | **1011/1012（99.90%）** |
| `rules.py` 行覆盖率 | 147/147 | 147/147 |

两个环境都使用 pip 26.1.2，其余 39 个包的版本逐项匹配各自的开发锁。`pip check` 和 Ruff 均通过，48 个文件符合格式，mypy 检查的 6 个源文件均通过。两次 pytest 均无失败、错误或跳过项，未报告测试警告。

两个平台唯一未覆盖的行都是 `app/github_client.py:328`。表中百分比按已覆盖行数与可执行行数计算，未收集分支覆盖率。

Linux 开发容器只有回环接口 `lo`。挂载的后端快照和本地 wheel 均为只读，安装前后核对了版本和 SHA-256。容器退出码为 0，普通删除后确认无残留。宿主机首次读取覆盖率 JSON 时，PowerShell 因空字段名解析失败，改用 `ConvertFrom-Json -AsHashtable` 后核对通过，未重跑测试。

#### Docker 运行镜像与本机 HTTP

Docker CLI 和 Engine 均为 29.8.0，buildx 为 0.37.0。构建一次，耗时 **90.379 秒**。虚拟环境、运行锁复制和依赖安装层命中缓存，应用源码复制层重新执行。构建输出的镜像 ID 与本地检查结果一致，镜像已保留。

```text
sha256:42f7ff117e4a9cc2bfcfe086145ed503e9078d8b42f2f385b0c35a8f6ab4212a
```

容器使用镜像默认启动命令，用户为 `10001:10001`，工作目录为 `/app`，使用 bridge 网络且无挂载。容器内为 Debian 12、x86_64、glibc 2.36、CPython 3.12.16。`/opt/venv` 中的 23 个包逐项匹配 Linux 运行锁，锁外仅有 pip 26.1.2。六个源码文件及运行锁的 SHA-256 均与宿主机一致。`pip check` 通过，同时提示非 root 用户无法写入 `/.cache/pip`，pip 已自动禁用缓存。

Windows 宿主机使用 CPython 3.14.6，通过唯一端口映射 `127.0.0.1:60432 → 8000/tcp` 运行一次仓库原版脚本，耗时 **1.255 秒**，首次就绪探测成功。**41 项真实 HTTP 检查全部通过**。36 项返回 200，空 `code` 和四项非法 PR 输入按预期返回 422。第 18 项在第 5、6 行各报告一条级别为 `error` 的 `PY_EXCEPT_GENERATOR_EXPRESSION`。服务端记录的 41 个请求与脚本预期的顺序和状态码一致。

`docker stop -t 10` 退出码为 0，耗时 **0.793 秒**。日志显示应用和服务进程均已关闭。容器状态为 `exited`、`Running=false`、`ExitCode=0`、`OOMKilled=false`。普通删除后确认无容器残留，Windows 监听表确认端口 60432 已释放。验收前后 61 个项目文件的清单、大小和 SHA-256 均一致。

以上结果限于两个本地开发环境和 Windows 经 Docker Desktop 访问本机容器的链路。当时尚未提交或推送 Day 41 改动，也未通过容器查询有效的 GitHub 上游数据，未发布镜像或执行生产部署。

### Day 41 远程 CI 记录（功能提交）

[功能提交 `bab43e3f078f110148388e5b664691cbf44e7d04`](https://github.com/tiezhi7/RepoPilot/commit/bab43e3f078f110148388e5b664691cbf44e7d04) 的直接父提交是 `c63e0f03fb5f17e66e4ef6e88ed111bd022b8cea`。推送前，`git ls-remote` 和 GitHub 连接器均确认远端 `day4/github-api` 位于父提交。普通推送一次，Git 退出码为 0。推送后的远端分支、本地 HEAD、工作流的 `head_sha` 和两个任务检出的提交均为该功能提交。

2026-12-18，`push` 事件触发 `.github/workflows/backend-ci.yml`。[Backend CI #75](https://github.com/tiezhi7/RepoPilot/actions/runs/50246903652) 的 Run ID 为 `50246903652`，第 1 次运行结果为 `completed / success`。Backend checks 的 14 个步骤和 Docker checks 的 11 个步骤全部成功。

#### [Backend checks](https://github.com/tiezhi7/RepoPilot/actions/runs/50246903652/job/154972615079)

| 检查 | CI #75 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、Python 3.12.16 x64，独立虚拟环境 `backend/.venv`，pip 26.1.2 |
| 依赖安装 | 从 PyPI 使用 `--require-hashes --only-binary=:all:` 安装 39 个包，日志中的版本逐项匹配 Linux 开发锁 |
| 依赖与代码检查 | `pip check` 和 Ruff 通过，48 个文件符合格式要求，mypy 检查的 6 个源文件均通过 |
| pytest | **3259 passed in 67.20s**，未报告跳过项或测试警告 |
| `app` 行覆盖率 | **1011/1012（约 99.90%）**，终端显示 99%。唯一未覆盖处为 `app/github_client.py:328`。`rules.py` 为 147/147，未收集分支覆盖率 |

#### [Docker checks](https://github.com/tiezhi7/RepoPilot/actions/runs/50246903652/job/154972615327)

Ubuntu 24.04.5 LTS 运行器使用 Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。构建日志记录了虚拟环境创建、依赖安装和应用源码复制。23 个包的版本逐项匹配 Linux 运行锁，镜像构建中的 `pip check` 通过。构建输出和运行器核对的镜像 ID 均为 `sha256:f39bc70b5b455b859ad3993c996be977279781d56f977abbd1915f322e13d35c`。

容器沿用镜像的默认启动命令、用户 `10001:10001` 和工作目录 `/app`，无挂载，唯一端口映射为 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测成功。

**41 项真实回环 HTTP 检查全部通过**，其中 36 项返回 200，空 `code` 和四项非法 PR 输入按预期返回 422。第 18 项确认异常类型元组中的两个生成器表达式分别在第 5、6 行触发 `PY_EXCEPT_GENERATOR_EXPRESSION`，级别均为 `error`。

停止后容器状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。日志确认应用关闭和服务进程退出，普通删除及残留检查通过。`ExitCode=0` 是容器自身的退出码，日志未单独打印 `docker stop` 的数值退出码。

CI #75 只验证上述功能提交。此次容器冒烟未查询有效的 GitHub 上游数据，工作流未发布镜像或执行生产部署。

### Day 42 本地实现与验收记录（提交前版本）

本地验收基于 `day4/github-api` 分支的 `7da6aa4936f78a5730f72564574e071b09165bb9` 加六项未提交改动，涉及 `rules.py`、`smoke_http.py` 和四份测试。该提交本身只同步了 Day 41 的 CI 记录。本节汇总此前的本地结果，更新 README 时未重跑验收。

#### 规则与接口

- 27 项规则测试覆盖两种捕获语法、单元素元组、同一行多次命中、混合元素顺序及源码不执行。例如 `[C or D]` 作为元组元素时，容器规则报告列表，布尔表达式规则不深入列表。
- 源码接口对 `except` 和 `except*` 使用相同的混合样例。第 4 行依次返回布尔表达式警告、常量错误和布尔表达式警告。另两条警告分别定位到第 6 行的元组元素和第 11 行的下一个异常处理器。
- PR 批量接口使用模拟的 GitHub 响应。三个文件分别返回 2、1、0 条警告，前两个文件分别定位到第 4、6 行和第 3 行。第三个文件中的布尔表达式只出现在嵌套元组、调用参数或展开项中。
- 冒烟脚本的 227 项测试通过。新增的 10 个反例在 `python -O` 下检查漏报、多报、数量不一致、规则编号或级别错误、行号错误及顺序颠倒。脚本遇到这些响应时均在第 10 项退出，退出码为 1。

#### 两个平台的全量检查

| 检查 | Windows AMD64 | Debian 12 x86_64 |
| --- | ---: | ---: |
| CPython | 3.14.6 | 3.12.16 |
| 全量 pytest | **3286 passed in 193.82s** | **3286 passed in 89.42s** |
| `app` 行覆盖率 | **990/991（99.90%）** | **1016/1017（99.90%）** |
| `rules.py` 行覆盖率 | 152/152 | 152/152 |

两个环境均使用 pip 26.1.2，其余 39 个包的版本逐项匹配各自的开发锁。两次 pytest 均无失败、错误或跳过项，未报告测试警告。唯一未覆盖的行均为 `app/github_client.py:328`。表中百分比按已覆盖行数除以可执行行数计算，保留两位小数。两次均未收集分支覆盖率。

Windows 复用 `backend/.venv`。Debian 开发容器只有回环接口 `lo`，后端快照和本地 wheel 均以只读方式挂载。在容器中新建虚拟环境，离线安装并核对版本与哈希。`pip check` 和 Ruff 均通过，48 个文件符合格式，mypy 检查的 6 个源文件均通过。开发容器退出码为 0，普通删除后确认无残留。

#### Docker 运行镜像与本机 HTTP

Docker CLI 和 Engine 均为 29.8.0，buildx 为 0.37.0。构建一次，耗时 **92.956 秒**。虚拟环境、运行锁复制和依赖安装层命中缓存，应用源码复制层重新执行。构建输出与本地镜像检查得到的完整 ID 一致，镜像已保留。

```text
sha256:4b2adce5e481c8c5911817b61d07c584d1a5966a3d9d718d45df144695facb99
```

运行容器使用镜像默认启动命令，用户为 `10001:10001`，工作目录为 `/app`，使用 bridge 网络且无挂载。容器内为 Debian 12、x86_64、glibc 2.36、CPython 3.12.16。`/opt/venv` 中 23 个包的版本逐项匹配 Linux 运行锁，锁外只有 pip 26.1.2。六个源码文件及运行锁的 SHA-256 均与宿主机一致。`pip check` 通过，同时提示非 root 用户无法写入 `/.cache/pip`，pip 自动禁用了缓存。

Windows 宿主机使用 CPython 3.14.6，通过唯一端口映射 `127.0.0.1:60068 → 8000/tcp` 运行一次仓库原版脚本，耗时 **1.576 秒**，首次就绪探测成功。**42 项真实 HTTP 检查全部通过**。37 项返回 200，空 `code` 和四项非法 PR 输入按预期返回 422。第 9 项仍在第 3 行报告一条警告。第 10 项在第 5、7 行各报告一条 `PY_EXCEPT_BOOLEAN_OPERATOR` 警告。服务日志中的 42 个请求与预期顺序和状态码一致。

`docker stop -t 10` 退出码为 0，耗时 **0.801 秒**。日志确认应用和服务进程均已关闭。容器状态为 `exited`、`Running=false`、`ExitCode=0`、`OOMKilled=false`。普通删除后确认无容器残留，Windows TCP 监听表确认端口 60068 已释放。容器验收前后 61 个项目文件的清单、大小和 SHA-256 均一致。

以上结果只覆盖两个本地开发环境和 Windows 经 Docker Desktop 访问本机容器的链路。验收时 Day 42 的改动尚未提交或推送。当时未通过容器查询有效的 GitHub 上游数据，未发布镜像或执行生产部署。功能提交的远程验收结果见下一节。

### Day 42 远程 CI 记录（功能提交）

[功能提交 `ab22b57b044c622aaf02ff52aa6b000fe0c686fd`](https://github.com/tiezhi7/RepoPilot/commit/ab22b57b044c622aaf02ff52aa6b000fe0c686fd) 的直接父提交为 `7da6aa4936f78a5730f72564574e071b09165bb9`。推送前，`git ls-remote` 和 GitHub 连接器均确认远端 `day4/github-api` 位于父提交。Git 仅为本次查询和推送临时使用 Windows 已启用的本机代理。普通推送一次，退出码为 0。推送后的远端分支、本地 HEAD、工作流的 `head_sha` 和两个任务检出的提交均为上述功能提交。

北京时间 2026-12-19，`push` 事件触发 `.github/workflows/backend-ci.yml`。[Backend CI #77](https://github.com/tiezhi7/RepoPilot/actions/runs/50364259017) 的 Run ID 为 `50364259017`，第 1 次运行结果为 `completed / success`。Backend checks 的 14 个步骤和 Docker checks 的 11 个步骤全部成功。读取日志时连接器曾短暂中断，恢复后取得两份日志，未重复推送或重跑 CI。

#### [Backend checks](https://github.com/tiezhi7/RepoPilot/actions/runs/50364259017/job/155374086235)

| 检查 | CI #77 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立虚拟环境 `backend/.venv`，pip 26.1.2 |
| 开发依赖 | 使用 `--require-hashes --only-binary=:all:` 从 PyPI 安装 39 个包，安装日志中的版本逐项匹配 Linux 开发锁 |
| 依赖与代码检查 | `pip check` 和 Ruff 通过，48 个文件符合格式要求，mypy 检查的 6 个源文件均通过 |
| pytest | **3286 passed in 49.01s**，未报告跳过项或测试警告 |
| `app` 行覆盖率 | **1016/1017（约 99.90%）**，终端显示 99%。唯一未覆盖处为 `app/github_client.py:328`。`rules.py` 为 152/152，未收集分支覆盖率 |

#### [Docker checks](https://github.com/tiezhi7/RepoPilot/actions/runs/50364259017/job/155374086653)

Ubuntu 24.04.5 LTS 运行器使用 Docker CLI/Engine 28.0.4、buildx 0.39.1 和宿主机 Python 3.12.16。构建日志记录了创建虚拟环境、安装运行依赖和复制应用源码的过程。23 个包的版本逐项匹配 Linux 运行锁，构建中的 `pip check` 通过。构建输出的镜像 ID 与运行器检查到的 ID 一致，均为 `sha256:3499f43ff70dded4d8d0699ed5edfe6095f71727818eafecd79167e8cb4f3440`。

容器沿用镜像的默认启动命令、用户 `10001:10001` 和工作目录 `/app`，使用 bridge 网络且无挂载。唯一端口映射为 `127.0.0.1:32768 → 8000/tcp`，首次就绪探测成功。

**42 项真实回环 HTTP 检查全部通过**。37 项返回 200，空 `code` 和四项非法 PR 输入按预期返回 422。第 9 项确认直接写法仍在第 3 行报告一条警告。第 10 项确认异常类型元组中的 `or` 和 `and` 表达式分别在第 5、7 行触发 `PY_EXCEPT_BOOLEAN_OPERATOR`，级别均为 `warning`。请求顺序和状态码与本机容器验收记录一致。

停止后容器状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。日志确认应用关闭和服务进程退出，普通删除及残留检查通过。`ExitCode=0` 是容器自身的退出码，日志未单独打印 `docker stop` 的数值退出码。

CI #77 只验证上述功能提交。工作流未通过容器查询有效的 GitHub 上游数据，未发布镜像或执行生产部署。后续文档提交需要按其自身的完整 SHA 核对 CI。

### Day 43 本地实现与验收记录（提交前版本）

验收基线为 `day4/github-api` 分支的 `625797d34a8a8614f285a56248a62dea275f825e` 加六项未提交改动，涉及 `rules.py`、`smoke_http.py` 和四份测试。该提交本身只记录 Day 42 的 CI 结果。以下数据来自 Day 43 前六批，随后更新 README 时未重跑验收。

#### 规则与接口

- 修改规则前，19 项测试复现漏报。修改后，异常类型字面量的 59 项测试全部通过，包含该文件的 10 份相关测试共 346 项通过。
- 源码接口用 `except` 和 `except*` 分别验证混合样例。两次都返回五条问题，行号依次为 3、6、6、6、7。第 6 行按书写顺序返回数字错误、布尔表达式警告、数字错误。
- PR 批量接口使用模拟的 GitHub 响应。三个文件分别报告 1、2、0 条问题。测试核对了一次 PR 查询、三次按指定提交读取文件以及资源关闭。两份接口测试共 215 项通过。
- 用新测试检查旧版 42 项脚本时，14 项按预期失败。更新脚本后，238 项测试全部通过，其中 11 个新增反例验证 `python -O` 下仍能发现漏报、多报、计数不一致、规则编号或级别错误、行号及顺序错误。脚本遇到这些错误响应时均在第 13 项以退出码 1 停止。
- 定向检查时，mypy 使用 `NUL` 作为缓存目录曾报内部错误，改用项目外的临时目录后通过。接口和冒烟测试中的换行排版也已调整并通过 Ruff 格式检查。

#### 两个平台的全量检查

| 检查 | Windows AMD64 | Debian 12 x86_64 |
| --- | ---: | ---: |
| CPython | 3.14.6 | 3.12.16 |
| 全量 pytest | **3329 passed in 206.65s** | **3329 passed in 106.27s** |
| `app` 行覆盖率 | **992/993（99.90%）** | **1018/1019（99.90%）** |
| `rules.py` 行覆盖率 | 154/154 | 154/154 |

两个环境均使用 pip 26.1.2，另外 39 个包的版本逐项匹配各自的开发锁。`pip check` 和 Ruff 检查均通过，48 个文件符合格式，mypy 检查的 6 个源文件均通过。两次 pytest 都运行了 41 份测试文件，无失败、错误或跳过项，未报告测试警告。唯一未覆盖的行均为 `app/github_client.py:328`。表中百分比按已覆盖行数除以可执行行数计算，保留两位小数。两次均未收集分支覆盖率。

Windows 复用 `backend/.venv`。准备 Linux 安装包时，首次读取的 pip 元数据无法解析为 JSON。随后用 `pip download` 从官方 PyPI 下载，期间出现 TLS 连接中断，自动重试后完成。39 个开发包的 SHA-256 均与 Linux 开发锁一致，pip 引导包单独核对。

Debian 开发容器只启用回环接口 `lo`，只读挂载后端快照、安装包和验收材料。在全新虚拟环境中离线安装后，再次核对了版本、来源和哈希。容器退出码为 0，普通删除后确认无残留。

#### Docker 运行镜像与本机 HTTP

Docker CLI 和 Engine 均为 29.8.0，buildx 为 0.37.0。构建一次，耗时 **95.253 秒**。虚拟环境、运行锁复制和依赖安装层命中缓存，应用源码复制层重新执行。构建输出与本地镜像检查得到的完整 ID 一致，镜像已保留。

```text
sha256:f20985a69360fe16152f77eefdba249c36c3f7e191b99bdf181dbeaecce6b38e
```

运行容器保留镜像默认启动命令，用户为 `10001:10001`，工作目录为 `/app`，使用 bridge 网络且无挂载。容器内为 Debian 12、x86_64、glibc 2.36、CPython 3.12.16。`/opt/venv` 中 23 个包的版本逐项匹配 Linux 运行锁，锁外只有 pip 26.1.2。六个源码文件及运行锁的 SHA-256 均与宿主机一致。`pip check` 通过，同时提示非 root 用户无法写入 `/.cache/pip`，pip 自动禁用了缓存。

Windows 宿主机用 CPython 3.14.6 经唯一映射 `127.0.0.1:59240 → 8000/tcp` 运行一次仓库原版脚本，耗时 **1.019 秒**，首次就绪探测成功。**43 项真实 HTTP 检查全部通过**。服务日志中的 43 个请求与预期顺序和状态码一致。38 项返回 200，空 `code` 和四项非法 PR 输入按预期返回 422。第 13 项确认第 3、8、9 行各有一条 `PY_EXCEPT_LITERAL` 错误。

`docker stop -t 10` 退出码为 0，耗时 **0.924 秒**。日志确认应用和服务进程均已关闭。容器状态为 `exited`、`Running=false`、`ExitCode=0`、`OOMKilled=false`。普通删除后确认无容器残留，Windows TCP 监听表确认端口 59240 已释放。容器验收前后 61 个项目文件的清单、大小和 SHA-256 均一致。

以上结果只覆盖两个本地开发环境和 Windows 经 Docker Desktop 访问本机容器的链路。本次未通过容器查询有效的 GitHub 上游数据，未发布镜像或执行生产部署。

### Day 43 远程 CI 记录（功能提交）

[Backend CI #79](https://github.com/tiezhi7/RepoPilot/actions/runs/50498643253) 验证了[功能提交 `0cecf0584c0f3aac8cc27691d2d64234286cbbe7`](https://github.com/tiezhi7/RepoPilot/commit/0cecf0584c0f3aac8cc27691d2d64234286cbbe7)。北京时间 2026-12-19，`day4/github-api` 分支的 `push` 事件触发 `.github/workflows/backend-ci.yml`。Run ID 为 `50498643253`，第 1 次运行结果为 `completed / success`。Backend checks 的 14 个步骤和 Docker checks 的 11 个步骤全部成功。

首次普通推送临时使用 Windows 已启用的本机代理，TLS 握手失败，Git 退出码为 1。随后 GitHub 连接器查询一度中断。直连执行 `git ls-remote` 确认远端仍在父提交 `625797d34a8a8614f285a56248a62dea275f825e` 后，直连重试普通推送成功，退出码为 0。未修改持久代理配置，握手失败的根因仍未确定。推送后核对了远端分支、本地 HEAD、工作流的 `head_sha` 和两个任务实际检出的提交，五处均指向上述功能提交。

#### [Backend checks](https://github.com/tiezhi7/RepoPilot/actions/runs/50498643253/job/155816801850)

| 检查 | CI #79 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立虚拟环境 `backend/.venv`，pip 26.1.2 |
| 开发依赖 | 从 PyPI 使用 `--require-hashes --only-binary=:all:` 安装 39 个包，安装日志中的版本逐项匹配 Linux 开发锁 |
| 依赖与代码检查 | `pip check` 和 Ruff 通过，48 个文件符合格式要求，mypy 检查的 6 个源文件均通过 |
| pytest | **3329 passed in 66.27s**，未报告跳过项或测试警告 |
| `app` 行覆盖率 | **1018/1019（约 99.90%）**，终端显示 99%。唯一未覆盖处为 `app/github_client.py:328`。`rules.py` 为 154/154，未收集分支覆盖率 |

#### [Docker checks](https://github.com/tiezhi7/RepoPilot/actions/runs/50498643253/job/155816802032)

Ubuntu 24.04.5 LTS 运行器使用 Docker CLI 和 Engine 28.0.4、buildx 0.39.1 及宿主机 Python 3.12.16。构建日志记录了创建虚拟环境、安装运行依赖和复制应用源码的过程。安装的 23 个包逐项匹配 Linux 运行锁，`pip check` 通过。构建输出和运行器检查得到的镜像 ID 均为 `sha256:4dd7467a5fc095dc8efa81e1d9292e248ceb5c2a7cbd336f2ef3ee557a220ab3`。

容器沿用镜像的默认启动命令、用户 `10001:10001` 和工作目录 `/app`，使用 bridge 网络且无挂载。唯一端口映射为 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测遇到连接重置，第二次成功。重试不计入检查项数。

**43 项真实回环 HTTP 检查全部通过**。38 项返回 200，空 `code` 和四项非法 PR 输入按预期返回 422。第 13 项向 `POST /api/v1/reviews` 提交带符号数字样例，返回 200。脚本确认恰好三条 `PY_EXCEPT_LITERAL` 错误，行号依次为 3、8、9。最后一条定位到第 9 行的负号，第 4 行的 `recover(+4)` 未触发错误。

停止后容器状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。日志确认应用关闭和服务进程退出，普通删除及残留检查通过。`ExitCode=0` 是容器自身的退出码，日志未单独打印 `docker stop` 的数值退出码。

CI #79 只验证上述功能提交。工作流未通过容器查询有效的 GitHub 上游数据，未发布镜像或执行生产部署。后续文档提交需按自身的完整 SHA 核对 CI。

### Day 44 本地实现与验收记录（提交前版本）

以下结果来自 Day 44 前六批。验收时使用 `day4/github-api` 分支的 `dfecd6e20e274a5cd9fc54a0f6c619dda0617316` 加六项未提交改动，涉及 `rules.py`、`smoke_http.py` 和四份测试。该 HEAD 只记录 Day 43 的 CI 结果。第七批仅更新 README，未重跑以下验收。

#### 规则与接口

- 修改规则前，9 项测试复现了直接抛出带符号数字的漏报。修复后，`test_raise_literal_rule.py` 的 33 项测试全部通过，相关规则回归共 579 项通过。
- 源码接口用例在第 7 行写了 `raise +2.5 from "cause"`，因此共返回四条问题，行号依次为 2、6、7、7。第 7 行先报告 `PY_RAISE_LITERAL`，再报告 `PY_RAISE_CAUSE_LITERAL`。容器冒烟样例省略了 `from "cause"`，预期只有三条问题。
- PR 批量接口使用模拟上游。三个文件分别报告 1、2、0 条问题，测试也核对了一次 PR 查询、三次按指定提交读取文件和资源关闭。两份接口测试共 217 项通过。
- 用新测试检查旧版 43 项脚本时，14 项按预期失败。更新脚本后，249 项测试通过。其中 11 个反例确认即使使用 `python -O`，脚本仍能识别数量、规则编号、级别、行号或顺序错误，并在第 23 项以退出码 1 停止。冒烟测试文件首次格式检查未通过，调整排版后通过。

#### 两个平台的全量检查

| 检查 | Windows AMD64 | Debian 12 x86_64 |
| --- | ---: | ---: |
| CPython | 3.14.6 | 3.12.16 |
| 全量 pytest | **3359 passed in 195.45s** | **3359 passed in 102.99s** |
| `app` 行覆盖率 | **994/995（99.90%）** | **1020/1021（99.90%）** |
| `rules.py` 行覆盖率 | 156/156 | 156/156 |

Windows 复用 `backend/.venv`。Debian 开发容器仅启用回环接口 `lo`，在全新虚拟环境中从本地 wheel 离线安装，核对了版本、来源和哈希。验收结束后已删除该容器并确认无残留。

两个环境均使用 pip 26.1.2，另有 39 个包的版本逐项匹配各自的开发锁。`pip check` 和 Ruff 检查通过，48 个文件符合格式，mypy 检查的 6 个源文件均通过。两次 pytest 均运行了 41 份测试文件，无失败、错误或跳过项。唯一未覆盖的行均为 `app/github_client.py:328`。表中百分比按已覆盖行数除以可执行行数计算，保留两位小数。两次均未收集分支覆盖率。

#### Docker 运行镜像与本机 HTTP

Docker CLI 和 Engine 均为 29.8.0，buildx 为 0.37.0。构建一次，耗时 **96.076 秒**。虚拟环境、运行锁复制和依赖安装层命中缓存，应用源码复制层重新执行。构建输出与本地镜像检查得到的完整 ID 一致，镜像已保留。

```text
sha256:a6cdbc53d9263c2d5275e07ef6c778b13f251c38f4efd551bd013293a6d6eb9c
```

运行容器沿用镜像默认命令，使用 bridge 网络，无挂载。用户为 `10001:10001`，工作目录为 `/app`。容器内为 Debian 12、x86_64、glibc 2.36、CPython 3.12.16。`/opt/venv` 中 23 个包逐项匹配 Linux 运行锁，锁外只有 pip 26.1.2。六个源码文件和运行锁的 SHA-256 均与宿主机一致。`pip check` 通过，同时提示非 root 用户无法写入 `/.cache/pip`，pip 自动禁用了缓存。

Windows 宿主机用 CPython 3.14.6 经唯一映射 `127.0.0.1:50547 → 8000/tcp` 运行一次仓库脚本，耗时 **1.130 秒**，首次就绪探测成功。**44 项真实 HTTP 检查全部通过**，请求方法、路径、顺序和状态码与服务日志逐项吻合。39 项返回 200，空 `code` 和四项非法 PR 输入按预期返回 422。第 23 项确认第 2、6、7 行各有一条 `PY_RAISE_LITERAL` 错误。

`docker stop -t 10` 退出码为 0，耗时 **0.591 秒**。日志确认应用关闭、服务进程退出。容器状态为 `exited`、`Running=false`、`ExitCode=0`、`OOMKilled=false`。普通删除后确认无容器残留，Windows TCP 监听表确认端口 50547 已释放。容器验收前后 61 个项目文件的清单、大小及 SHA-256 均一致。

以上结果覆盖两个本地开发环境和 Windows 经 Docker Desktop 访问本机容器的链路。验收时 Day 44 改动尚未提交。当时未通过容器查询有效的 GitHub 上游数据，未发布镜像或执行生产部署。功能提交的远程结果见下节。

### Day 44 远程 CI 记录（功能提交）

北京时间 2026-12-20，[Backend CI #81](https://github.com/tiezhi7/RepoPilot/actions/runs/50642295384) 验证了[功能提交 `74f42bef912d218d707b22652b311e90a99108d4`](https://github.com/tiezhi7/RepoPilot/commit/74f42bef912d218d707b22652b311e90a99108d4)。分支 `day4/github-api` 的 `push` 事件触发 `.github/workflows/backend-ci.yml`。运行编号为 `50642295384`，第 1 次运行结果为 `completed / success`。Backend checks 的 14 个步骤和 Docker checks 的 11 个步骤全部成功。

这次普通推送仅对 Git 子进程使用 Windows 已启用的本机代理，未修改持久配置。推送一次成功，Git 退出码为 0。推送后核对的本地 HEAD、远端分支、工作流的 `head_sha` 和两个任务实际检出的提交均为上述完整 SHA。

#### [Backend checks](https://github.com/tiezhi7/RepoPilot/actions/runs/50642295384/job/156264982605)

| 检查 | CI #81 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立虚拟环境 `backend/.venv`，pip 26.1.2 |
| 开发依赖 | 从 PyPI 使用 `--require-hashes --only-binary=:all:` 安装 39 个包，版本逐项匹配 Linux 开发锁 |
| 依赖与代码检查 | `pip check` 和 Ruff 通过，48 个文件符合格式要求，mypy 检查的 6 个源文件均通过 |
| pytest | **3359 passed in 65.44s**，未报告跳过项或测试警告 |
| `app` 行覆盖率 | **1020/1021（约 99.90%）**，终端显示 99%。唯一未覆盖处为 `app/github_client.py:328`。`rules.py` 为 156/156，未收集分支覆盖率 |

#### [Docker checks](https://github.com/tiezhi7/RepoPilot/actions/runs/50642295384/job/156264982840)

Ubuntu 24.04.5 LTS 运行器使用 Docker CLI 和 Engine 28.0.4、buildx 0.39.1，宿主机 Python 为 3.12.16。构建日志记录了创建虚拟环境、安装依赖和复制应用源码的过程。23 个运行包的版本逐项匹配 Linux 运行锁，`pip check` 通过。构建输出与运行器检查得到的镜像 ID 均为 `sha256:aac2b2c4e0f156cfc760c1522c59b7bda3cf4a89d369bea7653b3aa1ffdbd1c9`。

容器沿用镜像默认启动命令、用户 `10001:10001` 和工作目录 `/app`，使用 bridge 网络且无挂载。唯一端口映射为 `127.0.0.1:32768 → 8000/tcp`。前两次就绪探测遇到连接重置，第三次返回 200。探测重试不计入检查项数。

**44 项真实回环 HTTP 检查全部通过**。39 项返回 200，空 `code` 和四项非法 PR 输入按预期返回 422。第 23 项向 `POST /api/v1/reviews` 提交带符号数字样例，返回 200。脚本确认恰好三条 `PY_RAISE_LITERAL` 错误，行号依次为 2、6、7。跨行的 `-3j` 定位到第 2 行的 `raise`，第 8 行的 `raise ValueError(-1)` 未触发错误。

清理步骤在停止容器前后各输出了一遍相同的 44 条访问记录。按请求核对后，方法、路径、顺序和状态码均与预期一致。停止后容器状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。日志确认应用关闭和服务进程退出，普通删除及残留检查通过。日志未单独打印 `docker stop` 的数值退出码。

CI #81 仅验证上述功能提交。工作流未通过容器查询有效的 GitHub 上游数据，未发布镜像或执行生产部署。后续文档提交需按自身的完整 SHA 核对 CI。

### Day 45 本地实现与验收记录（提交前版本）

前六批验收使用 `day4/github-api` 分支的 `0f2a30fdd66ca3fb510a742bba998c43d5b1f4d3` 加六项未提交改动，涉及 `rules.py`、`smoke_http.py` 和四份测试。该 HEAD 记录 Day 44 的 CI 结果。第七批只更新 README，沿用以下验收结果。

#### 规则与接口

- 修改规则前，9 项测试复现了带符号数字用作异常原因时的漏报。修改后，异常原因常量规则的 33 项测试全部通过，相关规则回归共 596 项通过。
- 两个新增接口用例在旧版规则上均按预期失败。更新规则后，两份接口测试共 219 项通过。源码接口返回四条错误，行号依次为 3、6、7、7。第 7 行的 `raise -2 from +2.5` 先报告抛出的值，再报告异常原因。PR 批量接口用模拟上游验证三个文件分别有 1、2、0 条问题，并核对四个响应均已关闭。
- 旧版 44 项冒烟脚本在两个对照测试中未通过。加入第 29 项后，冒烟脚本测试共 262 项通过。新增的 13 个反例验证了即使使用 `python -O`，漏报、误报、计数不一致、规则编号或级别错误、行号或顺序错误也会让脚本在该请求后以退出码 1 停止。

#### 两个平台的全量检查

| 检查 | Windows AMD64 | Debian 12 x86_64 |
| --- | ---: | ---: |
| CPython | 3.14.6 | 3.12.16 |
| 全量 pytest | **3391 passed in 208.67s** | **3391 passed in 104.40s** |
| `app` 行覆盖率 | **998/999（99.90%）** | **1024/1025（99.90%）** |
| `rules.py` 行覆盖率 | 160/160 | 160/160 |

Windows 复用 `backend/.venv`。Debian 开发容器只启用回环接口 `lo`，只读挂载后端快照、安装包及验收材料。全新虚拟环境从本地 wheel 离线安装，逐包核对来源、版本和哈希。容器退出码为 0，普通删除后确认无残留。

两个环境的 39 个包都与各自的开发锁一致，锁外只有 pip 26.1.2。`pip check`、Ruff 代码检查均通过，48 个文件符合格式，mypy 检查的 6 个源文件均通过。两次 pytest 都运行了全部 41 份测试文件，逐文件用例数一致，无失败、错误、跳过或测试警告。唯一未覆盖的行是 `app/github_client.py:328`。终端显示 99%，表中按已覆盖语句数计算并保留两位小数。未收集分支覆盖率。

#### Docker 运行镜像与本机 HTTP

Docker CLI 和 Engine 均为 29.8.0，buildx 为 0.37.0。构建一次，耗时 **87.599 秒**。虚拟环境创建、运行锁复制和依赖安装层命中缓存，应用源码复制层实际执行。构建 ID 与本地镜像 ID 一致。

```text
sha256:85e84478d812d0db8cdb0ddf1bd7b08da210fca7007f9ff50c6227b0c2fec69a
```

容器采用镜像默认命令，Uvicorn 的进程号为 1。运行用户为 `10001:10001`，工作目录为 `/app`，使用 bridge 网络且无挂载。容器内为 Debian 12、x86_64、glibc 2.36 和 CPython 3.12.16。`/opt/venv` 中的 23 个运行包版本均匹配 Linux 运行锁，锁外只有 pip 26.1.2。六个源码文件和运行锁的 SHA-256 与宿主机一致。`pip check` 通过，另有一条警告提示当前用户无法写入 `/.cache/pip`，pip 已自动禁用缓存。

Windows CPython 3.14.6 通过唯一映射 `127.0.0.1:58579 → 8000/tcp` 运行一次仓库冒烟脚本，耗时 **1.115 秒**，首次就绪探测成功。**45 项真实回环 HTTP 检查全部通过**，服务日志的请求方法、路径、顺序和状态码均与预期一致。40 项返回 200，空 `code` 和四项非法 PR 输入返回 422。第 29 项确认恰好三条 `PY_RAISE_CAUSE_LITERAL` 错误，行号依次为 3、6、7。

`docker stop -t 10` 退出码为 0，耗时 **0.691 秒**。容器状态为 `exited`、`Running=false`、`ExitCode=0`、`OOMKilled=false`。日志确认应用关闭和服务进程退出。容器已普通删除，残留查询为空，Windows TCP 监听表确认端口 58579 已释放。镜像保留在本机。

上述验收在 Day 45 功能提交前完成，覆盖两个本地开发环境和本机容器。当时未通过容器向 GitHub 查询有效 PR，未发布镜像或部署到生产环境。

### Day 45 远程 CI 记录（功能提交）

北京时间 2026-12-22，[Backend CI #83](https://github.com/tiezhi7/RepoPilot/actions/runs/51082495325) 验证了[功能提交 `08177244bea4c2cc19e86dd389c7d65bb2dbf9ba`](https://github.com/tiezhi7/RepoPilot/commit/08177244bea4c2cc19e86dd389c7d65bb2dbf9ba)。分支 `day4/github-api` 上的 `push` 触发 `.github/workflows/backend-ci.yml`。运行编号为 `51082495325`，第 1 次运行结果为 `completed / success`。Backend checks 的 14 个步骤和 Docker checks 的 11 个步骤全部成功。

普通推送执行一次，Git 退出码为 0。仅本次 Git 子进程使用 Windows 已启用的本机代理，持久配置未变。查询 GitHub 时曾遇到传输错误，随后通过同一连接器核实了远端分支和运行记录。当时的本地 HEAD、远端分支、工作流的 `head_sha` 和两个任务实际检出的提交均为上述完整 SHA。

#### [Backend checks](https://github.com/tiezhi7/RepoPilot/actions/runs/51082495325/job/157731034884)

| 检查 | CI #83 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立虚拟环境 `backend/.venv`，pip 26.1.2 |
| 开发依赖 | 从 PyPI 使用 `--require-hashes --only-binary=:all:` 安装 39 个包，版本逐项匹配 Linux 开发锁 |
| 依赖与代码检查 | `pip check` 和 Ruff 通过，48 个文件符合格式要求，mypy 检查的 6 个源文件均通过 |
| pytest | **3391 passed in 69.77s**，未报告跳过项或测试警告 |
| `app` 行覆盖率 | **1024/1025（约 99.90%）**，终端显示 99%。唯一未覆盖处为 `app/github_client.py:328`。`rules.py` 为 160/160，未收集分支覆盖率 |

#### [Docker checks](https://github.com/tiezhi7/RepoPilot/actions/runs/51082495325/job/157731035575)

Ubuntu 24.04.5 LTS 运行器使用 Docker CLI 和 Engine 28.0.4、buildx 0.39.1，宿主机 Python 为 3.12.16。构建日志记录了创建虚拟环境、使用 pip 26.1.2 安装依赖和复制应用源码的过程，未见 `CACHED` 标记。23 个包的版本逐项匹配 Linux 运行锁，`pip check` 通过。构建输出与运行器检查得到的镜像 ID 均为 `sha256:e4d0f9ca154b34a23cca6101156d2630aeae3bfe2453581d510b42868e43d27d`。

容器沿用镜像默认的 `CMD` 和 `Entrypoint`，以 `10001:10001` 身份在 `/app` 运行，使用 bridge 网络且无挂载。唯一端口映射为 `127.0.0.1:32768 → 8000/tcp`。前两次就绪探测遇到连接重置，第三次返回 200。

**45 项真实回环 HTTP 检查全部通过**。40 项返回 200，空 `code` 和四项非法 PR 输入按预期返回 422。OpenAPI 检查确认了 8 个业务路由。第 29 项向 `POST /api/v1/reviews` 提交异常原因样例，返回 200。脚本确认恰好三条 `PY_RAISE_CAUSE_LITERAL` 错误，行号依次为 3、6、7。第一处表达式跨行，错误定位到第 3 行的负号。

清理步骤在停止容器前后各打印了 45 条访问记录。两份记录逐条相同，只统计其中一份。请求方法、路径、顺序和状态码均与预期一致。停止后容器状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。日志确认应用关闭和服务进程退出，普通删除及残留检查通过。日志未单独打印 `docker stop` 的数值退出码。

CI #83 仅验证上述功能提交。工作流未单独查询容器内的完整 Python 版本和操作系统信息，未通过容器向 GitHub 查询有效 PR，未发布镜像或执行生产部署。

### Day 46 本地实现与验收记录（提交前版本）

前六批在 `day4/github-api` 分支逐步扩展规则和测试。全量检查和容器验收使用基线 `173e1548a533b3ece6c3790c7a43d73cf0f114d0` 加六个尚未提交的文件改动，涉及 `rules.py`、`smoke_http.py` 和四份测试。该基线提交本身不含这次扩展。第七批只更新 README，以下结果沿用前六批的记录。

#### 规则、接口与冒烟脚本

- 用旧规则运行更新后的规则测试，11 项失败、48 项通过。扩展 `PY_BROAD_EXCEPT_PASS` 后，59 项全部通过，相关回归检查共 829 项通过。
- 新增的三个接口用例在旧实现上都失败，更新后全部通过。规则与接口联合回归共 832 项通过。源码接口分别检查 `except` 和 `except*`，先返回第 5、9 行的两条警告，再返回第 9 行 `None` 对应的 `PY_EXCEPT_LITERAL` 错误。
- PR 批量接口通过模拟上游读取一次 PR 信息和三个文件。第一份文件在第 3 行收到一条警告，第二份在第 4、6 行各收到一条，第三份没有问题。测试核对了文件顺序、各自的行号、四个响应及客户端的关闭情况，没有向 GitHub 发请求。
- 旧版 45 项脚本未通过 15 项针对性测试。新增第 9 项后，冒烟脚本测试共 274 项通过。12 个新增反例用 `python -O` 运行脚本，模拟漏报、重复报告、误报、编号或级别错误、行号或顺序错误等情况。脚本均在第 9 个请求后以退出码 1 结束，没有输出全部通过。
- 另用进程内 `TestClient` 核对应用响应，41 项返回 200，5 项按预期返回 422。下文单独记录通过宿主机端口发送的真实 HTTP 请求。

#### 两个平台的全量检查

| 项目 | Windows AMD64 | Debian 12（bookworm）Linux AMD64 |
| --- | --- | --- |
| CPython | 3.14.6 | 3.12.16，glibc 2.36 |
| 开发环境 | 复用 `backend/.venv` | 新建容器内虚拟环境，`--network none` |
| 依赖核对 | 39 个开发锁包，另有 pip 26.1.2 | 39 个开发锁包，另有 pip 26.1.2 |
| `pip check`、Ruff 检查 | 均通过 | 均通过 |
| `ruff format --check .`、`mypy app` | 48 个文件格式正确，6 个源文件通过类型检查 | 48 个文件格式正确，6 个源文件通过类型检查 |
| pytest | 3428 passed in 225.22s | 3428 passed in 117.87s |
| `app` 行覆盖率 | 1001/1002，约 99.90% | 1027/1028，约 99.90% |
| `app/rules.py` | 163/163 | 163/163 |

Debian 容器只保留回环接口。使用只读挂载的本地 wheel，通过 `--no-index --only-binary=:all: --require-hashes` 离线安装，逐包核对版本、来源和哈希。验收后容器退出码为 0，已普通删除。

两个平台的 41 份测试文件逐份计数一致，均无失败、错误或跳过项，pytest 未报告警告。覆盖率终端均显示 99%，表中比例按实际覆盖行数计算。唯一未覆盖行均为 `app/github_client.py:328`。本次只统计行覆盖率，未收集分支覆盖率。

#### Docker 运行镜像与本机 HTTP

使用 Docker Desktop 的 Linux 引擎，Docker CLI 和 Engine 均为 29.8.0，buildx 为 0.37.0。构建一次，耗时 110.647 秒，退出码 0。虚拟环境创建、运行锁复制和依赖安装层命中缓存，源码复制实际执行。构建输出的镜像标识与本地检查结果一致，保留的镜像 ID 为 `sha256:d1882ae50b9955d77a0f6dee5c3d00f097f43c371780710210a03deae2cdec17`。

- 容器使用默认启动命令，未设置 Entrypoint。Uvicorn 为容器内 PID 1，用户和组为 `10001:10001`，工作目录为 `/app`。采用 bridge 网络，无挂载，唯一端口映射为 `127.0.0.1:55633 → 8000/tcp`。
- 容器内为 Debian 12、Linux AMD64、CPython 3.12.16。`/opt/venv` 中 23 个运行包符合锁文件，另有 pip 26.1.2。六个源码文件和运行锁的字节哈希与宿主机一致。容器内单独运行的 `pip check` 退出 0，并提示 `/.cache/pip` 不可写，pip 自动禁用缓存。
- Windows 主机用 CPython 3.14.6 运行一次仓库脚本，耗时 1.119 秒，退出码 0。首次就绪探测成功，标准错误输出为空。服务访问日志与全部 46 项请求顺序一致。第 9 项返回 200，恰好两条 `PY_BROAD_EXCEPT_PASS` 警告，行号依次为 5、11。空 `code` 与四个非法 PR 输入返回 422，其余 41 项返回 200。
- `docker stop -t 10` 耗时 0.801 秒，退出码 0。容器状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。日志包含 `Application shutdown complete` 和 `Finished server process`。普通删除后未发现容器残留，Windows TCP 监听表确认端口 55633 已无监听。

上述验收在 Day 46 功能提交前完成，覆盖两个本地开发环境和本机容器。当时未通过容器向 GitHub 查询有效 PR，未发布镜像或执行生产部署。

### Day 46 远程 CI 记录（功能提交）

北京时间 2026-12-24，[Backend CI #85](https://github.com/tiezhi7/RepoPilot/actions/runs/51550744144) 验证了[功能提交 `2bfec01627d7dacb1095fb9b76ee2cd715d0746f`](https://github.com/tiezhi7/RepoPilot/commit/2bfec01627d7dacb1095fb9b76ee2cd715d0746f)。分支 `day4/github-api` 上的 `push` 触发 `.github/workflows/backend-ci.yml`。运行 ID 为 `51550744144`，第 1 次运行结果为 `completed / success`。Backend checks 的 14 个步骤和 Docker checks 的 11 个步骤全部成功。

推送前，Git 和 GitHub 连接器均确认远端分支指向直接父提交 `173e1548a533b3ece6c3790c7a43d73cf0f114d0`。普通推送执行一次，Git 退出码为 0。仅本次 Git 查询和推送临时使用 Windows 已启用的本机代理，持久配置未改动。推送后的本地 HEAD、远端分支、工作流的 `head_sha` 和两个任务实际检出的提交均与上述功能提交一致。

#### [Backend checks](https://github.com/tiezhi7/RepoPilot/actions/runs/51550744144/job/159321968319)

| 检查 | CI #85 实际结果 |
| --- | --- |
| 环境 | Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，独立虚拟环境 `backend/.venv`，pip 26.1.2 |
| 开发依赖 | 从 PyPI 使用 `--require-hashes --only-binary=:all:` 安装 39 个包，版本逐项匹配 Linux 开发锁 |
| 依赖与代码检查 | `pip check` 和 Ruff 通过，48 个文件符合格式要求，mypy 检查的 6 个源文件均通过 |
| pytest | **3428 passed in 92.27s**，未报告跳过项或测试警告 |
| `app` 行覆盖率 | **1027/1028（约 99.90%）**，终端显示 99%。唯一未覆盖处为 `app/github_client.py:328`。`app/rules.py` 为 163/163，未收集分支覆盖率 |

#### [Docker checks](https://github.com/tiezhi7/RepoPilot/actions/runs/51550744144/job/159321968827)

Ubuntu 24.04.5 LTS 运行器使用 Docker CLI 和 Engine 28.0.4、buildx 0.39.1，宿主机 Python 为 3.12.16。构建日志记录了创建虚拟环境、使用 pip 26.1.2 严格安装运行依赖和复制应用源码的过程，未见 `CACHED` 标记。23 个包的版本逐项匹配 Linux 运行锁，`pip check` 通过。构建输出与运行器检查得到的镜像 ID 均为 `sha256:a7ff7276bf2567e3dae8232a5aac12f3312fdd79df4324361ab15622d9a6e14e`。

容器沿用镜像默认的 `CMD` 和 `Entrypoint`，以 `10001:10001` 身份在 `/app` 运行，使用 bridge 网络且无挂载。唯一端口映射为 `127.0.0.1:32768 → 8000/tcp`。首次就绪探测遇到连接重置，第二次返回 200。

**46 项真实回环 HTTP 检查全部通过**。41 项返回 200，空 `code` 和四项非法 PR 输入按预期返回 422。OpenAPI 检查确认了 8 个业务路由。第 9 项向 `POST /api/v1/reviews` 提交异常元组样例，返回 200。脚本确认恰好两条 `PY_BROAD_EXCEPT_PASS` 警告，行号依次为 5、11。第 5 行开始的分支虽然列出两次 `Exception`，只收到一条警告。

清理步骤在停止容器前后各打印了 46 条访问记录。两份记录中的请求方法、路径、顺序和状态码逐项一致，统计时只计一次。停止后容器状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。日志确认应用关闭和服务进程退出，普通删除及残留检查通过。日志未单独打印 `docker stop` 的数值退出码。

CI #85 仅验证上述功能提交。工作流未单独查询容器内的完整 Python 版本和操作系统信息，未通过容器向 GitHub 查询有效 PR，未发布镜像或执行生产部署。

### Day 47 本地验收记录

验收时的基线是 `ca4091b47b29e30c5ec63a321cb75a70f18405b2`。工作区另有三项未提交改动，涉及 `backend/app/github_client.py` 和单文件、批量文件两份客户端测试。以下结果来自更新 README 前的三批验收。

#### 为什么原第 328 行一直没有覆盖

旧版客户端在解析 PR 概览时已经拒绝了无效的 `head`。文件审查随后从同一份响应再次取出 `head` 并检查类型。能走到这里的 `head` 已经通过检查，所以不会触发原 `app/github_client.py:328` 的异常。

现在 `_pull_request_overview_and_head` 同时返回概览和已校验的 `head`。概览接口只返回概览，文件审查继续单独检查来源仓库。以 `{"head": {"repo": null}}` 这个响应片段为例，缺少 `ref` 和 `sha` 已足以判定上游数据无效，文件审查会返回 502。只有概览校验通过后，才会把 `repo` 为 `null` 判为来源不可用并返回 422。

加入 18 项用例后，在 Windows 上用同一组 6 份客户端测试对照重构前后的行为。旧实现通过 948 项（3.79 秒），`github_client.py` 覆盖 389/390 条语句，只漏掉第 328 行。去掉重复检查后，948 项仍全部通过（3.53 秒），覆盖 388/388 条语句。没有为提高覆盖率排除任何代码。

#### 两个平台的全量测试

| 检查项 | Windows AMD64 | Debian 12（bookworm）Linux AMD64 |
| --- | --- | --- |
| CPython | 3.14.6 | 3.12.16，glibc 2.36 |
| 开发环境 | 复用 `backend/.venv` | 容器内新建虚拟环境，`--network none` |
| Ruff 代码及格式检查 | 本次改动的 3 个 Python 文件通过 | 后端全目录通过，48 个文件格式正确 |
| `mypy app` | 6 个源文件通过 | 6 个源文件通过 |
| pytest | **3446 passed in 237.71s** | **3446 passed in 118.41s** |
| `app/github_client.py` 行覆盖率 | 388/388 | 394/394 |
| `app` 行覆盖率 | **1000/1000（100%）** | **1026/1026（100%）** |

两个环境均运行了 41 份测试文件，未出现失败、错误、跳过或测试警告。覆盖率只统计可执行语句所在的行，未收集分支覆盖率。

Debian 开发容器只启用回环接口。验收时只读挂载后端快照、本地 wheel 安装包和验收材料，使用 `--no-index --only-binary=:all: --require-hashes` 离线安装。39 个开发依赖与 Linux 开发锁一致，另有 pip 26.1.2。安装来源、版本、哈希和 `pip check` 均通过核对。容器退出码为 0，普通删除后确认无残留。

#### Docker 运行镜像与本机 HTTP

Docker CLI 和 Engine 均为 29.8.0，buildx 为 0.37.0。构建一次，耗时 93.504 秒，退出码 0。创建虚拟环境、复制运行锁和安装依赖的步骤命中缓存，构建时重新复制了应用源码。构建输出与本地检查得到的镜像 ID 一致，均为 `sha256:e726ff411dc81fc16ab4cd8f67f83d6e144545b620cbce9a003d034bf06c102f`。

- 容器以 `10001:10001` 身份在 `/app` 使用默认命令运行 Uvicorn，进程号为 1。容器使用 bridge 网络，无挂载，唯一端口映射为 `127.0.0.1:63865 → 8000/tcp`。
- 容器内为 Debian 12、Linux AMD64、CPython 3.12.16。`/opt/venv` 内的 23 个运行包逐项匹配运行锁，另有 pip 26.1.2。6 个源码文件及运行锁的哈希与宿主机一致。`pip check` 退出 0，并提示 `/.cache/pip` 不可写，pip 自动禁用了缓存。
- Windows 主机使用 CPython 3.14.6 运行一次原版冒烟脚本，耗时 1.258 秒，退出码 0。首次就绪探测成功，标准错误输出为空。46 项 HTTP 检查全部通过，服务访问日志的请求顺序与状态码逐项匹配。41 项返回 200，空 `code` 和四项非法 PR 输入返回 422。
- `docker stop -t 10` 耗时 0.894 秒，退出码 0。容器状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。日志确认应用关闭和服务进程退出。普通删除后无容器残留，Windows TCP 监听表确认端口 63865 已无监听。

本次只在本机保留镜像，未通过容器查询有效 PR，未发布镜像或执行生产部署。

### Day 47 远程 CI 记录

北京时间 2026-12-25，[Backend CI #87](https://github.com/tiezhi7/RepoPilot/actions/runs/51639483392) 验证了[重构提交 `5c418764f37b065d8e6bdaea4822bfa6d3f03c57`](https://github.com/tiezhi7/RepoPilot/commit/5c418764f37b065d8e6bdaea4822bfa6d3f03c57)。`day4/github-api` 分支的 `push` 事件触发了 `.github/workflows/backend-ci.yml`。运行 ID 为 `51639483392`，第 1 次运行以 `completed / success` 结束。两个任务检出的提交均与推送时的本地 HEAD、推送后的远端分支和运行记录中的 `head_sha` 一致。

普通推送执行一次，Git 退出码为 0。推送命令临时使用 Windows 已启用的本机代理，未更改持久配置。查询 CI 期间，GitHub 连接器曾出现传输错误，备用只读查询也遇到连接中断。连接器恢复后取得了本次运行记录及两个任务的日志，未重复推送或重新触发工作流。

#### Python 后端检查

[Backend checks](https://github.com/tiezhi7/RepoPilot/actions/runs/51639483392/job/159618362329) 的 14 个步骤全部成功。运行器使用 Ubuntu 24.04.5 LTS、CPython 3.12.16 x64，在 `backend/.venv` 中使用 pip 26.1.2。

| 检查项 | CI #87 的实际结果 |
| --- | --- |
| 依赖安装 | 使用 `--require-hashes --only-binary=:all:` 从 PyPI 安装，39 个包的版本逐项匹配 Linux 开发锁 |
| `pip check` | `No broken requirements found.` |
| Ruff | 代码检查通过，48 个文件格式正确 |
| `mypy app` | 6 个源文件通过 |
| pytest | **3446 passed in 55.09s**，未报告跳过项或测试警告 |
| `app/github_client.py` 行覆盖率 | 394/394，未覆盖 0 行 |
| `app` 行覆盖率 | **1026/1026（100%）**，未收集分支覆盖率 |

与 Day 46 的 CI #85 相比，测试数从 3428 增至 3446。原第 328 行所在的重复检查已移除，新增的 18 项回归测试覆盖单文件和批量审查遇到无效 `head` 时的行为。

#### Docker 构建、HTTP 检查与清理

[Docker checks](https://github.com/tiezhi7/RepoPilot/actions/runs/51639483392/job/159618362470) 的 11 个步骤全部成功。Ubuntu 24.04.5 LTS 运行器使用 Docker CLI 和 Engine 28.0.4、buildx 0.39.1，宿主机 Python 为 3.12.16。

构建日志显示创建了虚拟环境，用 pip 26.1.2 按哈希校验安装运行依赖，并复制了应用源码。23 个包的版本逐项匹配 Linux 运行锁，`pip check` 通过。日志未见 `CACHED` 标记。构建输出与运行器检查得到的镜像 ID 一致，均为 `sha256:8418a86fb2e83c7c54dc5335ea187906814926a23ecd3cffa4a5378469a9bcbf`。

- 容器沿用镜像默认启动命令，以 `10001:10001` 身份在 `/app` 运行，使用 bridge 网络且无挂载。唯一端口映射为 `127.0.0.1:32768 → 8000/tcp`。
- 首次就绪探测成功。**46 项真实 HTTP 检查全部通过**。脚本核对了 OpenAPI 文档中 8 个业务路由的路径和请求方法。41 项返回 200，空 `code` 和四项非法 PR 输入返回 422。
- 停止前后的两份日志各包含相同的 46 条访问记录，请求方法、路径、顺序和状态码逐项一致，统计时只计一次。停止后容器状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。关闭日志完整，普通删除和残留检查通过。日志未单独打印 `docker stop` 的退出码。

CI #87 只验证上述重构提交。工作流未单独查询容器内的完整 Python 版本和操作系统信息，未通过容器向 GitHub 查询有效 PR，未发布镜像或执行生产部署。

### Day 48 容器实网验收

Windows 主机通过 Docker Desktop 的本机端口访问 RepoPilot，容器内的应用向 GitHub 查询了公开的 [psf/requests PR #4](https://github.com/psf/requests/pull/4)。**四个 PR 接口各调用一次，均返回 200，完整响应与预先核对的参考数据一致。** 同一台机器上直接运行 Uvicorn 时，PR 概览两次返回 504。

#### 验收版本和环境

- 验收时 `day4/github-api` 的工作区干净，HEAD 为 `23074e2e350f89fe17a88d2c9b2263a393bf4da9`。此前该文档提交的 [Backend CI #88](https://github.com/tiezhi7/RepoPilot/actions/runs/51761445552) 两个任务均通过。CI 的 46 项 HTTP 检查只用非法输入验证四个 PR 接口。本节记录的是在本机单独执行的实网验收。
- 复用 Day 47 本地镜像 `sha256:e726ff411dc81fc16ab4cd8f67f83d6e144545b620cbce9a003d034bf06c102f`，没有重新构建或安装依赖。断网检查确认 6 个应用源码文件和 Linux 运行锁的 SHA-256 均与工作区一致。镜像使用 Linux AMD64、CPython 3.12.16 和 `/opt/venv`，23 个运行包版本全部匹配，锁外只有 pip 26.1.2。
- 实网容器使用默认启动命令和 bridge 网络，以 `10001:10001` 在 `/app` 运行，无挂载。唯一的端口映射为 `127.0.0.1:55729 → 8000/tcp`。55729 是这次动态分配的宿主机端口。

#### 容器端口的实际结果

四次 POST 请求都使用 `repository_url=https://github.com/psf/requests` 和 `pull_number=4`。下表的耗时由宿主机测量。启动时前三次就绪探测遇到 `RemoteDisconnected`，第四次得到表中的首个健康响应。

| 请求 | HTTP | 耗时 | 核对结果 |
| --- | --- | --- | --- |
| `GET /health` | 200 | 0.062 秒 | `{"status":"ok"}` |
| `POST /api/v1/github/pull-request` | 200 | 1.602 秒 | 14 个字段一致，PR 已关闭且未合并 |
| `POST /api/v1/github/pull-request/files` | 200 | 2.566 秒 | 第 1 页共 4 个文件，顺序和各项元数据一致 |
| `POST /api/v1/github/pull-request/file-review` | 200 | 1.633 秒 | `requests/async.py` 返回 0 个问题 |
| `POST /api/v1/github/pull-request/batch-file-review` | 200 | 3.679 秒 | 按请求顺序返回 `requests/async.py`、`test_requests.py`，各 0 个问题 |
| `GET /health` | 200 | 0.024 秒 | `{"status":"ok"}` |

概览、单文件审查和批量审查返回同一个 PR 头提交 `f96157d259e43d9dfa9adeae54a9779004d35cf6`。两种审查都指向来源仓库 `digitalxero/requests`。验收前通过 GitHub 连接器读取了该提交的两份参考文件。`requests/async.py` 为 1,030 字节，`test_requests.py` 为 2,337 字节，两份文件的内容都与变更列表中的 Git 文件标识匹配。审查结果只覆盖当前静态规则。

容器访问日志中的 6 次请求与上表的方法、路径、顺序和状态码逐项一致。此次没有在容器内逐次记录应用发往 GitHub 的 GET 请求，无法从这份访问日志核实上游请求次数。

`docker stop -t 10` 耗时 0.767 秒，退出码为 0。容器状态为 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`。应用关闭日志完整，容器已普通删除，残留检查通过，宿主机端口 55729 已无监听。

#### Windows 原生直连超时

在容器验收前，Windows AMD64 上的 CPython 3.14.6 使用项目虚拟环境直接启动 Uvicorn，39 个开发包与锁文件一致。两次运行的前后健康检查均通过。两次 PR 概览请求分别在 3.475 秒和 5.313 秒后返回 504，第二次观察到 HTTPX 的 `ConnectTimeout`（建立连接超时）。这两次运行均停在概览，未调用其余三个 PR 接口。服务都已关闭，端口 50923 和 63550 已无监听。

两次尝试之间，单独连接 `api.github.com:443` 时 TLS 握手及证书校验成功。该探测没有发送 HTTP 请求。Windows 原生直连超时的根因仍未确定。

### Day 49 Windows 原生实网验收

**四个接口分批返回 200，响应均与参考数据一致。** 本次在 Windows AMD64 上直接启动 Uvicorn，通过 `127.0.0.1` 调用 RepoPilot，查询与 Day 48 相同的 [psf/requests PR #4](https://github.com/psf/requests/pull/4)。文件列表在首轮通过，后两轮只补验未通过的接口。

验收时分支为 `day4/github-api`，HEAD 为 `7ccebd84e8c546b3b1bb8d976d85d7a2295f02df`，工作区干净。此前该提交的 [Backend CI #89](https://github.com/tiezhi7/RepoPilot/actions/runs/51772373839) 两个任务均通过。CI 的容器冒烟脚本只用非法输入测试四个 PR 接口，本节的有效请求由本机单独发出。

项目虚拟环境使用 CPython 3.14.6、Uvicorn 0.54.0 和 HTTPX 0.28.1。39 个开发包版本均与 Windows 开发锁一致。应用使用默认依赖匿名直连 GitHub，保持 `trust_env=False`、TLS 证书校验、禁止重定向、连接超时 3 秒和读取超时 5 秒。

#### 三次运行的结果

表中列出 RepoPilot 返回的 HTTP 状态码和本机测得的请求耗时。三个端口由系统分别分配。

| POST 接口 | 首轮 · 60146 | 首次补验 · 57461 | 配额重置后 · 56458 |
| --- | --- | --- | --- |
| `/api/v1/github/pull-request` | 504，6.127 秒 | 503，0.672 秒 | 200，1.876 秒 |
| `/api/v1/github/pull-request/files` | 200，3.887 秒 | 已通过，未重发 | 已通过，未重发 |
| `/api/v1/github/pull-request/file-review` | 504，3.150 秒 | 遇限流，未发送 | 200，1.527 秒 |
| `/api/v1/github/pull-request/batch-file-review` | 504，3.047 秒 | 遇限流，未发送 | 200，2.276 秒 |

首轮逐字段核对了第 1 页的 4 个变更文件。最后一轮将三个接口各自的完整 JSON 响应按字段名排序，计算 SHA-256 摘要，与对应的参考摘要逐一比对，全部匹配。

概览和两种审查返回同一个 PR 头提交 `f96157d259e43d9dfa9adeae54a9779004d35cf6`。单文件审查读取 `requests/async.py`，批量审查按顺序返回 `requests/async.py` 和 `test_requests.py`。两份文件在当前规则下均为 0 个问题。

#### 首轮的三次 504

四次域名解析都成功。三个超时请求分别停在不同阶段。

- **概览**收到了 GitHub 的 200 响应头，随后读取正文超时（`ReadTimeout`）。应用未取得完整数据，向调用方返回 504。
- **单文件审查**查询 PR 详情时，TCP 已连接，TLS 握手超时（`ConnectTimeout`）。
- **批量审查**查询 PR 详情时，TCP 建连超时（`ConnectTimeout`）。两种文件审查都没进入文件下载阶段。

独立的 HTTPX 诊断进程也查询了同一个 PR。按原超时设置直连两次，均在 TCP 建连时超时。显式使用 Windows 已启用的本机代理两次，一次 TLS 握手超时，一次成功读完响应。仅在诊断进程中将连接和读取时限都延长至 10 秒后，再直连两次仍在 TCP 建连时超时。这些观察不足以确定网络故障的根因。

#### 首次补验的 503 和配额重置

概览请求完成了 TCP 建连和 TLS 握手，应用返回 503，响应与固定提示“GitHub 请求受到限流，请稍后重试。”一致。验收随即停止发送业务请求。随后通过同一台机器匿名直连 `https://api.github.com/rate_limit`，查到 `core` 配额已用完（剩余 0/60）。GitHub 给出的重置时间为北京时间 2026-12-25 23:02:36。重置后复查剩余 60/60，才继续补验。该配额记录无法解释首轮的三次 504。

三次验收进程的退出码依次为 1、1、0。每轮业务请求前后的 `GET /health` 均返回 200，访问日志与本机记录一致。三个服务进程均已退出，三个端口已无监听。另有 132 项超时、错误映射及资源释放相关的离线测试通过（3.01 秒），884 项未选中。

## Ruff 代码质量检查与格式检查

先安装对应平台的开发锁。在 `backend` 目录运行代码质量检查，以下为 Windows 命令，Linux 将解释器路径换为 `.venv/bin/python`：

```powershell
.\.venv\Scripts\python.exe -m ruff check .
```

当前启用 `E4`、`E7`、`E9`、`F`、`I`，检查部分基础代码错误、潜在错误和导入排序；没有启用 Ruff 的全部规则。项目未启用默认自动修复，命令也未添加 `--fix`。

运行格式检查：

```powershell
.\.venv\Scripts\python.exe -m ruff format --check .
```

`--check` 只检查，不改写文件。格式设置来自 `pyproject.toml`，行宽为 100，目标 Python 版本为 3.12。若报告文件需要重新格式化，命令会返回非零退出码，需要另行检查差异；通过检查也不等于业务逻辑一定正确。

## GitHub Actions 后端 CI

工作流文件位于 `.github/workflows/backend-ci.yml`，名称为 **Backend CI**，在以下事件下自动运行：

- `push`：提交被推送到仓库时触发。
- `pull_request`：由工作流监听的 Pull Request 事件触发。

当前工作流未设置分支或路径过滤，包含 `backend` job（显示名称 **Backend checks**）和 `docker` job（显示名称 **Docker checks**）。两个 job 不设置 `needs` 依赖，各自独立执行。工作流保持只读权限；两个 job 均使用 `runs-on: ubuntu-24.04`、原有 `actions/checkout@v7` 和 `actions/setup-python@v7`，checkout 配置 `persist-credentials: false`，setup-python 指定 `python-version: "3.12.16"`、`architecture: "x64"`。

Backend checks 的全部 `run` 步骤工作目录仍为 `backend`，原行为与检查参数不变。先使用 setup-python 提供的 `python` 创建新虚拟环境；随后均显式使用 `.venv/bin/python`：

```bash
python -m venv .venv

# 以下版本与安装命令位于新虚拟环境中
set -euo pipefail
.venv/bin/python --version
.venv/bin/python -m pip install --only-binary=:all: --index-url https://pypi.org/simple pip==26.1.2
.venv/bin/python -m pip --version
.venv/bin/python -m pip install --require-hashes --only-binary=:all: --index-url https://pypi.org/simple -r locks/linux-py312-dev.txt
.venv/bin/python -m pip check
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
.venv/bin/python -m mypy app
.venv/bin/python -m pytest --cov=app --cov-report=term-missing -q
```

上面按执行顺序展示命令；工作流将创建环境、固定 pip 和输出版本、安装开发锁、`pip check`、四项质量检查分为独立步骤。`pip check` 检查已安装包之间的依赖关系，不替代应用测试。项目依赖不再从范围声明安装，CI 不安装 pip-tools，也不重新生成锁文件。

工作流仅申请 `permissions: contents: read`，无需手动配置密钥。没有增加矩阵、缓存、部署或发布；任意安装、哈希校验或检查失败都会使对应 job 失败，未设置忽略失败。Backend checks 的覆盖率仍只测量行覆盖率，没有最低覆盖率门槛。

### Docker checks：当前配置与已验证范围

Docker job 总时限为 **20 分钟**，显式设置 Bash 和默认工作目录 `backend`，不依赖另一个 job 的 defaults。该 job 的宿主机 Python 目标为 **3.12.16 x64**，HTTP 脚本只用标准库，不在宿主机安装项目开发依赖；镜像内 Python 和依赖由 Dockerfile 与 Linux 运行锁决定。

| 步骤 | 当前配置 |
| --- | --- |
| 工具版本 | 输出 Docker、buildx 和宿主机 Python 版本 |
| 构建 | 在 `backend` 使用 Dockerfile 和当前目录上下文，执行 `docker buildx build --platform linux/amd64 --load --progress plain`；使用本次运行的唯一标签和 `--iidfile`，构建步骤时限 15 分钟 |
| 镜像身份 | 从构建 IID 核实实际本地镜像 ID，保存于 `RUNNER_TEMP` 的本次状态目录；按该 ID 启动，不使用历史镜像 ID |
| 容器启动 | `--pull=never`、唯一名称及 `io.repopilot.ci-owner` 归属标签、`--cidfile`、bridge 网络，仅动态发布 `127.0.0.1::8000/tcp`；保留默认 CMD、用户和工作目录，无挂载，不使用 `--rm` |
| 配置核对 | 检查完整 ID、名称、归属标签、镜像 ID、用户 `10001:10001`、工作目录 `/app`、默认 CMD/Entrypoint、无挂载及唯一端口映射，从实际 inspect 读取并校验宿主机端口 |
| HTTP 冒烟 | 在 `backend` 执行 `python -B scripts/smoke_http.py --port <实际宿主机端口>`，步骤时限 2 分钟。工作流使用对应提交中的脚本。Day 46 和 Day 47 的本机容器及对应的 CI #85、CI #87 均通过 46 项检查。Day 45 的本机容器和功能提交对应的 CI #83 均通过 45 项检查。Day 44 的 44 项检查已在本机容器和功能提交的 CI #81 中通过。Day 43 的 43 项检查已在本机容器和功能提交的 CI #79 中通过。Day 42 功能提交的 CI #77 通过当时的 42 项检查。四项 PR 请求仅验证非法输入。 |
| 历史冒烟记录 | Day 12 十二项由 CI #16 验证，Day 13 十三项由功能提交对应的 CI #18 验证，Day 14 十四项已由功能提交对应的 CI #21 验证，Day 15 十五项已由功能提交对应的 CI #23 验证，Day 16 十六项已分别在本地容器和对应功能提交的 CI #25 通过；Day 17 十七项已分别在本地容器和对应功能提交的 CI #27 通过。Day 18 十八项已分别在本地容器和功能提交的 CI #29 通过。Day 19 十九项已分别在本地容器和功能提交的 CI #31 通过。Day 20 二十项已分别在本机容器和功能提交的 CI #33 通过。Day 21 二十一项已分别在本机容器和功能提交的 CI #35 通过。Day 22 二十二项已分别在本机容器和功能提交的 CI #37 通过。Day 23 二十三项已通过本机容器检查，CI #39 的远程冒烟步骤也成功。Day 24 二十四项已通过本机容器检查和功能提交的 CI #41。Day 25 二十五项已通过本机容器检查和功能提交的 CI #43。Day 26 二十六项已通过本机容器检查和功能提交的 CI #45。Day 27 二十七项已通过本机容器检查和功能提交的 CI #47。Day 28 二十八项已通过本机容器检查和功能提交的 CI #49。Day 29 二十九项已通过本机容器检查和功能提交的 CI #51。Day 30 三十项已通过本机容器检查和功能提交的 CI #53。Day 31 三十一项已通过本机容器检查和功能提交的 CI #55。Day 32 三十二项已通过本机容器检查和功能提交的 CI #57。Day 33 三十三项已通过本机容器检查和功能提交的 CI #59。Day 34 三十四项已通过本机容器检查和功能提交的 CI #61。Day 35 三十五项已通过本机容器检查和功能提交的 CI #63。Day 36 三十六项已通过本机容器检查和功能提交的 CI #65。Day 37 三十七项已通过本机容器检查和功能提交的 CI #67。Day 38 三十八项已通过本机容器检查和功能提交的 CI #69。Day 39 的 39 项已通过本机容器检查和功能提交的 CI #71。Day 40 的 40 项已通过本机容器检查和功能提交的 CI #73。Day 41 的 41 项已通过本机容器检查和功能提交的 CI #75。 |
| 日志与清理 | 独立 `if: always()` 步骤，时限 3 分钟，工作目录改为 `${{ runner.temp }}`，不依赖源码目录存在；核对本次容器归属，收集停止前后日志，执行 `docker stop -t 10`，读取停止状态后普通删除本批已停止容器 |

冒烟脚本只允许端口 `1–65535`，目标主机固定为 `127.0.0.1`；使用 `http.client` 建立真实 HTTP 连接，不使用环境代理或自动跟随重定向，连接在成功或异常时关闭。连接和读写操作设置最长 5 秒超时，就绪探测按剩余期限收紧，就绪等待最多 45 秒；仅就绪探测有限重试，业务响应不符合预期立即非零退出，逐项输出检查名称、状态码和结果。

正常停止要求 `Running=false`、`Status=exited`、`ExitCode=0`、`OOMKilled=false`，并核对 `Application shutdown complete` 和 `Finished server process` 日志。清理按唯一名称、归属标签和完整 ID 确认本次容器，未创建容器时明确输出无需清理；仅在确认已停止后普通删除，不强制删除、不清理其他资源。普通步骤失败时仍收尾，清理成功不会覆盖原失败结果，停止、状态或清理异常也会保留失败结论；**runner 被强制终止时不能保证 `always()` 步骤执行**。

构建阶段需要访问基础镜像源和 PyPI；HTTP 场景仅访问本机端口，不加载外部 CDN。当前脚本会调用 PR 业务路由的非法输入边界，但不执行有效上游 GitHub 查询，因此不能将整个 job 称为完全断网验收。没有镜像发布步骤。

**Day 9 当时的 Docker 配置和九项脚本随提交 `130d64ff90caf7dac2e7e78f4731f07f6d757315` 推送，并通过 Backend CI #9 的两个 job。** 工作流文件未因 Day 10—Day 45 的这些功能改动而调整，会调用对应版本的脚本。Day 10 十项脚本由提交 `9ca16fe01532966fd1ce3dc44639b9272ca49c53` 的 CI #11 验证；Day 11 十一项脚本由提交 `7d570a64dc159de0553034143efc1c48920a1efb` 的 CI #14 验证；Day 12 十二项脚本已由提交 `85273c9de67f22cdb799975b571a00e0bc8666b1` 的 CI #16 验证；Day 13 十三项脚本已随提交 `14bf93ecf22216294ebd02bfbee402e699697012` 推送并通过 CI #18；Day 14 十四项脚本已随提交 `e2e4a20325cd6df08dc6c56cd62d0ca892c01fd6` 推送并通过 CI #21。Day 15 十五项脚本已随提交 `19c428b804f73a3e834a310e9174c55c6ae517db` 推送并通过 CI #23。Day 16 十六项脚本已随提交 `68cc0f72f1686f88ef184f6803b7ce66edd987ee` 推送并通过 CI #25。Day 17 十七项脚本已随提交 `d5302c8ec45509dc1c3bec9e7518cf4b45957450` 推送并通过 CI #27。Day 18 的十八项脚本已通过本机容器 HTTP 和功能提交 `e3ddd4dc51e1bf1913c7c23abcfda1ec4726d613` 的 CI #29 验收。Day 19 的十九项脚本已通过本机容器 HTTP 和功能提交 `3fc980bc4895110329df15f24f68db5c3e7352ef` 的 CI #31 验收。Day 20 的二十项脚本已通过本机容器 HTTP 和功能提交 `034fa78bc083f9478cbcb24ca69d26a15f5cd435` 的 CI #33 验收。Day 21 的二十一项脚本已通过本机容器 HTTP 和功能提交 `cfc1a06de1cf8601dec402954a8303ba61b9b2f7` 的 CI #35 验收。Day 22 的二十二项脚本已通过本机容器 HTTP 和功能提交 `aae7ddd61b93b00587efaec4b9df19bdfa857631` 的 CI #37 验收。Day 23 的本机冒烟通过，功能提交的 CI #39 确认远程构建、HTTP 冒烟和清理步骤成功。Day 24 的二十四项脚本已通过本机容器 HTTP 和功能提交的 CI #41。Day 25 的二十五项脚本已通过本机容器 HTTP 和功能提交的 CI #43。Day 26 的二十六项脚本已通过本机容器 HTTP 和功能提交的 CI #45。Day 27 的二十七项脚本已通过本机容器 HTTP 和功能提交的 CI #47。Day 28 的二十八项脚本已通过本机容器 HTTP 和功能提交的 CI #49。Day 29 的二十九项脚本已通过本机容器 HTTP 和功能提交的 CI #51。Day 30 的三十项脚本已通过本机容器 HTTP 和功能提交的 CI #53。Day 31 的三十一项脚本已通过本机容器 HTTP 和功能提交的 CI #55。Day 32 的三十二项脚本已通过本机容器 HTTP 和功能提交的 CI #57。Day 33 的三十三项脚本已通过本机容器 HTTP 和功能提交的 CI #59。Day 34 的三十四项脚本已通过本机容器 HTTP 和功能提交的 CI #61。Day 35 的三十五项脚本已通过本机容器 HTTP 和功能提交的 CI #63。Day 36 的三十六项脚本已通过本机容器 HTTP 和功能提交的 CI #65。Day 37 的三十七项脚本已通过本机容器 HTTP 和功能提交的 CI #67。Day 38 的三十八项脚本已通过本机容器 HTTP 和功能提交的 CI #69。Day 39 的 39 项脚本检查已在本机容器和功能提交的 CI #71 中通过。Day 40 的 40 项脚本检查已在本机容器和功能提交的 CI #73 中通过。Day 41 的 41 项脚本检查已在本机容器和功能提交的 CI #75 中通过。Day 42 的 42 项脚本检查已在本机容器和功能提交的 CI #77 中通过。Day 43 的 43 项脚本检查已在本机容器和功能提交的 CI #79 中通过。Day 44 的 44 项脚本检查已在本机容器和功能提交的 CI #81 中通过。Day 45 的 45 项脚本检查已在本机容器和功能提交的 CI #83 中通过。Day 46 的 46 项脚本检查已在本机容器和功能提交的 CI #85 中通过。旧 CI #9/#10 仍只对应其自身提交。本批仅依据已有记录同步 README，没有修改 CI、重新查询远程或执行验收。

**此前 Day 4 远程验收记录：** 提交 `d584a95d48281ec19fa3429f90378366f2081c88` 已推送，Backend CI 成功，见[历史运行记录](https://github.com/tiezhi7/RepoPilot/actions/runs/40859087524)。该链接只代表 Day 4；Day 5 的成功运行是上文另列的 Backend CI #4。**本批文档同步未访问或重新查询这些运行。** CI 成功本身不能替代应用实网验收，后者按上文记录的场景单独完成。

Day 4、Day 5 和 Day 6 的远程结果分别绑定各自历史提交。Day 6 的依赖声明、四份锁、CI 和文档调整对应提交 `2b0a4d9403d7831e04123c12181b6719eea75c79`，已推送并通过 Backend CI #5 的 Ubuntu 开发环境验证。Day 7 本机 HTTP 记录另绑定 `5fa9a40c1dd4f938a43737e892ebd637ff7f6663`。Day 26—Day 47 的本地验收与远程 CI 分别绑定对应的工作区和 `head_sha`。后续文档提交按自身 SHA 核对运行结果。

查看已记录的运行时，可在仓库页面选择 **Actions → Backend CI → 对应运行记录 → Backend checks**，核对完整提交 SHA，再展开环境版本、严格安装、`pip check` 和四项检查的实际日志。查看 CI #9、CI #11、CI #14、CI #16、CI #18、CI #21、CI #23、CI #25、CI #27、CI #29、CI #31、CI #33、CI #35、CI #37、CI #39、CI #41、CI #43、CI #45、CI #47、CI #49、CI #51、CI #53、CI #55、CI #57、CI #59、CI #61、CI #63、CI #65、CI #67、CI #69、CI #71、CI #73、CI #75、CI #77、CI #79、CI #81、CI #83、CI #85 或 CI #87 时还需单独检查 **Docker checks** 的构建、HTTP 与清理步骤。后续提交同样按自身 SHA 核对，不能用另一个 job 或旧 SHA 的成功代替。本批没有重新访问这些页面。参见 [GitHub 查看工作流运行历史](https://docs.github.com/en/actions/how-tos/monitor-workflows/view-workflow-run-history)。

## 下一阶段计划（尚未实施）

Day 47 的 PR 校验重构通过了 CI #87，后续文档提交通过了 CI #88。Day 48 完成容器实网验收，相关文档提交通过了 CI #89。Day 49 在 Windows 原生服务上分批验证了同一公开 PR 的四个接口。

Day 15 功能已随提交 `19c428b804f73a3e834a310e9174c55c6ae517db` 提交并推送，CI #23 的两个 job 均成功；本地与远程验收分别保留各自版本和环境，Day 13 的有效批量实网也保留原绑定。Day 16 功能已随提交 `68cc0f72f1686f88ef184f6803b7ce66edd987ee` 推送并通过 CI #25 的两个 job。Day 17 功能已随提交 `d5302c8ec45509dc1c3bec9e7518cf4b45957450` 推送并通过 CI #27 的两个 job。Day 18 功能已随提交 `e3ddd4dc51e1bf1913c7c23abcfda1ec4726d613` 推送并通过 CI #29 的两个 job。Day 19 功能已随提交 `3fc980bc4895110329df15f24f68db5c3e7352ef` 推送并通过 CI #31 的两个 job。Day 20 功能已推送并通过 CI #33 的两个 job。Day 21 功能已推送并通过 CI #35 的两个 job。Day 22 功能已推送并通过 CI #37 的两个 job。Day 23 功能已推送并通过 CI #39 的两个 job。Day 24 功能已推送并通过 CI #41 的两个 job。Day 25 功能已推送并通过 CI #43 的两个 job。Day 26 功能已推送并通过 CI #45 的两个 job。Day 27 功能已推送并通过 CI #47 的两个 job。Day 28 功能已推送并通过 CI #49 的两个 job。Day 29 已完成本地锁定环境及容器验收，功能提交也已通过 CI #51 的两个 job。Day 30 已完成本地锁定环境及容器验收，功能提交也已通过 CI #53 的两个 job。Day 31 已完成本地锁定环境及容器验收，功能提交也已通过 CI #55 的两个 job。Day 32 已完成本地锁定环境及容器验收，功能提交也已通过 CI #57 的两个 job。Day 33 已完成本地锁定环境及容器验收，功能提交也已通过 CI #59 的两个 job。Day 34 已完成本地锁定环境及容器验收，功能提交也已通过 CI #61 的两个 job。此前各日的失败和警告继续保留，尤其 Day 9 原验收器退出 `1`、Day 12 推送命令退出 `1`、下载截断和 TLS 中断，不因最终取得验收结果而改写或宣称根因已修复。

1. 如再次出现 Windows 原生直连超时，记录失败阶段、请求耗时和当时的匿名配额，分别排查网络超时与 GitHub 限流。
2. 如需验证 Ubuntu 原生纯运行环境，另建干净环境仅安装运行锁并独立验收，不能以 39 包开发环境或 Debian 容器代替。
3. 镜像发布、其他机器访问和访问限制、生产部署分别确定范围并授权验收。

应用级限流、缓存和覆盖率门槛也需要后续单独评估；本批未添加。

diff 与跨文件关系分析、整仓库扫描、AI 审查、私有仓库与 Token、评论发布、前端和数据库仍属于后续需要单独设计与确认的工作；PR 只读概览、单页文件列表、头提交单文件和最多三个文件的批量静态审查已实现，不再列为待开发功能。
