# AI Multi-Agent Code Review System

一个基于大语言模型的多 Agent 协作代码审查系统，自动审查 GitHub / GitLab / Gitee 的 Pull Request。

## 架构

```
PR 事件 → 贡献者画像 → [代码质量 ∥ 架构一致性 ∥ 风险评估] → 友好反馈 → 状态更新
```

5 个专业化 Agent 的 3 阶段流水线：

| Agent | 职责 |
|-------|------|
| ContributorProfiler | 分析贡献者历史，确定信任等级和审查深度 |
| CodeQualityAgent | 检查代码风格、类型、测试、文档 |
| ArchitectureConsistencyAgent | RAG 检索项目模式，检查架构一致性 |
| RiskAssessmentAgent | 正则 + LLM 双模式风险检测 |
| FriendlyFeedbackAgent | 合并发现，重写为鼓励性反馈 |

## 技术栈

- **后端**: Python 3.12, FastAPI, SQLAlchemy (async), ChromaDB
- **AI 引擎**: DeepSeek API (兼容 OpenAI 协议)
- **前端**: React 19, TypeScript, Vite 8, Tailwind CSS 4
- **部署**: Docker Compose

## 快速开始

### 1. 配置环境

```bash
cp .env.example .env
# 编辑 .env，填入 API_KEY
```

### 2. 启动后端

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 3. 启动前端

```bash
cd frontend
npm install
npm run dev
```

### 4. Docker 部署

```bash
docker-compose up -d
```

## 配置文件

在被审查的项目中创建 `.ai-review.yml`：

```yaml
version: "1"
review:
  depth: auto
  max_comments_per_review: 10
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
    - "vendor/**"
```

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查 |
| POST | `/api/webhook/github` | GitHub Webhook |
| POST | `/api/webhook/gitlab` | GitLab Webhook |
| POST | `/api/webhook/gitee` | Gitee Webhook |
| GET | `/api/projects` | 项目列表 |
| GET | `/api/reviews/:id` | 审查详情 |
| GET | `/api/dashboard/overview` | 仪表盘 |

## 测试

```bash
cd backend && pytest -v
# 12 passed
```

## 项目结构

```
backend/app/
├── agents/          # 5 个 AI Agent + 编排器
├── api/             # FastAPI 路由
├── models/          # SQLAlchemy 模型 (8 张表)
├── services/        # Git、RAG、Diff、配置、CI、通知
└── db/              # 数据库会话

frontend/src/
├── pages/           # Dashboard, Projects, Reviews
├── components/      # Layout, ReviewComment, Badge
└── api/             # API 客户端
```

## 详细文档

详见 [docs/PROJECT_DESCRIPTION.md](docs/PROJECT_DESCRIPTION.md)
