# VerOCode Docker 使用指南

## 快速开始

### 1. 构建Docker镜像

```bash
# 构建完整镜像（包含Monitor和Analyzer）
docker build -t verocode:latest .

# 或使用docker-compose构建
docker-compose build
```

### 2. 运行容器

```bash
# 交互式bash shell
docker run -it --rm verocode:latest bash

# 挂载本地目录
docker run -it --rm \
  -v $(pwd)/input:/input \
  -v $(pwd)/output:/output \
  verocode:latest bash

# 使用docker-compose
docker-compose run --rm analyzer bash
```

## 使用场景

### 场景1: 覆盖率分析

```bash
# 分析单个文件
docker run --rm \
  -v $(pwd)/input:/input \
  -v $(pwd)/output:/output \
  verocode:latest \
  analyze /input/listing.txt /input/coverage.cov -o /output/report.xml

# MC/DC分析
docker run --rm \
  -v $(pwd)/input:/input \
  -v $(pwd)/output:/output \
  verocode:latest \
  analyze --mcdc /input/listing.txt /input/coverage.cov -o /output/report.xml

# 合规性报告
docker run --rm \
  -v $(pwd)/input:/input \
  -v $(pwd)/output:/output \
  verocode:latest \
  analyze --mcdc --compliance-report DO-178C-DAL-A \
    /input/listing.txt /input/coverage.cov -o /output/compliance.txt
```

### 场景2: 开发环境

```bash
# 启动开发容器（包含完整开发工具）
docker-compose up dev

# 连接到运行中的容器
docker-compose exec dev bash

# 在容器中运行测试
docker-compose exec dev pytest tests/ -v

# 代码格式化
docker-compose exec dev black analyzer/
docker-compose exec dev isort analyzer/

# 类型检查
docker-compose exec dev mypy analyzer/
```

### 场景3: Jupyter Notebook

```bash
# 启动JupyterLab
docker-compose up jupyter

# 访问 http://localhost:8888

# 创建notebook
docker-compose exec jupyter jupyter notebook create /notebooks/analysis.ipynb
```

### 场景4: CI/CD

```bash
# 运行完整CI管道
docker-compose up ci

# 查看CI结果
docker-compose logs ci

# 运行基准测试
docker-compose up benchmark
```

### 场景5: 构建文档

```bash
# 构建HTML文档
docker-compose up docs

# 查看生成的文档
ls docs/_build/html/
```

## Docker Compose 服务

### analyzer
基础分析器服务，用于运行VerOCode Analyzer。

```bash
docker-compose run --rm analyzer analyze listing.txt coverage.cov -o report.xml
```

### dev
完整的开发环境，包含所有开发工具。

```bash
docker-compose up dev
docker-compose exec dev bash
```

**包含工具**:
- Python开发工具 (ipython, pytest, black, isort, mypy, pylint)
- 文档工具 (sphinx)
- 调试工具 (gdb, lldb, valgrind, strace)
- 编辑器 (vim, nano)

### jupyter
JupyterLab服务，用于交互式分析。

```bash
docker-compose up jupyter
# 访问 http://localhost:8888
```

### ci
CI/CD管道服务。

```bash
docker-compose up ci
```

**执行步骤**:
1. Python代码检查 (flake8)
2. Python单元测试 (pytest)
3. Monitor构建 (make)
4. Monitor单元测试

### benchmark
性能基准测试。

```bash
docker-compose up benchmark
```

### docs
文档构建服务。

```bash
docker-compose up docs
```

## 高级用法

### 自定义配置

```dockerfile
FROM verocode:latest

# 安装额外依赖
RUN pip install custom-package

# 复制自定义配置
COPY config.yaml /etc/verocode/config.yaml
```

### 多阶段构建

```bash
# 仅构建Monitor
docker build --target monitor-builder -t verocode-monitor:latest .

# 仅构建Analyzer
docker build --target analyzer-builder -t verocode-analyzer:latest .
```

### 持久化数据

```bash
# 使用Docker卷
docker volume create verocode-data
docker run -v verocode-data:/data verocode:latest

# 使用bind mount
docker run -v $(pwd)/data:/data verocode:latest
```

### 网络配置

```yaml
services:
  analyzer:
    networks:
      - verocode-network
    ports:
      - "8080:8080"  # Web interface
      - "5000:5000"  # API server
```

