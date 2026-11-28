import uuid

from langchain_core.tools import tool

from src.services.product_service import ProductService
from src.services.order_service import OrderService
from src.services.review_service import ReviewService
from src.services.refund_service import RefundService
from src.core.embedding_manager import embed_query
from src.dao.knowledge_dao import KnowledgeEmbeddingDao


def make_tools(db, user_id: str, session_id: str):
    """按当前请求的 db / 用户 / 会话构造工具集（每次请求新建，别缓存）。"""

    @tool
    async def search_product(keyword: str) -> dict:
        """按关键词搜索商品（名称/SKU 模糊匹配）。返回 product_id、name、price、stock 列表；无结果返回空列表。"""
        page = await ProductService(db).get_product_page(1, 10, keyword)
        return {
            "items": [
                {
                    "product_id": p.product_id,
                    "name": p.name,
                    "price": float(p.price),
                    "stock": p.stock,
                }
                for p in page.list
            ],
            "total": page.total,
            "has_more": page.has_more,
        }

    @tool
    async def get_order(product_id: str) -> dict:
        """根据商品ID查询【当前用户】的订单，返回 order_id、delivery_status(实时)、amount、logistics_info。"""
        try: 

            print(product_id,user_id,'火箭🚀')
            orders = await OrderService(db).get_orders_by_product_and_user(product_id, user_id)
        except Exception:
            return {"orders": [], "message": "未找到该商品的订单"}
        if not orders:
            return {"orders": [], "message": "未找到该商品的订单"}
        return {
            "orders": [
                {
                    "order_id": o.order_id,
                    "delivery_status": o.delivery_status,
                    "amount": float(o.amount),
                    "logistics_info": o.logistics_info,
                }
                for o in orders
            ]
        }

    @tool
    async def get_reviews(product_id: str) -> dict:
        """查询某商品的评价。"""
        print(product_id,user_id,'评价','火箭🚀1')
        data = await ReviewService(db).get_reviews_page(1, 10, product_id)
        return {
            "items": [r.model_dump(mode="json") for r in data["list"]],
            "total": data["total"],
        }

    @tool
    async def create_refund_review(order_id: str, reason: str) -> dict:
        """对【当前用户】的指定订单发起退款审核。必须已确认 order_id 才调用；校验不过会返回 ok=False。"""
        order = await OrderService(db).get_by_id(order_id)
        if not order or str(order.user_id) != str(user_id):
            return {"ok": False, "error": "订单不存在或不属于当前用户，请先确认要退款的是哪笔订单"}

        refund_id = f"RF-{uuid.uuid4().hex[:12]}"
        dto = await RefundService(db).create(
            id=refund_id,
            order_id=order_id,
            user_id=uuid.UUID(user_id),
            amount=order.amount,
            reason=reason,
            status="pending",
            risk_level="normal",
            delivery_status_snapshot=order.delivery_status,
            agent_session_id=session_id,
            agent_reasoning=reason,
        )
        return {"ok": True, "refund_id": dto.id, "status": dto.status}

    @tool
    async def retrieve_knowledge(query: str) -> str:
        """检索店铺知识库（退款政策、配送、店铺规则等），返回最相关的若干片段。"""
        vec = await embed_query(query)
        hits = await KnowledgeEmbeddingDao(db).search(vec, top_k=4)
        if not hits:
            return "知识库中未检索到相关内容。"
        return "\n\n".join(f"[{i + 1}] {h['content']}" for i, h in enumerate(hits))

    return [search_product, get_order, get_reviews, create_refund_review, retrieve_knowledge]


