# AI 问答大模型接入配置说明

> 适用版本：2026-12-27（接口复验 121 项通过版）
> 代码位置：`backend/config.py`、`backend/services/llm_service.py`
> 一句话结论：**接入只需改 3 个环境变量并重启后端，不需要改任何业务代码**；系统已按 OpenAI 兼容协议实现，任何"OpenAI 兼容"的大模型服务都能直接对接。

---

## 1. 先说清三件事

1. **代码侧不需要改动。** `llm_service` 用的是 `openai` Python SDK 的 `chat.completions` 接口，只认三样东西：`base_url`、`api_key`、`model`。换供应商 = 换这三个值。
2. **当前环境已经填了真实网关，不是"没配所以不能用"。** 现在 `backend/.env` 里 `LLM_USE_MOCK=false`，指向聚合网关 `https://8888ok.cc/v1`，模型 `deepseek-v4-flash`。接口返回的是：
   ```json
   {"code": "SUBSCRIPTION_ACCESS_REQUIRED", "message": "该分组需要授权，请联系客服开通或者购买对应的套餐"}
   ```
   即 **Key 有效但所属分组没有额度/授权**。开通该分组套餐，或换成任意一个有余额的 OpenAI 兼容 Key，功能即可在线。
3. **当前问答并没有"挂掉"。** 调用失败会按设计降级为本地知识库模板作答，并在 Web / H5 / 小程序统一显示降级提示，`degraded=true`，不会伪造在线大模型结果。

---

## 2. 当前生效配置

配置文件：`backend/.env`（**不入版本库**，见第 8 节）

| 变量 | 当前值 | 说明 |
|---|---|---|
| `LLM_API_KEY` | 已配置（此处不显示） | 供应商控制台签发的 Key |
| `LLM_BASE_URL` | `https://8888ok.cc/v1` | 必须是 OpenAI 兼容根路径，通常以 `/v1` 结尾 |
| `LLM_MODEL` | `deepseek-v4-flash` | 必须是该网关真实存在的模型名 |
| `LLM_USE_MOCK` | `false` | `true` = 完全离线模板作答，不发起网络请求 |
| `LLM_TIMEOUT_SECONDS` | `20`（默认） | 单次请求超时秒数 |
| `LLM_FALLBACK_TO_MOCK` | `true`（默认） | 调用失败时降级到本地模板；设为 `false` 则直接返回 502 报错 |

代码默认值（`config.py` 第 74~79 行）：

```python
LLM_API_KEY = os.environ.get('LLM_API_KEY') or ''
LLM_BASE_URL = os.environ.get('LLM_BASE_URL') or ''
LLM_MODEL = os.environ.get('LLM_MODEL') or 'qwen-turbo'
LLM_USE_MOCK = _str_to_bool(os.environ.get('LLM_USE_MOCK', 'true'))
LLM_TIMEOUT_SECONDS = int(os.environ.get('LLM_TIMEOUT_SECONDS', 20))
LLM_FALLBACK_TO_MOCK = _str_to_bool(os.environ.get('LLM_FALLBACK_TO_MOCK', 'true'))
```

注意两个默认值陷阱：

- 不写 `LLM_USE_MOCK` 时默认是 **`true`（离线模板）**，配了 Key 也不会走网络。
- 不写 `LLM_BASE_URL` 时为空字符串，会直接抛 `LLM_API_KEY 未配置` 或连接异常。

---

## 3. 可选供应商配置示例

以下都是 OpenAI 兼容接口，改 `.env` 三行即可切换（模型名与价格以各官网为准，不要照抄旧文档）：

| 供应商 | `LLM_BASE_URL` | `LLM_MODEL` 示例 | 备注 |
|---|---|---|---|
| 阿里云百炼 DashScope（兼容模式） | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-turbo` / `qwen-plus` | 有免费额度，中文农业语料表现可用，适合答辩演示 |
| DeepSeek 官方 | `https://api.deepseek.com/v1` | `deepseek-chat` | 便宜、稳定，长上下文 |
| 当前聚合网关 | `https://8888ok.cc/v1` | `deepseek-v4-flash` | 需先开通分组套餐，否则 403 |
| OpenAI 官方 | `https://api.openai.com/v1` | `gpt-4o-mini` | 国内需自备网络条件 |
| 本地 Ollama（可选） | `http://127.0.0.1:11434/v1` | `qwen2.5:7b` | 需机器显存足够，接口键任意填 |

切换示例（以百炼为例）：

```ini
LLM_API_KEY=sk-xxxxxxxxxxxxxxxx
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL=qwen-turbo
LLM_USE_MOCK=false
```

改完 **重启后端** 才生效（配置在启动时读入，无热重载）。

---

## 4. 上线前验证三步

### 第一步：先用 curl 验证 Key 与模型（绕过我们自己的代码）

```powershell
$body = @{
  model = "qwen-turbo"
  messages = @(@{ role = "user"; content = "用一句话说明番茄早疫病的典型症状" })
} | ConvertTo-Json -Depth 5

Invoke-RestMethod -Uri "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions" `
  -Method Post -Headers @{ Authorization = "Bearer sk-你的Key" } `
  -ContentType "application/json" -Body $body
```

能返回 `choices[0].message.content` 就说明 Key、模型、网络都没问题；此步失败不要往下排查业务代码。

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
| `403 SUBSCRIPTION_ACCESS_REQUIRED` | **当前遇到的**：Key 有效但分组未开通/无额度 | 到网关控制台开通该分组套餐，或换供应商 |
| `404 model_not_found` | 模型名在该网关不存在 | 用网关文档里的准确模型名；`base_url` 与模型必须来自同一家 |
| `429 rate limit` | 超频或余额耗尽 | 降并发/换模型；演示前先确认余额 |
| `Timeout` / 连接失败 | 网络不可达或需要代理 | 提高 `LLM_TIMEOUT_SECONDS`，或换可直连的供应商 |
| 回答明显是模板 | 仍在降级 | 看后端日志里的 `LLM API调用失败` 具体原因 |

---

## 7. 资源与费用量级（只做量级参考，单价以官网为准）

- 单次问答的输入约 1500~3000 tokens（系统提示词 + 病害档案 + 检索到的知识片段），输出 500~1000 tokens。
- 演示与答辩通常几十次调用，用 `qwen-turbo` / `deepseek-chat` 这类低价模型，费用可以忽略。
- 若答辩现场网络不稳定，建议 **提前录一段在线问答的成功片段**，现场用降级模式兜底，避免现场 403/超时。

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
