# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

货运订单费用管理系统：FastAPI + MySQL 后端，Vue 3 + Element Plus 前端。完整的功能清单、接口表与业务规则见 [`README.md`](README.md)——本文件只补充命令与代码结构层面的约定。

## 目录结构

```
poManagementSystem/
├── CLAUDE.md                    # 本文件
├── README.md                    # 功能清单、接口表、业务规则（权威来源）
├── docker-compose.yml           # 本地 MySQL 8（root/root，库 shipment_mgmt）
├── .gitignore
├── .github/workflows/
│   └── ci.yml                   # 三个 job：backend(pytest) / frontend(vitest+build) / contract(契约一致性)
├── .claude/
│   ├── commands/opsx/           # apply / archive / explore / propose / sync / update
│   └── skills/                  # openspec-apply-change 等六个 openspec 技能
│
├── backend/                     # FastAPI + SQLAlchemy 2.0 + Alembic + Pydantic v2
│   ├── app/
│   │   ├── api/v1/              # auth / users / options / shipments / charge_infos
│   │   ├── core/                # config / security(JWT) / deps(认证与权限依赖)
│   │   ├── db/                  # base / mixins(AuditMixin) / session
│   │   ├── models/__init__.py   # 全部模型集中在这一个文件
│   │   ├── schemas/             # auth / charge_info / common / options / shipments / users
│   │   ├── repositories/        # charge_info / option / shipment（查询与取值校验）
│   │   ├── services/            # charge_info / export / option_import / option / shipment / user
│   │   ├── cli.py               # create-admin / seed-options / export-openapi
│   │   └── main.py              # 路由注册、CORS、健康检查
│   ├── alembic/
│   │   ├── env.py, script.py.mako, alembic.ini
│   │   └── versions/            # 4 个迁移，链式：initial → 删关联源 → 重命名为 description → 加 estimated 列
│   ├── tests/                   # conftest.py + 9 个测试文件（e2e_main_flow / e2e_options /
│   │                            #   e2e_permissions / export / option_import* / charge_info_estimated …）
│   ├── openapi.json             # 契约生成物（CI 校验，不可手改）
│   ├── Dockerfile / .dockerignore / .env.example
│   ├── pytest.ini / requirements.txt / requirements-dev.txt
│
├── frontend/                    # Vue 3 + Element Plus + Pinia + vue-router(hash) + Vite
│   ├── src/
│   │   ├── api/                 # client(axios 实例) / auth / options / shipments / chargeInfos / users / contract
│   │   ├── components/          # BilingualLabel / ChargeInfoDialog / OptionSelect
│   │   ├── views/               # Login / ShipmentList / ShipmentForm / ShipmentDetail / OptionList / UserManagement
│   │   ├── stores/              # auth / options
│   │   ├── router/index.ts      # 路由表 + 权限守卫
│   │   ├── locales/fieldNames.ts
│   │   ├── utils/money.ts
│   │   ├── types/api.d.ts       # 由 openapi.json 生成（CI 校验，不可手改）
│   │   ├── __tests__/           # 8 个 vitest 文件（setup.ts 为全局 setup）
│   │   ├── App.vue / main.ts / styles.css
│   ├── package.json / vite.config.ts / vitest.config.ts / tsconfig.json / index.html
│   ├── nginx.conf / Dockerfile / .dockerignore
│
├── deploy/                      # deploy.sh / nginx.conf / poManagementSystem.service /
│                                #   docker-compose.prod.yml / .env.prod.example / README.md
├── openspec/
│   ├── config.yaml              # schema: spec-driven
│   ├── changes/<name>/          # proposal.md / design.md / tasks.md / specs/<capability>/spec.md
│   └── specs/                   # 已归档的正式规格（当前为空）
└── prototype/                   # 静态高保真原型：index.html / app.css / app.js / README.md
```

**这段结构会过时。** 开发过程中一旦发现文件被新增、删除或改名（尤其是 `backend/app/` 下的分层、`backend/alembic/versions/` 的迁移数、`frontend/src/` 的视图与测试、以及 `openspec/changes/` 的活跃变更），就地更新本节，保持它与仓库实际内容一致。

## 常用命令

### 后端（FastAPI，Python 3.11）

```bash
cd backend
.venv/bin/python -m uvicorn app.main:app --reload     # 起服务，:8000，文档 /docs
.venv/bin/pytest                                         # 全量测试
.venv/bin/pytest tests/test_export.py -q                 # 单个文件
.venv/bin/pytest tests/test_export.py::test_xxx -q       # 单个用例
.venv/bin/alembic upgrade head                           # 应用迁移
.venv/bin/alembic revision --autogenerate -m "..."       # 生成迁移
.venv/bin/python -m app.cli seed-options                 # 预置六类选项
.venv/bin/python -m app.cli create-admin --phone 13800000000 --username 管理员
.venv/bin/python -m app.cli export-openapi               # 导出 backend/openapi.json
```

测试库 `shipment_mgmt_test` 的连接串由 `DATABASE_URL` **派生**（只换库名，见 `backend/tests/conftest.py`），可用 `TEST_DATABASE_URL` 覆盖。测试库需预先存在；表在 session 级 fixture 里 drop/create。每个测试跑在外层事务里并回滚。

### 前端（Vue 3 + Vite）

```bash
cd frontend
npm run dev            # :5173，/api 代理到 :8000
npm run test           # vitest run
npm run test:watch
npx vitest run src/__tests__/money.spec.ts   # 单个测试文件
npm run build          # vue-tsc --noEmit && vite build
npm run generate:types # 由 ../backend/openapi.json 生成 src/types/api.d.ts
```

