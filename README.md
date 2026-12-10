# NovaCart 跨境电商平台 MVP

依据《跨境电商平台项目需求文档 V1.0》开发的可运行 MVP，包含响应式用户商城、注册登录、商品搜索筛选、购物车、结算下单、模拟支付、订单查询，以及运营数据看板和订单发货。

## 本地启动

### 后端
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
API 文档：http://localhost:8000/docs

### 前端
```bash
cd frontend
npm install
npm run dev -- --port 5173
```
Vite 开发代理将 `/api` 转发到后端。演示管理员：`admin@novacart.com` / `admin123`。

## 已实现
- 商品展示、搜索、分类与库存状态
- 邮箱注册登录与用户数据隔离
- 购物车、地址、订单快照、Decimal 金额计算
- 库存校验及下单扣减、模拟支付
- 用户订单与物流单号展示
- 管理员经营看板、订单查询与发货审计
- OpenAPI、环境变量模板、响应式 UI

## 生产化待办
接入 MySQL/Redis/Celery、JWT 密钥轮换、Alembic 迁移、支付与物流服务商、对象存储、优惠券、售后、完整 RBAC、邮件验证、限流及自动化测试。
