# AI Code Review Agent

基于 DeepSeek + LangChain 的智能代码审查 Agent。

解决的核心问题：
1. **Token 超限** — 按文件边界分块 Review，支持任意大小的 PR
2. **建议不可执行** — 结构化输出，要求具体行号、严重度、分类和修复建议
3. **成本过高** — 两层 Review 策略：快速扫描 + 深度 Review，只在问题文件上消耗 token

## 快速开始

```bash
# 安装依赖（uv 自动读取 uv.lock 保证版本一致）
uv sync

# 设置环境变量
export DEEPSEEK_API_KEY=your-key

# Review 一个 diff 文件
echo 'diff --git a/app.py b/app.py
--- a/app.py
+++ b/app.py
@@ -1,3 +1,5 @@
 import os
+import sys
 def hello():
-    print("hi")
+    print("hello world")
' | uv run python -m src.main diff --stdin

# Review GitHub PR（需要 GITHUB_TOKEN）
export GITHUB_TOKEN=your-github-token
uv run python -m src.main pr --repo owner/repo --pr 123 --comment
```

## 项目结构

```
src/
  config.py          # 环境变量配置
  models.py          # Pydantic 结构化输出模型
  splitter.py        # 按文件边界分块 Diff
  github_client.py   # GitHub API 客户端
  reviewer.py        # 核心审查逻辑（快速扫描 + 深度 Review）
  main.py            # CLI 入口
tests/
  test_splitter.py   # 单元测试
```

## 环境变量

| 变量 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `DEEPSEEK_API_KEY` | 是 | - | DeepSeek API Key |
| `DEEPSEEK_BASE_URL` | 否 | `https://api.deepseek.com` | API Base URL |
| `FAST_MODEL` | 否 | `deepseek-chat` | 快速扫描模型 |
| `DEEP_MODEL` | 否 | `deepseek-chat` | 深度审查模型 |
| `GITHUB_TOKEN` | PR 模式必填 | - | GitHub Personal Access Token |
| `CHUNK_SIZE` | 否 | `4000` | 分块大小（字符数） |
| `CHUNK_OVERLAP` | 否 | `200` | 分块重叠字符数 |

## 两层审查策略

```
PR Diff → 快速扫描(deepseek-chat) → 标记问题文件 → 深度 Review(deepseek-chat)
                                         ↓
                                   按文件边界分块
                                         ↓
                              结构化输出(JSON) → Markdown 报告
```

快速扫描只消耗少量 token 识别需要深入审查的文件，深度 Review 只针对这些文件执行，避免对无关变更浪费 token。

## 输出示例

```
## AI Code Review Report

**Quality Score: 5/10**

**Summary:** Found 4 issues: 1 high, 1 medium, 2 low severity.

### 🔴 Issue #1: [HIGH] security

**File:** `app.py`
**Line:** 8

**Description:** SQL injection vulnerability

**Suggestion:**
Use parameterized queries:
cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
```
