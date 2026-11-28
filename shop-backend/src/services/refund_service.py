from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import AppError, NotFoundError
from src.dao.refund_dao import RefundDao
from src.dto.refund_dto import RefundReviewDto, RefundsResponse
from src.models.users import User
from src.services.base_service import BaseService


class RefundService(BaseService):
    def __init__(self, db: AsyncSession):
        super().__init__(RefundDao(db), RefundReviewDto)
        self.dao: RefundDao = self.dao  # type: ignore[assignment]

    async def get_refund_page(
        self, page: int, page_size: int, status: str | None = None
    ) -> RefundsResponse:
        rows = await self.dao.get_all_refunds(page, page_size, status)
        total = await self.dao.get_refund_count(status)
        items = []
        for review, product_name in rows:
            dto = RefundReviewDto.model_validate(review)
            dto.product_name = product_name
            items.append(dto)
        offset = (page - 1) * page_size
        return RefundsResponse(
            list=items,
            total=total,
            has_more=offset + len(items) < total,
        )

    async def _review(
        self, refund_id: str, target_status: str, reviewer: User, remark: str | None
    ) -> RefundReviewDto:
        row = await self.dao.get_refund_with_product(refund_id)
        if not row:
            raise NotFoundError("审核单不存在")
        review, product_name = row
        if review.status not in ("pending", "pending_manual"):
            raise AppError("该审核单已处理，不能重复操作")

        # 通过审核时在此处调用实际退款服务（支付网关）。
        # 当前仅更新审核状态，退款执行由后续接入的支付/退款服务完成。
        await self.dao.review(
            refund_id=refund_id,
            status=target_status,
            reviewer_id=reviewer.id,
            remark=remark,
        )

        row = await self.dao.get_refund_with_product(refund_id)
        review, product_name = row
        dto = RefundReviewDto.model_validate(review)
        dto.product_name = product_name
        return dto

    async def approve(
        self, refund_id: str, reviewer: User, remark: str | None = None
    ) -> RefundReviewDto:
        return await self._review(refund_id, "approved", reviewer, remark)

    async def reject(
        self, refund_id: str, reviewer: User, remark: str | None = None
    ) -> RefundReviewDto:
        return await self._review(refund_id, "rejected", reviewer, remark)
