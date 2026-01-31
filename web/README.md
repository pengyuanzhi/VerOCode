# VerOCode Web 应用

Web应用程序提供REST API、实时监控和可视化仪表板。

## 技术栈

### 后端
- **FastAPI** - 高性能异步Python Web框架
- **SQLAlchemy** - ORM和数据库管理
- **WebSocket** - 实时双向通信
- **Uvicorn** - ASGI服务器

### 前端
- **Vue.js 3** - 渐进式JavaScript框架
- **TypeScript** - 类型安全
- **ECharts** - 数据可视化
- **Tailwind CSS** - 实用优先CSS框架
- **WebSocket** - 实时连接

### 数据库
- **SQLite** - 默认开发数据库
- **PostgreSQL** - 生产环境（可选）

---

## 快速开始

### 1. 启动后端API

```bash
cd web/api

# 安装依赖
pip install -r requirements.txt

# 启动API服务器
uvicorn main:app --reload --port 5000

# 访问 API文档
# http://localhost:5000/docs
```

### 2. 启动前端开发服务器

```bash
cd web/frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev

# 访问应用
# http://localhost:5173
```

### 3. 使用Docker（推荐）

```bash
# 构建并启动完整应用
docker-compose up -d

# 访问Web UI
# http://localhost:8080

# 访问API文档
# http://localhost:8080/docs
```

---

## API 端点

### Projects

| 方法 | 端点 | 描述 |
|------|------|------|
| GET | `/api/v1/projects` | 列出所有项目 |
| POST | `/api/v1/projects` | 创建新项目 |
| GET | `/api/v1/projects/{id}` | 获取项目详情 |
| DELETE | `/api/v1/projects/{id}` | 删除项目 |

### Analysis

| 方法 | 端点 | 描述 |
|------|------|------|
| POST | `/api/v1/analysis/analyze` | 分析覆盖率数据 |
| POST | `/api/v1/analysis/generate-tests` | 生成测试套件 |

### Reports

| 方法 | 端点 | 描述 |
|------|------|------|
| GET | `/api/v1/reports/trends/{id}` | 获取覆盖率趋势 |
| GET | `/api/v1/reports/export/{id}` | 导出报告 |

### WebSocket

| 连接 | 描述 |
|------|------|
| `/api/v1/ws/monitor` | 实时监控WebSocket |

---

## WebSocket 实时通信

### 连接

```javascript
const ws = new WebSocket('ws://localhost:5000/api/v1/ws/monitor')

ws.onopen = () => {
  console.log('Connected')
}

ws.onmessage = (event) => {
  const data = JSON.parse(event.data)
  handleUpdate(data)
}
```

### 消息类型

#### coverage_update
```json
{
  "type": "coverage_update",
  "project_id": 1,
  "snapshot": {
    "id": 1,
    "coverage_percentage": 85.5,
    "mcdc_coverage": 77.8
  },
  "timestamp": "2025-01-31T12:00:00"
}
```

#### analysis_complete
```json
{
  "type": "analysis_complete",
  "snapshot_id": 123,
  "coverage_percentage": 85.5
}
```

---

## 数据库模型

### CoverageProject
- 项目基本信息
- 仓库URL
- 语言
- 安全标准

### CoverageSnapshot
- 覆盖率快照
- 时间戳
- 提交哈希
- 分支名称

### TrendAnalysis
- 趋势分析结果
- 覆盖率变化
- 统计数据

---

## 前端组件

### Dashboard
- 📊 覆盖率概览卡片
- 📈 趋势图表
- 🔥 MC/DC热力图
- 📋 最近快照列表

### Projects
- 📁 项目管理
- ➕ 新建项目
- ⚙️ 项目设置
- 📊 项目统计

### Analysis
- 📤 上传覆盖率数据
- 🔬 运行MC/DC分析
- 📝 生成测试套件
- 📥 下载报告

### Trends
- 📈 历史趋势图表
- 📊 覆盖率对比
- 📉 下降告警
- 📅 时间范围选择

---

## 使用示例

### 1. 创建项目并上传数据

