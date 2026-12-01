# 留脉 · 农田自然观察木桩树径光谱分档

北埂自然观察组由一位档案员、两位队员和轮值观察员组成。小组手写 `北埂挂牌测页.csv` 来关联主干、原桩与地表旁带。搬动观察桩后旧样点容易被混用，相邻土壤影响模型且重复挂牌耗费现场核查。留脉保存原桩坐标修订、主干光谱、旁带同期观测及卡尺实证，向观察走廊交付可追溯的样木牌。演示为合成数据。

## 启动和角色

```bash
cp .env.example .env
docker compose up -d --build --wait
docker compose exec -T backend python -m scripts.seed_demo
curl -fsS http://localhost:18646/health
```

网关 18646、FastAPI 19646、PostgreSQL 18146，另有 Python worker 与 Redis，共五服务。接口定义在 `/openapi.json`。业务代码见 `backend/domain/`，表在 `backend/migrations/`。本地可装后端 requirements，设置 `PROJECT_ID`、`DATABASE_URL`、`REDIS_URL`、`JWT_SECRET`，运行 API 和 `python -m core.queue_worker`。seed 包含北埂带、三个桩位及 80 条已验证合成树径。MIT License。

`/auth/login` 提供 JWT Bearer。主管 `admin / admin-wangxu-demo` 维护桩位和挂牌；队员 `operator / operator-wangxu-demo` 记主干和旁带、估算分档；观察员 `viewer / viewer-wangxu-demo` 追溯历史与标签。

## 现场流程

1. 08:20 读取 `STAKE-N1`、`STAKE-N2` 与远桩 `STAKE-N3`。
2. 08:35 在原桩登记某主干红及近红外，保存实体主干标号。
3. 08:45 登记距离四米的相邻样点，同日记录土壤反射和冠盖。
4. 09:00 从配对样本拟合树径，并按本次观察门槛分类。
5. 09:10 观测桩迁位后旧照片仍可查，旧配对的挂牌退回。
6. 09:30 按新桩版本重新观测，独立主管以卡尺核对样木档位。
7. 10:00 写两侧证据并冻结一次实体树牌，再次使用相同主干号时拒绝。

模型对四种光谱与冠盖输入构造二次交互并标准化，用 Elastic Net 估计连续树径。保存相邻土壤与近红外等交叉项、训练误差及摘要。单样点要有 1–15 m 的同带同日旁样。分档 `thin`、`middle`、`wide` 定义于 `diameter_model.py`；桩位修订与归档状态见 `stakes.py`、`tags.py` 及迁移。模型标签与实测卡尺档须一致，且实测偏差不超过 3.5 cm。

## 旁带盲测

北埂要回答旁带观测能否帮树径分档，流程封在 `blind.py` 与 `050_blind_holdout.sql`。一条观察带只封一次盲测：

1. `POST /strips/{code}/blind`：按整带留出该带当前配对样木（迁桩后按新修订覆盖旧观测，同一主干号只算一次；已挂牌主干不入组）。参考行去掉来历不清者（无主干号或同一主干号重复登记）以及与组内样木同主干者，余下同批参考分别拟合「有旁带」与「无旁带」两套模型，两套分档同批封存。
2. `POST /samples/{code}/blind-caliper`：收盲测卡尺。重试只覆盖数值并累加次数，不重复计数；封存后分档不可重算（`blind_estimates` 拒改）。
3. 组内样木收齐卡尺前挂牌即作废该带盲测；挂牌与末笔卡尺同时提交则照常闭环。卡尺先收齐则此后按常规挂牌。
4. 收齐后 `GET /strips/{code}/blind` 返回 `valid`，含两套 `*_hit_rate` 与 `per_sample` 逐株依据；未收齐只返回 `collecting` 与待收名单，作废返回 `voided` 及原因。分档在收齐卡尺前不从任何接口暴露。

