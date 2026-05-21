# AI Multi-Agent Code Review System

## 项目概述

AI Multi-Agent Code Review 是一个基于大语言模型的多 Agent 协作代码审查系统，能够自动对 GitHub、GitLab、Gitee 平台的 Pull Request 进行智能审查。系统采用 5 个专业化 Agent 的 3 阶段流水线架构，从代码质量、架构一致性和安全风险三个维度进行全面分析，并以鼓励性、教育性的方式向贡献者提供建设性反馈。

## 核心特性

- **多平台支持** — 无缝集成 GitHub、GitLab、Gitee，统一的 Webhook 事件处理
- **5 Agent 协作流水线** — 贡献者画像、代码质量、架构一致性、风险评估、友好反馈
- **智能信任等级** — 根据贡献者历史自动调整审查深度（新贡献者深度审查、核心成员轻量审查）
- **RAG 增强** — 基于 ChromaDB 的项目架构模式检索，确保审查符合项目规范
- **双模式风险检测** — 正则模式匹配（即时、零成本）+ LLM 语义分析（深度理解）
- **可配置审查** — 通过 `.ai-review.yml` 自定义审查规则、忽略文件、Agent 开关

## 技术架构

### 系统流程

```
PR 事件触发 (GitHub/GitLab/Gitee Webhook)
        │
        ▼
┌─────────────────────────┐
│  Phase 1: 贡献者画像    │  ← 查询数据库，确定信任等级和审查深度
│  (ContributorProfiler)  │
└───────────┬─────────────┘
            │
            ▼
┌───────────────────────────────────────────────────────────┐
│  Phase 2: 并行分析 (asyncio.gather)                       │
│  ┌─────────────┐  ┌─────────────────┐  ┌───────────────┐  │
│  │ 代码质量    │  │ 架构一致性      │  │ 风险评估      │  │
│  │ (Quality)   │  │ (Architecture)  │  │ (Risk)        │  │
│  │             │  │  + ChromaDB RAG │  │  正则 + LLM   │  │
│  └─────────────┘  └─────────────────┘  └───────────────┘  │
└───────────┬───────────────────────────────────────────────┘
            │
            ▼
┌─────────────────────────┐
│  Phase 3: 友好反馈      │  ← 合并、去重、重写为鼓励性语言
│  (FeedbackAgent)        │
└───────────┬─────────────┘
            │
            ▼
    提交评论到平台 + 更新 PR 状态
```

### 技术栈

| 层级 | 技术 |
|------|------|
| **后端** | Python 3.12, FastAPI, SQLAlchemy (async), Pydantic Settings |
| **AI 引擎** | OpenAI SDK (兼容 DeepSeek/Anthropic)，可配置 base_url 和模型 |
| **向量数据库** | ChromaDB (持久化项目架构模式) |
| **关系数据库** | SQLite + aiosqlite (开发)，可扩展 PostgreSQL |
| **前端** | React 19, TypeScript, Vite 8, Tailwind CSS 4, Recharts |
| **部署** | Docker Compose, Uvicorn |

## Agent 详解

### 1. ContributorProfiler — 贡献者画像

分析贡献者的历史行为，确定审查策略。

| 信任等级 | 审查深度 | 触发条件 |
|----------|----------|----------|
| newcomer | deep | 首次贡献或 PR < 3 |
| active | moderate | PR 合并率 ≥ 60%，PR ≥ 3 |
| core | light | PR 合并率 ≥ 85%，PR ≥ 15 |

### 2. CodeQualityAgent — 代码质量

检查代码风格、类型安全、测试覆盖、文档完整性。根据信任等级过滤文件：
- **core** — 仅审查新增文件或变更 > 50 行的文件
- **active** — 跳过纯格式化变更
- **newcomer** — 审查所有文件

### 3. ArchitectureConsistencyAgent — 架构一致性

使用 RAG 检索项目历史架构模式，检查新代码是否符合既定规范。支持自动检测：
- 路由层 (routing)
- 服务层 (service_layer)
- 数据访问层 (data_access)
- 模型层 (model)
- 错误处理 (error_handling)
- 日志 (logging)
- 创建型模式 (creational_pattern)

### 4. RiskAssessmentAgent — 风险评估

**正则模式匹配（7 个内置规则）**：

| 类别 | 规则 | 严重程度 |
|------|------|----------|
| 安全 | SQL 注入 (字符串拼接查询) | blocker |
| 安全 | 硬编码密钥/密码 | blocker |
| 安全 | 命令注入 (os.system) | blocker |
| 安全 | 不安全反序列化 (pickle) | blocker |
| 性能 | N+1 查询 (循环内数据库调用) | warning |
| 性能 | 大文件全量读取 | suggestion |
| 性能 | 异步上下文中的同步 sleep | warning |

