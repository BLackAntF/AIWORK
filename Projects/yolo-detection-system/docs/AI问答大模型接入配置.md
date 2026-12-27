# AI 问答大模型接入配置说明

> 初版：2026-12-27（接口复验 121 项通过版）
> 最后更新：2026-12-27 16:20（切换至智谱 GLM-4.7-Flash 并完成在线/流式/Web 实测）
> 代码位置：`backend/config.py`、`backend/services/llm_service.py`
> 一句话结论：**接入只需改 `.env` 并重启后端，不需要改业务代码**；系统按 OpenAI 兼容协议实现。思考型模型（智谱 GLM-4.7+、DeepSeek Flash 等）还需设置 `LLM_DISABLE_THINKING=true` 与足够大的 `LLM_MAX_TOKENS`，否则回答可能被思维链挤占输出预算而截断。

---

## 1. 先说清三件事

1. **业务代码不需要随供应商改动。** `llm_service` 用的是 `openai` Python SDK 的 `chat.completions` 接口；换供应商主要换 `base_url`、`api_key`、`model` 三个值。仅当新模型默认开启思考模式时，需要通过 `LLM_DISABLE_THINKING` 传供应商兼容的关闭参数。
2. **当前环境已切换到智谱官方免费模型并验证在线。** `backend/.env` 中 `LLM_USE_MOCK=false`，指向 `https://open.bigmodel.cn/api/paas/v4`，模型 `glm-4.7-flash`，并设置 `LLM_DISABLE_THINKING=true`、`LLM_MAX_TOKENS=4096`、`LLM_TIMEOUT_SECONDS=60`。2026-12-27 16:12~16:15 的非流式、SSE 流式、Web 页面三项实测均为 `degraded=false`。
3. **旧聚合网关已弃用。** 原 `https://8888ok.cc/v1`（模型 `deepseek-v4-flash`）在 2026-12-27 16:00 前后复测仍返回 HTTP 403；此前响应体为 `SUBSCRIPTION_ACCESS_REQUIRED`（Key 有效但分组未授权/无套餐）。未再向该站充值，旧 Key 建议在其控制台删除或重置。
4. **问答并没有"挂掉"。** 调用失败会按设计降级为本地知识库模板作答，并在 Web / H5 / 小程序统一显示降级提示，`degraded=true`，不会伪造在线大模型结果。

---

## 2. 当前生效配置

配置文件：`backend/.env`（**不入版本库**，见第 8 节）

| 变量 | 当前 `.env` 值 | 说明 |
|---|---|---|
| `LLM_API_KEY` | 已配置（智谱 Key，名称 `tomato-backend`；此处不显示） | 智谱控制台「标准 API key」签发 |
| `LLM_BASE_URL` | `https://open.bigmodel.cn/api/paas/v4` | OpenAI 兼容根路径（智谱路径版本是 `v4`，不是 `/v1`） |
| `LLM_MODEL` | `glm-4.7-flash` | 智谱当前免费模型 ID（200K 上下文） |
| `LLM_USE_MOCK` | `false` | `true` = 完全离线模板作答，不发起网络请求 |
| `LLM_TIMEOUT_SECONDS` | `60` | 单次请求超时秒数；免费模型长回答较慢，已从默认 20 调高 |
| `LLM_FALLBACK_TO_MOCK` | `true`（代码默认） | 调用失败时降级到本地模板；设为 `false` 则直接返回 502 报错 |
| `LLM_MAX_TOKENS` | `4096` | 输出 token 上限；六段式回答实测约 1.3k~2k tokens，旧值 1000 会截断 |
| `LLM_DISABLE_THINKING` | `true` | 通过 `extra_body.thinking.type=disabled` 关闭思考模式；智谱 GLM-4.7 系列与 DeepSeek Flash 均默认开启思考 |

代码默认值（`config.py`）：

```python
LLM_API_KEY = os.environ.get('LLM_API_KEY') or ''
LLM_BASE_URL = os.environ.get('LLM_BASE_URL') or ''
LLM_MODEL = os.environ.get('LLM_MODEL') or 'qwen-turbo'
LLM_USE_MOCK = _str_to_bool(os.environ.get('LLM_USE_MOCK', 'true'))
LLM_TIMEOUT_SECONDS = int(os.environ.get('LLM_TIMEOUT_SECONDS', 20))
LLM_FALLBACK_TO_MOCK = _str_to_bool(os.environ.get('LLM_FALLBACK_TO_MOCK', 'true'))
LLM_MAX_TOKENS = int(os.environ.get('LLM_MAX_TOKENS', '4096'))
LLM_DISABLE_THINKING = _str_to_bool(os.environ.get('LLM_DISABLE_THINKING', 'false'))
```

