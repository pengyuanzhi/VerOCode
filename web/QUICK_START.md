# VerOCode Web 应用 - 使用指南

## 🌐 Web功能概览

VerOCode现在提供完整的Web应用，包括：

### ✅ REST API服务
- FastAPI异步框架
- 自动化API文档（Swagger/ReDoc）
- 请求验证和错误处理
- CORS支持

### ✅ 数据库持久化
- SQLite/PostgreSQL支持
- 项目管理
- 历史快照存储
- 趋势分析

### ✅ WebSocket实时监控
- 实时覆盖率更新
- 多客户端广播
- 项目订阅机制
- 连接状态管理

### ✅ Web UI仪表板
- Vue.js 3单页应用
- 实时数据可视化
- ECharts图表
- 响应式设计

---

## 🚀 快速启动

### 方式1: 使用Docker（推荐）

```bash
# 完整Web应用
docker-compose -f docker-compose.yml up -d

# 访问服务
open http://localhost:8080  # Web UI
open http://localhost:5000/docs  # API文档
```

### 方式2: 本地开发

```bash
# 终端1: 启动后端API
cd web/api
pip install -r requirements.txt
uvicorn main:app --reload

# 终端2: 启动前端开发服务器
cd web/frontend
npm install
npm run dev

# 访问应用
open http://localhost:5173  # 前端
open http://localhost:5000/docs  # API文档
```

---

## 📡 API 使用示例

### 1. 创建项目

```bash
curl -X POST "http://localhost:5000/api/v1/projects/" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Flight Control System",
    "description": "Safety-critical flight control software",
    "repository_url": "https://github.com/user/flight-control",
    "language": "C",
    "standard": "DO-178C",
    "level": "DAL-A"
  }'
```

### 2. 上传并分析覆盖率数据

```bash
curl -X POST "http://localhost:5000/api/v1/analysis/analyze" \
  -F "project_id=1" \
  -F "listing_file=@/path/to/listing.txt" \
  -F "coverage_data=@/path/to/coverage.cov" \
  -F "enable_mcdc=true" \
  -F "source_language=C"
```

### 3. 获取趋势数据

```bash
curl -X GET "http://localhost:5000/api/v1/reports/trends/1?days=30" \
  -H "accept: application/json"
```

---

## 🔌 WebSocket 实时监控

### JavaScript客户端

```javascript
// 连接WebSocket
const ws = new WebSocket('ws://localhost:5000/api/v1/ws/monitor')

// 连接成功
ws.onopen = () => {
  console.log('✓ Connected to VerOCode monitoring')

  // 订阅项目更新
  ws.send(JSON.stringify({
    type: 'subscribe',
    project_id: 1
  }))
}

// 接收消息
ws.onmessage = (event) => {
  const data = JSON.parse(event.data)

  switch(data.type) {
    case 'coverage_update':
      console.log('Coverage updated:', data.snapshot.coverage_percentage)
      // 更新UI
      updateCoverageChart(data.snapshot)
      break

    case 'analysis_complete':
      console.log('Analysis completed!')
      showNotification('Analysis completed successfully')
      break

    case 'subscribed':
      console.log('Subscribed to project:', data.project_id)
      break
  }
}

// 错误处理
ws.onerror = (error) => {
  console.error('WebSocket error:', error)
}

// 连接关闭
ws.onclose = () => {
  console.log('WebSocket disconnected')
  // 自动重连
  setTimeout(() => {
    reconnectWebSocket()
  }, 5000)
}
```

### Python客户端

```python
import asyncio
import websockets
import json

async def monitor_coverage():
    uri = "ws://localhost:5000/api/v1/ws/monitor"
    async with websockets.connect(uri) as websocket:
        # 订阅项目
        await websocket.send(json.dumps({
            "type": "subscribe",
            "project_id": 1
        }))

        # 接收更新
        while True:
            message = await websocket.recv()
            data = json.loads(message)

            if data['type'] == 'coverage_update':
                snapshot = data['snapshot']
                print(f"Coverage: {snapshot['coverage_percentage']:.1f}%")

asyncio.run(monitor_coverage())
```

---

## 🗄️ 数据库操作

### 创建表和初始化

```bash
# 使用Alembic进行数据库迁移
cd web/api

# 创建迁移
alembic revision --autogenerate -m "Initial migration"

# 执行迁移
alembic upgrade head
```

### 直接使用SQL（开发）

```python
from api.database import SessionLocal, engine
from api.models import CoverageProject

# 创建表
from api.database import Base
Base.metadata.create_all(bind=engine)

# 添加数据
db = SessionLocal()
project = CoverageProject(
    name="Test Project",
    language="C",
    standard="DO-178C",
    level="DAL-A"
)
db.add(project)
db.commit()
db.close()
```

---

## 📊 前端使用

### 创建新项目