**LLM 语义分析** — 深度理解代码逻辑，发现正则无法覆盖的潜在风险。

### 5. FriendlyFeedbackAgent — 友好反馈

将所有 Agent 的发现合并、去重、按严重程度排序，重写为鼓励性、教育性的评论。支持多语言（根据贡献者 `preferred_language` 自动切换）。

## 数据模型

8 张核心表：

```
projects ──< contributors
   │             │
   ├──< pull_requests ──< reviews ──< review_comments ──< feedback_ratings
   │
   ├──< architecture_docs
   │
   └──< risk_patterns
```

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查 |
| POST | `/api/webhook/github` | GitHub Webhook 接收 |
| POST | `/api/webhook/gitlab` | GitLab Webhook 接收 |
| POST | `/api/webhook/gitee` | Gitee Webhook 接收 |
| GET | `/api/projects` | 项目列表 |
| GET | `/api/projects/{id}` | 项目详情 |
| GET | `/api/reviews/{id}` | 审查详情 |
| GET | `/api/dashboard/overview` | 仪表盘概览 |

## 前端页面

| 路径 | 页面 | 功能 |
|------|------|------|
| `/` | Dashboard | 总览统计（项目数、PR 数、审查数、阻断数）+ 工作原理说明 |
| `/projects` | ProjectsList | 项目列表，显示平台和状态 |
| `/projects/:id` | ProjectDetail | 项目配置、仓库地址、活跃状态 |
| `/reviews/:id` | ReviewDetail | 审查评论（按严重程度分组）、反馈评分 |

## 配置文件

在项目根目录创建 `.ai-review.yml`：

```yaml
version: "1"

review:
  depth: auto              # auto / strict / relaxed
  max_comments_per_review: 10
  auto_approve_trust_level: core

agents:
  code_quality:
    enabled: true
  architecture:
    enabled: true
  risk_assessment:
    enabled: true

files:
  ignore:
    - "*.md"
    - "docs/**"
    - "*.lock"
    - "vendor/**"
    - "node_modules/**"

trust_levels:
  newcomer_threshold: 3
  core_threshold: 15
  merge_rate_active: 0.6
  merge_rate_core: 0.85
```

## 快速开始

### 环境要求

- Python 3.12+
- Node.js 18+
- DeepSeek / Anthropic / OpenAI API Key

### 后端启动

```bash
cd backend
pip install -r requirements.txt
# 配置 .env 中的 API_KEY
uvicorn app.main:app --reload
```

### 前端启动

```bash
cd frontend
npm install
npm run dev
```

### Docker 部署

```bash
# 配置 .env
docker-compose up -d
```

## 项目结构

```
ai-multi-agent-code-review/
├── backend/
│   ├── app/
│   │   ├── agents/          # 5 个 AI Agent + 编排器
│   │   │   ├── prompts/     # Agent 系统提示词
│   │   │   ├── base.py      # Agent 基类 (LLM 调用)
│   │   │   ├── context.py   # 审查上下文数据结构
│   │   │   └── orchestrator.py  # 3 阶段流水线编排
│   │   ├── api/             # FastAPI 路由
│   │   ├── models/          # SQLAlchemy ORM 模型 (8 张表)
│   │   ├── services/        # 业务服务层
│   │   │   ├── git_service.py       # GitHub/GitLab/Gitee API
│   │   │   ├── rag_service.py       # ChromaDB 向量检索
│   │   │   ├── pattern_matching.py  # 正则风险模式
│   │   │   ├── diff_parser.py       # Diff 解析
│   │   │   └── config_parser.py     # 配置文件解析
│   │   └── db/              # 数据库初始化
│   └── tests/               # 单元测试 (12 个)
├── frontend/
│   └── src/
│       ├── pages/           # 4 个页面组件
│       ├── components/      # 4 个通用组件
│       └── api/             # API 客户端
├── scripts/                 # 数据库初始化 & 种子数据
└── docker-compose.yml       # 容器编排
```

## 测试验证

- **单元测试**: 12/12 通过
  - 编排器流水线 (3 个)
  - 配置解析器 (3 个)
  - Diff 解析器 (2 个)
  - 忽略匹配器 (4 个)
- **Agent 流水线**: 代码质量 6 + 风险评估 2 + 反馈 6 = 完整通过
- **API 端点**: 健康检查、Dashboard、Projects 均正常响应
- **前端构建**: TypeScript 编译无错误，Vite 构建成功