```javascript
// 创建项目
const response = await fetch('/api/v1/projects', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    name: 'Flight Control',
    language: 'C',
    standard: 'DO-178C',
    level: 'DAL-A'
  })
})

const project = await response.json()

// 上传并分析数据
const formData = new FormData()
formData.append('listing_file', listingFile)
formData.append('coverage_data', coverageFile)
formData.append('project_id', project.id)

const analysis = await fetch('/api/v1/analysis/analyze', {
  method: 'POST',
  body: formData
})

const result = await analysis.json()
```

### 2. 订阅实时更新

```javascript
const ws = new WebSocket('ws://localhost:5000/api/v1/ws/monitor')

ws.onopen = () => {
  // 订阅项目更新
  ws.send(JSON.stringify({
    type: 'subscribe',
    project_id: 1
  }))
}

ws.onmessage = (event) => {
  const data = JSON.parse(event.data)

  if (data.type === 'coverage_update') {
    // 更新UI
    updateCoverageChart(data.snapshot)
  }
}
```

### 3. 获取趋势数据

```javascript
const response = await fetch('/api/v1/reports/trends/1?days=30')
const trends = await response.json()

console.log('Trend direction:', trends.trend_direction)
console.log('Coverage change:', trends.trend_data)
```

---

## 部署

### 开发环境

```bash
# 后端
cd web/api
uvicorn main:app --reload

# 前端（新终端）
cd web/frontend
npm run dev
```

### 生产环境

#### Docker Compose（推荐）
```bash
docker-compose -f docker-compose.yml up -d
```

#### Kubernetes
```bash
kubectl apply -f k8s/
```

#### 传统部署
```bash
# 后端
gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app

# 前端（构建后）
npm run build
# 使用nginx提供dist目录
```

---

## 环境变量

```bash
# Database
DATABASE_URL=sqlite:///./verocode.db
# 或
DATABASE_URL=postgresql://user:pass@localhost/verocode

# API
API_HOST=0.0.0.0
API_PORT=5000
API_RELOAD=true
API_LOG_LEVEL=info

# CORS
CORS_ORIGINS=http://localhost:5173,http://localhost:8080

# WebSocket
WS_HEARTBEAT_INTERVAL=30
WS_MAX_CONNECTIONS=100
```

---

## 开发指南

### 添加新的API端点

```python
# web/api/routes/custom.py
from fastapi import APIRouter, Depends

router = APIRouter(prefix="/api/v1/custom")

@router.get("/endpoint")
async def custom_endpoint():
    return {"message": "Custom endpoint"}

# 在main.py中注册
app.include_router(router, tags=["custom"])
```

### 添加新的Vue组件

```vue
<!-- web/frontend/src/components/MyComponent.vue -->
<template>
  <div class="my-component">
    <!-- Component template -->
  </div>
</template>

<script setup lang="ts">
// Component logic
</script>
```

---

## 性能优化

### 后端优化
- 数据库连接池
- 异步I/O
- 缓存查询结果
- 后台任务处理

### 前端优化
- 虚拟滚动（大数据集）
- 图表懒加载
- 防抖/节流
- 组件懒加载

---

## 监控和日志

### 日志
```python
import logging

logger = logging.getLogger(__name__)
logger.info("API started")
```

### 指标
- API响应时间
- WebSocket连接数
- 数据库查询时间
- 内存使用

---

## 安全

### 认证（未来）
- JWT Token认证
- API Key认证
- OAuth 2.0

### 权限（未来）
- 基于角色的访问控制
- 项目级权限
- API访问限制

---

## 故障排除

### WebSocket连接失败
```javascript
// 检查连接状态
ws.onclose = (event) => {
  console.log('WebSocket closed:', event.code, event.reason)
}

// 自动重连
let reconnectInterval
function reconnect() {
  reconnectInterval = setInterval(() => {
    ws = new WebSocket(ws.url)
    setupWebSocket()
  }, 5000)
}
```

### 数据库锁定
```bash
# SQLite锁定问题
# 检查是否有其他进程持有锁
lsof verocode.db

# 使用WAL模式
python -c "from api.database import engine; engine.execute('PRAGMA wal=True;')"
```

---

## 未来扩展

- [ ] 用户认证和授权
- [ ] 文件上传和管理
- [ ] 报告模板系统
- [ ] 邮件通知
- [ ] 与CI/CD集成
- [ ] 移动应用
- [ ] 插件系统
- [ ] 多租户支持