### 契约（关键：改了后端 schema 就要跑这两步）

```bash
cd backend && .venv/bin/python -m app.cli export-openapi
cd ../frontend && npm run generate:types
```

CI（`.github/workflows/`）会重新生成这两个文件并 `git diff --exit-code`，生成物与仓库不一致直接失败。

### 数据库

`docker compose up -d` 起本地 MySQL 8（root/root，库 `shipment_mgmt`）。

### 部署

裸机 `sudo deploy/deploy.sh`，或 `docker compose --env-file deploy/.env.prod -f deploy/docker-compose.prod.yml up -d --build`。两条路线都是**先迁移数据库、再重启后端**——新代码依赖 `charge_info` 的新列。细节见 [`deploy/README.md`](deploy/README.md)。

## 架构

### 后端分层

```
api/v1/*.py        路由：取参、判权限、调 service，薄
services/          业务规则（成对写入、状态流转、导入、导出、标签口径）
repositories/      查询助手：status 过滤、筛选条件、选项取值校验、MODEL_BY_KIND
models/            SQLAlchemy 模型（全部集中在一个 __init__.py）
schemas/           Pydantic 请求/响应模型 —— OpenAPI 契约的来源
core/              config / security(JWT) / deps(认证与权限依赖)
db/                Base、AuditMixin、session
```

约定：业务规则不要写进路由；跨 kind 的映射与 `FIELD_KIND` 之类取值校验放在 `repositories/option.py`。

### 数据模型要点

- `AuditMixin` 给所有业务表带四个字段：`status`（0 正常 / 1 已软删除）、`operator`（操作人手机号，FK → `users.phone`）、`created_at`、`updated_at`。**查询默认按 `status == 0` 过滤**，软删除即写 `status=1`。
- 分类字段（`charge_code`/`department`/`branch`/`cost_currency`/`creditor`/`debtor`/…）是 VARCHAR 内容列，**不设外键**到选项表，值的存在性与启用状态在服务层校验（`validate_options`，三态：不存在 / 已停用 / 已删除）。
- 六张选项表结构相同，由 `OptionMixin` / `NamedOptionMixin` 共享。**费用代码表的第二列是 `description`，其余五类是 `name`**——凡是碰标签口径的地方（列头、弹窗、CSV 表头、导入 upsert）都要按 kind 分辨。
- `charge_info` 一行同时承载应付侧与应收侧；`shipments` 只有 `shipment_num` 与 `lifecycle`（draft → confirmed → completed / cancelled）。
- 四个折算后金额（`estimated_cost` / `local_cost_amt` / `estimated_revenue` / `local_sell_amt`）由服务端按**每条记录自己的币种**算（仅 CNY 才有值，否则 0.00），客户端不传。
- 金额用 `Numeric(14, 2)` / `Decimal`，不要用浮点。

### 费用信息的成对写入

新增一条费用信息会在同一事务里写入 **A、B 两条**记录（`services/charge_info_service.py` 的 `create_pair`）：A 落在用户填的分支上，B 落在镜像分支（`SHL` ↔ `SHO`），应付/应收两侧与对家单位（`CNSHL` ↔ `CNSHO`）按各自分支互换。任一条不合法两条都不落库。

`CNSHL` 与 `CNSHO` 必须**同时**存在于 `creditors` 与 `debtors` 两张表里，缺一个创建就会被取值校验拒绝——改 seed 数据时留意。

### 选项路由

六类选项共用一套端点，按 `kind` 分发（`charge_codes`/`departments`/`branches`/`currencies`/`creditors`/`debtors`，其余 404）。注意 `/options/candidates` 必须注册在 `/options/{kind}` **之前**，否则会被当成一个 kind 匹配掉。

### 权限

只有 `admin` 与 `normal` 两级。权限**每次请求实时从库里读**（`core/deps.py` 的 `get_current_user` 校验 `is_active` 与 `status`），所以改权限或停用账号立即生效——不要在令牌里缓存角色。

### 前端

Vue 3 `<script setup>` + Element Plus + Pinia + vue-router（**hash 模式**）。`api/client.ts` 是唯一的 axios 实例，`baseURL = "/api/v1"`，请求拦截器注入 `Bearer` 令牌（token 存 localStorage）。`api/contract.ts` 从生成的 `types/api.d.ts` 导出类型别名。路由守卫在 `router/index.ts`，admin-only 页面靠 `meta.requiresAdmin` 判定，守卫里先 `auth.restore()` 拿实时权限。

### OpenSpec（规格驱动）

`openspec/changes/<name>/` 存放 `proposal.md` / `design.md` / `tasks.md` / `specs/`，schema 为 `spec-driven`。用 `openspec list --json`、`openspec status --change <name> --json`、`openspec instructions <artifact> --change <name> --json` 驱动流程；改动行为前先看 `specs/` 下的约束。设计文档里的 `D<n>` 编号是决策编号，代码注释里会引用（例如 D18 权限实时生效、D21 路由顺序、D26 审计字段四件套）。

## 约定

- 提交信息用 Conventional Commits，描述用中文；破坏性变更用 `feat!:`（例：`feat!: 下线「添加关联费用」功能`）。
- 文档与代码注释用中文，与既有代码保持一致。
- CSV 导出表头用**上游英文字段名**（14 栏），金额不带千分位，文件带 UTF-8 BOM。
