# 部署（单进程模式）

这个系统只有一种部署形态：**一个 uvicorn 进程服务一切**——前端 build 成
静态文件后由它托管（页面 `/` → `index.html`），接口照常在 `/api/v1/*`，
systemd 守护并开机自启。HTTPS 在阿里云侧终止，转发到本机 `127.0.0.1:8000`。

```
浏览器 ──HTTPS 443──▶ 阿里云（证书终止，转发 8000）──▶ uvicorn（页面 + 接口）──▶ MySQL
```

顺序铁律：**先迁移数据库，再重启后端**——新代码依赖 `charge_info` 的新列。

## 一、首次部署

```bash
# 0. 代码
git clone https://github.com/stoaven/poManagementSystem.git /root/po-management
cd /root/po-management

# 1. 后端虚拟环境与依赖
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 2. 配置 backend/.env（缺一不可）
cat > .env <<'EOF'
DATABASE_URL=mysql+pymysql://<用户>:<口令>@127.0.0.1:3306/shipment_mgmt?charset=utf8mb4
JWT_SECRET=<openssl rand -hex 32 生成>
JWT_EXPIRE_MINUTES=120
CORS_ORIGINS=
FRONTEND_DIST=/root/po-management/frontend/dist
EOF
chmod 600 .env

# 3. 数据库：建库 + 迁移 + 初始数据（仅第一次）
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS shipment_mgmt CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"
.venv/bin/alembic upgrade head
.venv/bin/python -m app.cli create-admin --phone 13800000000 --username 管理员
.venv/bin/python -m app.cli seed-options

# 4. 前端构建（uvicorn 托管的就是这个 dist/，无需拷贝）
cd ../frontend && npm ci && npm run build

# 5. 安装 systemd 单元并设为开机自启
cd ..
cp deploy/po-management.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now po-management
systemctl is-enabled po-management    # → enabled
systemctl is-active  po-management    # → active

# 6. 阿里云侧：域名解析到服务器 + 443 证书终止 + 转发到 127.0.0.1:8000
#    （在云控制台配置；转发目标也可以是公网 IP:8000，但那要求单元监听 0.0.0.0）
```

**`FRONTEND_DIST` 三个致命细节**（都真实踩过）：
- 少写一个字母（`FRONTED_DIST`）= 静默不生效，页面 404、接口正常——
  pydantic 对未知变量不报错。改完 `grep FRONTEND_DIST backend/.env` 确认。
- 路径写错 = 服务**拒绝启动**（启动时校验目录存在，错误立刻暴露）。
- 改完必须 `systemctl restart`，`.env` 只在启动时读取。

## 二、日常发版

```bash
sudo /root/po-management/deploy/deploy.sh
```

脚本依次做：拉代码 → 装依赖 → `alembic upgrade head` → `npm run build` →
重启 `po-management` → 探活 `/health`。

```bash
deploy/deploy.sh --ref v0.6.0     # 部署指定 tag（回滚到旧版本也用它）
deploy/deploy.sh --skip-build     # 只改后端时跳过前端构建
deploy/deploy.sh --dry-run        # 只打印步骤不执行
```

手动等价操作：

```bash
cd /root/po-management && git pull
cd backend && .venv/bin/alembic upgrade head      # 有迁移时
cd ../frontend && npm run build                    # 前端有改动时
sudo systemctl restart po-management
```

## 三、日常管理与排错

```bash
systemctl status po-management            # 状态（enabled / active）
journalctl -u po-management -f            # 跟日志
sudo systemctl disable po-management      # 取消开机自启
```

| 症状 | 原因与处理 |
|---|---|
| `/` 返回 `{"detail":"Not Found"}`，接口正常 | `FRONTEND_DIST` 没生效——检查拼写、是否重启过 |
| 服务起不来 | `journalctl -u po-management -n 30`：常见是 `.env` 缺项或 `FRONTEND_DIST` 路径不存在 |
| 页面正常、接口 500 | 数据库迁移没跑到位：`cd backend && .venv/bin/alembic current`，不是最新就 `upgrade head` |
| 服务器上 curl 通、外网打不开 | 阿里云侧转发/安全组没配好 443→8000 |

## 四、部署后自检

```bash
curl -s http://127.0.0.1:8000/ | head -3     # <!doctype html>
curl -s http://127.0.0.1:8000/health          # {"ok":true}
# 浏览器打开 https://<你的域名>/ → 登录页 → 登录 → 进详情页看表格
```

## 五、文件说明

| 文件 | 用途 |
|---|---|
| `deploy/deploy.sh` | 一键发版脚本（拉代码 → 迁移 → 构建 → 重启 → 探活） |
| `deploy/po-management.service` | systemd 单元（开机自启、崩溃自动拉起） |

原理见根 [README.md](../README.md) 的「部署」一节：`FRONTEND_DIST` 指向
`frontend/dist` 后，`app/main.py` 把它挂载为静态目录，API 路由优先匹配。