注意三个默认值陷阱：

- 不写 `LLM_USE_MOCK` 时默认是 **`true`（离线模板）**，配了 Key 也不会走网络。
- 不写 `LLM_BASE_URL` 时为空字符串，会直接抛 `LLM_API_KEY 未配置` 或连接异常。
- 智谱 GLM-4.7 系列、DeepSeek Flash 等**默认开启思考模式**：若保持 `LLM_DISABLE_THINKING=false` 且 `LLM_MAX_TOKENS=1000`，思维链可能耗尽输出预算，正式回答被截断甚至 `content` 为空。当前 `.env` 已关闭思考并把上限调到 4096。

---

## 3. 可选供应商配置示例

以下都是 OpenAI 兼容接口，改 `.env` 后重启即可切换（模型名与价格以各官网为准，不要照抄旧文档）：

| 供应商 | `LLM_BASE_URL` | `LLM_MODEL` 示例 | 备注（2026-12-27 核实） |
|---|---|---|---|
| **智谱开放平台（当前使用）** | `https://open.bigmodel.cn/api/paas/v4` | `glm-4.7-flash` | GLM-4.7-Flash / GLM-4-Flash-250414 当前调用免费；GLM-4.7 系列默认开启思考，建议 `LLM_DISABLE_THINKING=true`；免费模型有限流，额度以控制台为准 |
| DeepSeek 官方 | `https://api.deepseek.com/v1` | `deepseek-flash` | 按量计费；Flash 默认思考且 effort=high，建议同样关闭思考或上调 token 上限。旧名 `deepseek-v4-flash` 官方仍路由到新模型 |
| 阿里云百炼（兼容模式） | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-flash` | 新人免费额度 90 天、范围以控制台为准；`qwen-flash` 为 Qwen3 融合思考模型，可能需要额外的 `enable_thinking=false` 参数（与智谱字段不同，当前代码未内置） |
| 硅基流动 | `https://api.siliconflow.cn/v1` | 以控制台免费模型名为准 | 实名后有免费模型区/体验额度，模型名随平台调整 |
| OpenAI 官方 | `https://api.openai.com/v1` | `gpt-4o-mini`（以官方模型列表为准） | 国内需自备网络条件；不识别 `thinking` 字段时保持 `LLM_DISABLE_THINKING=false` |
| 本地 Ollama（可选） | `http://127.0.0.1:11434/v1` | `qwen2.5:7b` | 需机器显存/内存足够，接口 Key 任意填；同样保持思考开关为 false |

切换示例（当前智谱配置）：

```ini
LLM_API_KEY=xxxxxxxxxxxxxxxx.xxxxxxxxxxxxxxxx
LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
LLM_MODEL=glm-4.7-flash
LLM_USE_MOCK=false
LLM_MAX_TOKENS=4096
LLM_DISABLE_THINKING=true
LLM_TIMEOUT_SECONDS=60
```

改完 **重启后端** 才生效（配置在启动时读入，无热重载；`LLMService` 还会缓存首次创建的 OpenAI 客户端）。

---

## 4. 上线前验证三步

### 第一步：先用官方接口验证 Key 与模型（绕过我们自己的代码）

```powershell
$body = @{
  model = "glm-4.7-flash"
  messages = @(@{ role = "user"; content = "用一句话说明番茄早疫病的典型症状" })
  max_tokens = 2048
  thinking = @{ type = "disabled" }   # 关闭默认思考，避免小 max_tokens 截断
} | ConvertTo-Json -Depth 5

Invoke-RestMethod -Uri "https://open.bigmodel.cn/api/paas/v4/chat/completions" `
  -Method Post -Headers @{ Authorization = "Bearer 你的Key" } `
  -ContentType "application/json; charset=utf-8" `
  -Body ([System.Text.Encoding]::UTF8.GetBytes($body))
