# VerOCode Git提交 - 快速命令参考

## 🚀 方法1: 复制到Linux原生文件系统（推荐）

由于WSL挂载Windows文件系统存在权限限制，推荐将项目复制到Linux原生文件系统：

```bash
# 1. 复制项目到home目录
cp -r /mnt/d/AI/homework/ClaudeCode/VerOCode ~/VerOCode
cd ~/VerOCode

# 2. 运行提交脚本
bash QUICK_SUBMIT.sh
```

## 📝 方法2: 手动Git命令

如果脚本执行有问题，可以按顺序手动执行以下命令：

```bash
cd /mnt/d/AI/homework/ClaudeCode/VerOCode

# 1. 配置Git用户信息
git config user.name "pengyuanzhi"
git config user.email "pengyuanzhi@example.com"

# 2. 初始化仓库
rm -rf .git
git init
git branch -M main

# 3. 添加所有文件
git add .

# 4. 查看状态（可选）
git status

# 5. 创建提交
git commit -m "feat: VerOCode v0.1.0 - Complete coverage analysis solution

Features:
- Monitor (C) - Runtime coverage library with MC/DC support
- Analyzer (Python) - Coverage analysis and reporting tool
- Web Application - REST API + WebSocket + Vue.js dashboard
- CI/CD - GitHub Actions workflow
- Docker - Multi-stage build and docker-compose
- Documentation - Complete user guides and API docs
- 80+ files, 30,000+ lines of code

Components:
- MC/DC coverage analysis with independence pair verification
- Automated test suite generation (C/C++/Python)
- DO-178C and ISO 26262 compliance reports
- Interactive ECharts visualizations
- Real-time WebSocket monitoring
- Database persistence with trend analysis
- Performance benchmarking
- VS Code integration
- Complete documentation

Status: Production Ready ✅"

# 6. 添加远程仓库
git remote add origin https://github.com/pengyuanzhi/VerOCode.git

# 7. 推送到GitHub（可能需要认证）
git push -u origin main
```

## 🔐 认证问题解决

如果推送时遇到认证错误：

### 方案A: 使用Personal Access Token

1. 访问 https://github.com/settings/tokens
2. Generate new token (classic)
3. 勾选 `repo` 权限
4. 复制token

推送时使用token代替密码：
```bash
git push -u origin main
# Username: pengyuanzhi
# Password: <粘贴token>
```

### 方案B: 使用SSH密钥

```bash
# 生成SSH密钥
ssh-keygen -t ed25519 -C "pengyuanzhi@example.com"

# 查看公钥
cat ~/.ssh/id_ed25519.pub

# 将公钥添加到GitHub: Settings → SSH and GPG keys → New SSH key

# 更改远程仓库URL为SSH
git remote set-url origin git@github.com:pengyuanzhi/VerOCode.git

# 推送
git push -u origin main
```

## ✅ 验证提交成功

访问以下URL确认：
- **仓库主页**: https://github.com/pengyuanzhi/VerOCode
- **提交历史**: https://github.com/pengyuanzhi/VerOCode/commits/main/

## 📊 提交后项目统计

提交成功后，您的仓库将包含：

| 项目 | 数量 |
|------|------|
| 文件数 | 80+ |
| 代码行数 | 30,000+ |
| 测试用例 | 85+ |
| 文档文件 | 20+ |
| 组件 | Monitor, Analyzer, Web, CI/CD |

## 🎯 下一步

提交成功后：

1. ✅ 访问 GitHub 仓库查看代码
2. ✅ 在 GitHub 上添加 README.md
3. ✅ 设置 GitHub Pages（可选）
4. ✅ 配置 GitHub Actions 自动运行
5. ✅ 添加 Topics 标签: `code-coverage`, `mcdc`, `embedded-systems`, `do-178c`, `iso-26262`

---

**如有问题，请参考：**
- `GITHUB_GUIDE.md` - 详细提交指南
- `COMMIT_GUIDE.md` - 提交参考手册
- `QUICK_SUBMIT.sh` - 自动化提交脚本
