# _*_ coding : UTF-8 _*_
# @Comment : 交互 API。防刁民点：利用唯一索引实现自动“反转收藏”，支持追评嵌套查询。

from typing import Optional
from fastapi import APIRouter, Depends, Request, Query
from tortoise.exceptions import IntegrityError
from models.interaction import UserInteraction, ActionType, AuditStatus

from schemas.business import InteractionPostSchema
from annotation.auth import Auth, AuthController
from utils.response import ResponseUtil

interactionAPI = APIRouter(prefix="/interaction")


@interactionAPI.post("/post", summary="产生交互行为（点击、收藏、评价、追评）")
async def post_interaction(params: InteractionPostSchema, request: Request,
                           user: dict = Depends(AuthController.get_current_user)):
    """
    核心防御逻辑：
    1. 连点收藏：触发唯一约束 -> 逻辑上自动切换 is_valid（点一下收藏，点二下取消）。
    2. 恶意差评：audit_status 默认通过，管理员后台可一键 SPAM。
    """
    uid = user['id']

    # 针对 点赞/收藏/不感兴趣 这种二元操作，执行“反转逻辑”（点一下开启，再点一下取消）
    if params.action_type in [ActionType.LIKE, ActionType.FAVORITE, ActionType.DISLIKE]:
        existing = await UserInteraction.get_or_none(
            user_id=uid, scenic_id=params.scenic_id,
            action_type=params.action_type
        )
        if existing:
            try:
                existing.is_valid = not existing.is_valid
                await existing.save()
                return ResponseUtil.success(msg="操作成功", data={"is_valid": existing.is_valid})
            except IntegrityError:
                return ResponseUtil.error(msg="请勿重复操作")
        # 不存在则创建一条有效记录
        try:
            await UserInteraction.create(
                user_id=uid, scenic_id=params.scenic_id,
                action_type=params.action_type, is_valid=True
            )
            return ResponseUtil.success(msg="操作成功", data={"is_valid": True})
        except IntegrityError:
            return ResponseUtil.error(msg="请勿重复操作")

    # 针对 评价/追评
    meta = {
        "ip_address": request.client.host,
        "user_agent": request.headers.get("user-agent"),
        "content_count": len(params.content) if params.content else 0
    }

    try:
        new_act = await UserInteraction.create(
            user_id=uid, **params.model_dump(), **meta
        )
        return ResponseUtil.success(data={"id": new_act.id}, msg="发布成功")
    except IntegrityError:
        return ResponseUtil.error(msg="请勿重复操作")


@interactionAPI.get("/all", summary="管理端获取所有评论")
@Auth(permission_list=["scenic_manage"])
async def get_all_comments(
    request: Request,
    keyword: Optional[str] = Query(None, description="评论内容关键字模糊搜索"),
    scenic_id: Optional[str] = Query(None, description="按景点筛选"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: dict = Depends(AuthController.get_current_user),
):
    """查询 action_type=2(RATING) 的所有记录，支持分页与内容关键字；关联 user、scenic 用于展示谁评的、评的哪个景点。"""
    qs = (
        UserInteraction.filter(action_type=ActionType.RATING)
        .prefetch_related("user", "scenic")
        .order_by("-created_at")
    )
    if scenic_id:
        qs = qs.filter(scenic_id=scenic_id)
    if keyword and keyword.strip():
        qs = qs.filter(content__icontains=keyword.strip())
    total = await qs.count()
    items = await qs.offset((page - 1) * page_size).limit(page_size)
    rows = []
    for i in items:
        rows.append({
            "id": str(i.id),
            "scenic_id": str(i.scenic_id),
            "scenic_name": i.scenic.name if i.scenic else "",
            "user_id": str(i.user_id),
            "username": i.user.username if i.user else "",
            "content": i.content or "",
            "rating": i.rating,
            "audit_status": i.audit_status,
            "is_valid": i.is_valid,
            "ip_address": i.ip_address or "",
            "created_at": i.created_at.strftime("%Y-%m-%d %H:%M") if i.created_at else "",
        })
    return ResponseUtil.success(data={"list": rows, "total": total})


@interactionAPI.get("/all_comments", summary="全量评论列表（含追评，管理端）")
@Auth(permission_list=["scenic_manage"])
async def get_all_comments_legacy(
    scenic_id: Optional[str] = Query(None, description="按景点筛选"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: dict = Depends(AuthController.get_current_user),
):
    """返回所有评价/追评，含景点名称、用户名、审核状态。"""
    qs = UserInteraction.filter(
        action_type__in=[ActionType.RATING, ActionType.FOLLOW_UP]
    ).prefetch_related("user", "scenic").order_by("-created_at")
    if scenic_id:
        qs = qs.filter(scenic_id=scenic_id)
    total = await qs.count()
    items = await qs.offset((page - 1) * page_size).limit(page_size)
    rows = []
    for i in items:
        rows.append({
            "id": str(i.id),
            "scenic_id": str(i.scenic_id),
            "scenic_name": i.scenic.name if i.scenic else "",
            "user_id": str(i.user_id),
            "username": i.user.username if i.user else "",
            "content": i.content or "",
            "rating": i.rating,
            "audit_status": i.audit_status,
            "is_valid": i.is_valid,
            "ip_address": i.ip_address or "",
            "created_at": i.created_at.strftime("%Y-%m-%d %H:%M") if i.created_at else "",
        })
    return ResponseUtil.success(data={"list": rows, "total": total})


@interactionAPI.get("/comments/{scenic_id}", summary="获取评论树（初评+追评）")
async def get_comment_tree(scenic_id: str):
    # 1. 获取所有有效的初评
    primaries = await UserInteraction.filter(
        scenic_id=scenic_id, action_type=ActionType.RATING,
        is_valid=True, audit_status=AuditStatus.APPROVED
    ).prefetch_related("user").order_by("-created_at")

    res = []
    for p in primaries:
        p_data = p.__dict__
        p_data['username'] = p.user.username
        # 2. 递归查询该初评下的所有追评
        follows = await UserInteraction.filter(
            parent_id=p.id, action_type=ActionType.FOLLOW_UP, is_valid=True
        ).prefetch_related("user").order_by("created_at")

        p_data['follow_ups'] = [
            {**f.__dict__, "username": f.user.username} for f in follows
        ]
        res.append(p_data)

    return ResponseUtil.success(data=res)


@interactionAPI.post("/comment/{id}/approve", summary="审核通过评论（管理端）")
@Auth(permission_list=["scenic_manage"])
async def approve_comment(
    id: str,
    user: dict = Depends(AuthController.get_current_user),
):
    comment = await UserInteraction.get_or_none(id=id)
    if not comment:
        return ResponseUtil.error(msg="评论不存在")
    if comment.action_type not in (ActionType.RATING, ActionType.FOLLOW_UP):
        return ResponseUtil.error(msg="仅支持评价/追评")
    comment.audit_status = AuditStatus.APPROVED
    await comment.save()
    return ResponseUtil.success(msg="已通过")


@interactionAPI.delete("/comment/{id}", summary="删除/屏蔽评论（本人或管理员）")
async def delete_my_comment(id: str, user: dict = Depends(AuthController.get_current_user)):
    comment = await UserInteraction.get_or_none(id=id, user_id=user['id'])
    if not comment:
        # 如果不是本人，检查是否是管理员
        if await AuthController.is_admin(user['id']):
            comment = await UserInteraction.get_or_none(id=id)

    if comment:
        comment.is_valid = False  # 逻辑删除
        await comment.save()
        return ResponseUtil.success(msg="已删除")
    return ResponseUtil.error(msg="无权操作或记录不存在")