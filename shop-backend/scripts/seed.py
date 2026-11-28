"""初始化演示数据：3 个登录账号 + 商品 / 订单 / 评论 / 退款审核单。

用法（在 shop-backend 目录下执行，注意先配置好 .env 的 database_url）：
    python scripts/seed.py

脚本可重复执行：已存在的用户名 / 商品 / 订单默认跳过，不会重复插入。
"""

import asyncio
import os
import sys
import uuid
from datetime import datetime, timezone
from decimal import Decimal

# 允许以 `python scripts/seed.py` 方式运行，确保能 import src.*
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text  # noqa: E402

from src.core.security import hash_password  # noqa: E402
from src.db.pg_db import async_session, engine  # noqa: E402
from src.models.orders import Order  # noqa: E402
from src.models.products import Product  # noqa: E402
from src.models.refunds import RefundReview  # noqa: E402
from src.models.reviews import Review  # noqa: E402
from src.models.users import User  # noqa: E402

from sqlalchemy import select  # noqa: E402


CREATE_CHAT_MESSAGES = """
CREATE TABLE IF NOT EXISTS chat_messages (
    id BIGSERIAL PRIMARY KEY,
    session_id VARCHAR(128) NOT NULL,
    user_id VARCHAR(64),
    role VARCHAR(16) NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_chat_messages_session_id ON chat_messages (session_id);
"""

DEMO_USERS = [
    ("admin", "admin123", "admin", "系统管理员"),
    ("kefu", "kefu123", "agent", "客服·小美"),
    ("reviewer", "review123", "reviewer", "审核员·老王"),
]

DEMO_PRODUCTS = [
    ("P1001", "AirPods Pro 2 蓝牙耳机", "SKU-EP-001", 1899.0, 120, "主动降噪，空间音频，USB-C 充电盒，续航 30 小时。"),
    ("P1002", "Nike Air Zoom 跑步鞋", "SKU-SHOE-002", 899.0, 60, "轻量缓震，透气网面，适合日常与长距离跑步。"),
    ("P1003", "小米手环 8", "SKU-WB-003", 249.0, 300, "1.62 英寸 AMOLED 屏，150+ 运动模式，续航 16 天。"),
    ("P1004", "华为 Mate 60 Pro", "SKU-PH-004", 6999.0, 30, "卫星通话，超可靠玄武架构，昆仑玻璃。"),
    ("P1005", "戴森吹风机 HD15", "SKU-HD-005", 2999.0, 15, "高速数码马达，智能温控，多风嘴套装。"),
    ("P1006", "蓝牙音箱 Mini", "SKU-SPK-006", 199.0, 200, "便携防水，360° 环绕音效，续航 12 小时。"),
]


def _dt(s: str) -> datetime:
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


DEMO_ORDERS = [
    ("ORD-20261101-0001", "kefu", "P1001", 1899.0, "signed",
     {"company": "顺丰速运", "tracking_no": "SF1029384756", "status": "已签收",
      "latest": "快件已由本人签收", "updated_at": "2026-11-03T14:22:00+00:00"}),
    ("ORD-20261105-0002", "kefu", "P1002", 899.0, "unsigned",
     {"company": "京东物流", "tracking_no": "JD9988776655", "status": "运输中",
      "latest": "包裹已到达【杭州转运中心】", "updated_at": "2026-11-06T08:30:00+00:00"}),
    ("ORD-20261108-0003", "kefu", "P1003", 249.0, "unsigned",
     {"company": "中通快递", "tracking_no": "ZT5566778899", "status": "已揽收",
      "latest": "快件已从【深圳南山仓】发出", "updated_at": "2026-11-08T20:05:00+00:00"}),
    ("ORD-20261110-0004", "admin", "P1004", 6999.0, "unsigned",
     {"company": "顺丰速运", "tracking_no": "SF2233445566", "status": "运输中",
      "latest": "快件已到达【上海转运中心】", "updated_at": "2026-11-11T11:00:00+00:00"}),
    ("ORD-20261112-0005", "admin", "P1005", 2999.0, "signed",
     {"company": "京东物流", "tracking_no": "JD1122334455", "status": "已签收",
      "latest": "快件已放至【丰巢柜】", "updated_at": "2026-11-13T18:45:00+00:00"}),
    ("ORD-20261115-0006", "kefu", "P1006", 199.0, "unsigned",
     {"company": "圆通速递", "tracking_no": "YT7788990011", "status": "派送中",
      "latest": "快递员正在派送", "updated_at": "2026-11-16T09:10:00+00:00"}),
]