```

能返回 `choices[0].message.content` 且 `finish_reason=stop` 就说明 Key、模型、网络都没问题；此步失败不要往下排查业务代码。若返回 `429 code=1305 该模型当前访问量过大`，属于免费模型繁忙/限流，可稍等重试或临时换供应商。

### 第二步：验证后端是否真的走了在线模型

```powershell
$tok = (Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/auth/login" -Method Post `
  -Body (@{username="admin";password="password123"} | ConvertTo-Json) -ContentType "application/json").data.access_token

$r = Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/knowledge/ask" -Method Post `
  -Headers @{ Authorization = "Bearer $tok" } -ContentType "application/json" `
  -Body (@{ question = "番茄晚疫病怎么防治" } | ConvertTo-Json)

$r.data.degraded      # 期望 false
$r.data.answer        # 期望是模型生成的长文本，而非模板填空
```

### 第三步：页面确认

打开 AI 问答问一句，页面**不再出现**"本地知识库降级"提示，且回答结构符合系统提示词要求的「诊断结论 / 置信度评估 / 症状依据 / 防治方案 / 药剂推荐 / 注意事项」。

---

## 5. 失败时的行为（容错设计）

| 场景 | `LLM_FALLBACK_TO_MOCK=true`（默认） | `=false` |
|---|---|---|
| Key 无效 / 未授权（401、403） | 记 error 日志 + 本地模板作答 + `degraded=true` + 前端提示 | 接口返回 502「AI 服务暂时不可用」 |
| 模型名不存在（404） | 同上 | 同上 |
| 超时 / 限流（429） | 同上 | 同上 |
| `LLM_USE_MOCK=true` | 完全离线，不联网，`degraded=true` | 同左 |

流式接口（SSE）与非流式走同一套降级逻辑，降级时仍会逐字输出模板文本并给出 `degraded` 标记，前端据此显示提示。

---

## 6. 常见错误码对照

| 返回 | 含义 | 处理 |
|---|---|---|
| `401 invalid_api_key` | Key 错、过期、多了空格 | 重新粘贴 Key，注意不要带引号 |
| `403 SUBSCRIPTION_ACCESS_REQUIRED` | 旧聚合网关问题（2026-12-27 复测仍为 403）：Key 有效但分组未开通/无额度 | 不再向第三方中转站充值；已切换智谱官方 |
| `404 model_not_found` | 模型名在该平台不存在 | 用平台文档里的准确模型 ID；`base_url` 与模型必须来自同一家（如智谱路径为 `/api/paas/v4`） |
| `429` / `code=1305` | 免费模型繁忙、触发速率/并发限制（实测默认思考请求曾遇到一次 `该模型当前访问量过大`，紧随其后的关闭思考请求成功） | 稍等重试、降低连续提问频率；答辩现场可提前预热或备用 DeepSeek/百炼 Key；持续限流时切换模型 |
| `Timeout` / 连接失败 | 网络不可达或需要代理 | 提高 `LLM_TIMEOUT_SECONDS`，或换可直连的供应商 |
| 回答明显是模板 | 仍在降级 | 看后端日志里的 `LLM API调用失败` 具体原因 |

---

## 7. 资源与费用量级（2026-12-27 核实，单价以官网实时页面为准）