### 资源限制

```yaml
services:
  analyzer:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G
```

## 性能优化

### 1. 使用BuildKit

```bash
DOCKER_BUILDKIT=1 docker build -t verocode:latest .
```

### 2. 层缓存

```dockerfile
# 将不常变化的依赖放在前面
COPY requirements.txt .
RUN pip install -r requirements.txt

# 将经常变化的代码放在后面
COPY analyzer/ .
```

### 3. 多阶段构建

使用多阶段构建减小最终镜像大小。

### 4. .dockerignore

使用.dockerignore排除不必要的文件。

## 故障排除

### 查看日志

```bash
# 查看所有日志
docker-compose logs

# 查看特定服务日志
docker-compose logs analyzer

# 实时跟踪日志
docker-compose logs -f
```

### 调试容器

```bash
# 进入运行中的容器
docker-compose exec analyzer bash

# 使用特权模式调试
docker run --privileged -it verocode:latest bash

# 挂载调试工具
docker run -v /usr/local/bin:/tools verocode:latest bash
```

### 清理资源

```bash
# 停止所有服务
docker-compose down

# 删除所有容器
docker-compose down --remove-orphans

# 删除所有卷
docker-compose down -v

# 删除所有镜像
docker rmi $(docker images -q verocode)
```

## 生产部署

### 使用Docker Swarm

```bash
# 初始化Swarm
docker swarm init

# 部署服务
docker stack deploy -c docker-compose.yml verocode

# 查看服务状态
docker service ls
docker service ps verocode_analyzer
```

### 使用Kubernetes

```yaml
# kubernetes/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: verocode-analyzer
spec:
  replicas: 3
  selector:
    matchLabels:
      app: verocode
  template:
    metadata:
      labels:
        app: verocode
    spec:
      containers:
      - name: analyzer
        image: verocode:latest
        ports:
        - containerPort: 5000
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
```

### 环境变量

```bash
# 设置日志级别
docker run -e VEROCODE_LOG_LEVEL=DEBUG verocode:latest

# 设置线程数
docker run -e VEROCODE_MAX_THREADS=8 verocode:latest

# 设置配置文件路径
docker run -e VEROCODE_CONFIG=/config/config.yaml verocode:latest
```

## 安全最佳实践

### 1. 使用非root用户

```dockerfile
RUN adduser --disabled-password --gecos '' verocode
USER verocode
```

### 2. 扫描漏洞

```bash
# 使用Trivy扫描
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
  aquasec/trivy image verocode:latest

# 使用Docker Scout
docker scout cves verocode:latest
```

### 3. 最小化镜像

```dockerfile
# 使用alpine基础镜像
FROM alpine:3.19

# 或使用distroless
FROM gcr.io/distroless/python3-debian11
```

### 4. 签名镜像

```bash
# 使用Docker Content Trust
export DOCKER_CONTENT_TRUST=1
docker build -t docker.io/username/verocode:latest .
docker push docker.io/username/verocode:latest
```

## 示例工作流

### 完整分析流程

```bash
#!/bin/bash
# analysis_workflow.sh

# 1. 准备输入目录
mkdir -p input output
cp my_project/listing.txt input/
cp my_project/coverage.cov input/

# 2. 运行分析
docker run --rm \
  -v $(pwd)/input:/input \
  -v $(pwd)/output:/output \
  verocode:latest \
  analyze --mcdc \
    --compliance-report DO-178C-DAL-A \
    --visualize \
    /input/listing.txt /input/coverage.cov \
    -o /output/report

# 3. 查看结果
ls -la output/
cat output/report.txt
```

### 批量分析

```bash
#!/bin/bash
# batch_analysis.sh

for cov_file in input/*.cov; do
  filename=$(basename "$cov_file")
  name="${filename%.*}"

  echo "Analyzing $name..."

  docker run --rm \
    -v $(pwd)/input:/input \
    -v $(pwd)/output:/output \
    verocode:latest \
    analyze /input/listing.txt "/input/$filename" \
      -o "/output/${name}_report.xml"
done
```

## 参考

- [Docker文档](https://docs.docker.com/)
- [Docker Compose文档](https://docs.docker.com/compose/)
- [VerOCode文档](../README.md)