DEMO_REVIEWS = [
    ("R-0001", "P1001", "cust-1001", 5, "降噪效果非常棒，地铁上几乎听不到噪音。", "2026-11-04T10:00:00+00:00"),
    ("R-0002", "P1001", "cust-1002", 4, "音质不错，就是价格有点小贵。", "2026-11-05T12:30:00+00:00"),
    ("R-0003", "P1001", "cust-1003", 2, "连接偶尔会断连，希望固件优化。", "2026-11-06T09:10:00+00:00"),
    ("R-0004", "P1002", "cust-1004", 5, "鞋子很轻，跑步脚感很好。", "2026-11-07T15:20:00+00:00"),
    ("R-0005", "P1003", "cust-1005", 4, "性价比高，续航持久。", "2026-11-09T08:00:00+00:00"),
    ("R-0006", "P1006", "cust-1006", 5, "小音箱音质超出预期。", "2026-11-10T18:40:00+00:00"),
]


async def seed():
    async with engine.begin() as conn:
        for stmt in CREATE_CHAT_MESSAGES.strip().split(";"):
            if stmt.strip():
                await conn.execute(text(stmt))

    async with async_session() as db:
        # 1) 用户
        user_map: dict[str, uuid.UUID] = {}
        for username, password, role, display_name in DEMO_USERS:
            existed = (
                await db.execute(select(User).where(User.username == username))
            ).scalar_one_or_none()
            if existed:
                user_map[username] = existed.id
                continue
            user = User(
                username=username,
                hashed_password=hash_password(password),
                role=role,
                display_name=display_name,
                is_active=True,
            )
            db.add(user)
            await db.flush()
            user_map[username] = user.id
        await db.commit()

        # 2) 商品
        existing_products = {
            p for (p,) in (await db.execute(select(Product.product_id))).all()
        }
        for pid, name, sku, price, stock, desc in DEMO_PRODUCTS:
            if pid in existing_products:
                continue
            db.add(Product(
                product_id=pid, name=name, sku=sku,
                price=Decimal(str(price)), stock=stock, description=desc,
            ))
        await db.commit()

        # 3) 订单
        existing_orders = {
            o for (o,) in (await db.execute(select(Order.order_id))).all()
        }
        for oid, uname, pid, amount, status, logistics in DEMO_ORDERS:
            if oid in existing_orders or uname not in user_map:
                continue
            db.add(Order(
                order_id=oid, user_id=user_map[uname], product_id=pid,
                amount=Decimal(str(amount)), delivery_status=status,
                logistics_info=logistics,
            ))
        await db.commit()

        # 4) 评论
        existing_reviews = {
            r for (r,) in (await db.execute(select(Review.review_id))).all()
        }
        for rid, pid, uid, rating, content, created in DEMO_REVIEWS:
            if rid in existing_reviews:
                continue
            db.add(Review(
                review_id=rid, product_id=pid, user_id=uid,
                rating=rating, content=content, created_at=_dt(created),
            ))
        await db.commit()

        # 5) 退款审核单
        existing_refunds = {
            r for (r,) in (await db.execute(select(RefundReview.id))).all()
        }
        if "RF-20261116-0001" not in existing_refunds and "kefu" in user_map:
            db.add(RefundReview(
                id="RF-20261116-0001", order_id="ORD-20261105-0002",
                user_id=user_map["kefu"], amount=Decimal("899.0"),
                reason="还没收到货，申请退款", status="pending", risk_level="normal",
                delivery_status_snapshot="unsigned", agent_session_id="sess-demo-0001",
                agent_reasoning="用户反馈未签收，Agent 校验订单为未签收，金额低于阈值，创建普通审核单。",
            ))
        if "RF-20261116-0002" not in existing_refunds and "admin" in user_map:
            db.add(RefundReview(
                id="RF-20261116-0002", order_id="ORD-20261110-0004",
                user_id=user_map["admin"], amount=Decimal("6999.0"),
                reason="手机还没到，先退了", status="pending_manual", risk_level="high",
                delivery_status_snapshot="unsigned", agent_session_id="sess-demo-0002",
                agent_reasoning="金额超过 500 元阈值，标记为高风险转人工审核。",
            ))
        await db.commit()

    print("演示数据初始化完成：admin/admin123, kefu/kefu123, reviewer/review123")


if __name__ == "__main__":
    asyncio.run(seed())