- 单次问答输入约 1500~3000 tokens（系统提示词 + 病害档案 + 检索片段；带检测上下文时更长）；按本次实测，六段式中文回答约 650~1900 字，输出 token 约 1.3k~2k，因此 `LLM_MAX_TOKENS=4096` 留有余量。
- **智谱 `glm-4.7-flash`**：[定价页](https://docs.bigmodel.cn/cn/guide/start/pricing)标注 GLM-4.7-Flash / GLM-4-Flash-250414 当前输入输出均免费；免费模型有并发与速率限制，具体以控制台「速率限制」页为准。
- **DeepSeek `deepseek-flash`**：[官方定价](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)为高峰输入（缓存未命中）2 元/百万 tokens、输出 8 元/百万 tokens，空闲时段半价；按每次 3k 输入 + 2k 输出估算，约 0.02 元/次量级。
- **阿里百炼 `qwen-flash`**：[模型价格页](https://help.aliyun.com/zh/model-studio/qwen-flash)显示华北 2（北京）、输入 ≤128K 档为输入 0.15 元/百万 tokens、输出 1.5 元/百万 tokens；新人免费额度规则见[免费额度文档](https://help.aliyun.com/zh/model-studio/new-free-quota/)（有效期 90 天，仅北京地域，模型范围以控制台为准）。
- 演示与答辩通常几十次调用；即便用付费低价模型，成本也很低。免费模型的主要风险不是费用而是高峰期限流（见第 6 节 `429/1305`）。
- 若答辩现场网络不稳定，建议 **提前录一段在线问答的成功片段**，现场用降级模式兜底，避免现场 429/超时。

---

## 8. 安全约定

1. `backend/.env` **不进版本库**（已加入忽略规则），仓库里只保留 `backend/.env.example` 模板。
2. Key 只放后端，绝不能写进前端代码或 `VITE_*` 变量（前端打包后等于公开）。
3. 录屏、截图、答辩文档里对 Key 打码；如已外泄，立即在控制台吊销重签。
4. 换 Key 后必须重启后端；进程内的 OpenAI client 会缓存第一次读到的配置。

---

## 9. 切回完全离线（无外网演示）

```ini
LLM_USE_MOCK=true
```

重启后端即可。此时问答、知识检索、检测全部本地可跑，页面会显示降级提示，适合无网络环境的保底演示。

---

## 10. 变更与实测记录（2026-12-27）

**背景**：原聚合网关 `https://8888ok.cc/v1` 的 `deepseek-v4-flash` 在当日 16:00 前后复测仍返回 HTTP 403（`SUBSCRIPTION_ACCESS_REQUIRED`），决定切换到官方平台。

**控制台操作**：

- 16:05 在智谱开放平台「标准 API key」创建 Key，名称 `tomato-backend`，Key ID `d2264e...039fc`；完整 Key 仅写入本机 `backend/.env`（已被 `.gitignore` 忽略），未写入文档、日志与 Git。
- 控制台已有一个当日 16:00 创建的 Key（掩码 `b563...7810`），因列表只显示掩码、明文仅创建时可见，故新建专用 Key；旧 Key 可由用户自行在控制台删除。

**代码与配置变更**：

- `backend/config.py`：新增 `LLM_MAX_TOKENS`（默认 4096）与 `LLM_DISABLE_THINKING`（默认 false）。
- `backend/services/llm_service.py`：新增 `_build_create_options()` 统一组装参数；普通与流式两处 `create()` 改为复用该方法；开启开关时传 `extra_body={"thinking": {"type": "disabled"}}`。
- `backend/.env`：切换为智谱端点与 `glm-4.7-flash`，设置 `LLM_USE_MOCK=false`、`LLM_MAX_TOKENS=4096`、`LLM_DISABLE_THINKING=true`、`LLM_TIMEOUT_SECONDS=60`。
- `backend/.env.example`：示例改为智谱免费模型并补充新变量说明。
- `backend/requirements.txt`：放开 `openai>=1.0.0`（当前环境实测版本 1.59.6；原行被注释，换新环境会漏装）。
- 新增 `backend/tests/test_llm_service.py`：7 项离线测试，覆盖参数组装、在线/流式返回、失败降级与配置加载。

**验证结果**：

| 验证项 | 结果 |
|---|---|
| 新增 LLM 单元测试 | 7 passed |
| `tests/test_params_utils.py` | 14 passed |
| `tests/test_new_features_1029.py` | 42 passed |
| 官方接口直连（关闭思考，max_tokens=2048） | `finish_reason=stop`，输出 1270 completion tokens，`reasoning_tokens=0` |
| `POST /api/knowledge/ask`（非流式，含 3 条知识来源） | `code=0`、`degraded=false`、回答 650 字、耗时约 10.2s |
| 流式 `POST /api/knowledge/ask`（带检测上下文） | 650 个 `delta` + 1 个 `done`，答案 1014 字、`degraded=false`、耗时约 12.1s |
| Web 端 `/knowledge` 真实提问 | 六段结构完整、3 条引用来源，`.degraded-tip` 数量为 0 |

**遗留风险**：免费模型出现过一次 `HTTP 429 / code=1305 该模型当前访问量过大`（默认思考请求），紧随其后的关闭思考请求成功；说明免费额度可用，但高峰期限流客观存在。若答辩现场连续提问遇 429，系统会自动降级为本地模板并显示提示；重要演示建议另备一个 DeepSeek 或百炼的小额付费 Key，切换 `.env` 后重启即可。