```vue
<script setup>
import { ref } from 'vue'

const projectName = ref('')
const projectLanguage = ref('C')

const createProject = async () => {
  const response = await fetch('/api/v1/projects', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      name: projectName.value,
      language: projectLanguage.value
    })
  })

  if (response.ok) {
    alert('Project created successfully!')
  }
}
</script>

<template>
  <form @submit.prevent="createProject">
    <input v-model="projectName" placeholder="Project Name" />
    <select v-model="projectLanguage">
      <option value="C">C</option>
      <option value="C++">C++</option>
      <option value="Python">Python</option>
    </select>
    <button type="submit">Create Project</button>
  </form>
</template>
```

### 显示实时覆盖率

```vue
<script setup>
import { ref, onMounted, onUnmounted } from 'vue'

const coverage = ref(0)
const ws = ref(null)

onMounted(() => {
  // 连接WebSocket
  ws.value = new WebSocket('ws://localhost:5000/api/v1/ws/monitor')

  ws.value.onmessage = (event) => {
    const data = JSON.parse(event.data)

    if (data.type === 'coverage_update') {
      coverage.value = data.snapshot.coverage_percentage
    }
  }
})

onUnmounted(() => {
  if (ws.value) {
    ws.value.close()
  }
})
</script>

<template>
  <div class="coverage-display">
    <h1>Real-time Coverage</h1>
    <div class="coverage-value">{{ coverage.toFixed(1) }}%</div>
    <div
      class="coverage-bar"
      :style="{ width: `${coverage}%` }"
    ></div>
  </div>
</template>
```

---

## 🔧 配置说明

### 后端配置（config.py）

```python
import os

class Settings:
    # API
    API_TITLE: str = "VerOCode API"
    API_VERSION: str = "0.1.0"
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "5000"))

    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite:///./verocode.db"
    )

    # CORS
    CORS_ORIGINS: list = [
        "http://localhost:5173",
        "http://localhost:8080"
    ]

    # WebSocket
    WS_HEARTBEAT_INTERVAL: int = 30
    WS_MAX_CONNECTIONS: int = 100
```

### 前端配置（.env）

```bash
# API Base URL
VITE_API_BASE_URL=http://localhost:5000
VITE_WS_URL=ws://localhost:5000/api/v1/ws/monitor

# Application
VITE_APP_TITLE=VerOCode Dashboard
VITE_APP_VERSION=0.1.0
```

---

## 📱 移动端访问

Web应用完全响应式，支持：

- ✅ 手机浏览器（Safari, Chrome）
- ✅ 平板浏览器
- ✅ 桌面浏览器

移动端优化：
- 触摸友好界面
- 自适应布局
- 压缩图表显示

---

## 🔐 安全配置

### 生产环境CORS配置

```python
CORS_ORIGINS = [
    "https://verocode.example.com"
]

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = ["Content-Type", "Authorization"]
CORS_ALLOW_METHODS = ["GET", "POST", "PUT", "DELETE"]
```

### 数据库连接池

```python
from sqlalchemy.pool import QueuePool

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True
)
```

---

## 📈 性能调优

### 后端优化

1. **异步I/O**
   - FastAPI异步路由
   - asyncio数据库操作

2. **缓存**
   ```python
   from fastapi_cache import FastAPICache
   from fastapi_cache.backends.redis import RedisBackend

   cache = FastAPICache(backend=RedisBackend(redis_url="redis://localhost"))
   ```

3. **后台任务**
   ```python
   from fastapi import BackgroundTasks

   @app.post("/analyze")
   async def analyze(background_tasks: BackgroundTasks):
       background_tasks.add_task(process_large_coverage)
   ```

### 前端优化

1. **虚拟滚动**
2. **图表懒加载**
3. **代码分割**
4. **CDN加速**

---

## 🧪 测试

### 后端测试

```bash
cd web/api
pytest tests/ -v
```

### 前端测试

```bash
cd web/frontend
npm run test
```

### E2E测试

```bash
# 使用Playwright
npm run test:e2e
```

---

## 📝 更多功能规划

### 即将推出

- [ ] 用户认证和权限管理
- [ ] 报告模板自定义
- [ ] 邮件/Slack通知
- [ ] GitHub/GitLab集成
- [ ] CI/CD管道集成
- [ ] 移动应用（React Native）
- [ ] 插件市场
- [ ] 多语言后端支持

---

## 💡 最佳实践

### API设计
- 使用RESTful约定
- 统一的错误处理
- 版本化API
- 限流保护

### 数据库设计
- 索引优化
- 外键约束
- 软删除
- 审计字段

### 前端开发
- 组件化
- 类型检查
- 状态管理（Pinia）
- 路由懒加载

---

## 🆘 获取帮助

- 📖 [API文档](http://localhost:5000/docs)
- 📖 [Web应用文档](./README.md)
- 💬 [GitHub Issues](https://github.com/your-username/verocode/issues)
- 📧 [邮件支持](mailto:support@verocode.example.com)

---

**VerOCode Web应用 - 让覆盖率分析更简单！**
