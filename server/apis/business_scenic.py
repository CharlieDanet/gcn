# _*_ coding : UTF-8 _*_
# @Comment : 景点智慧管理 API。已修复参数顺序错误与引用路径问题。

from typing import Optional
from fastapi import APIRouter, Depends, Query, Request
from datetime import datetime

# 基础组件引入 - 确保路径与项目结构一致
# _*_ coding : UTF-8 _*_
from typing import Optional, List
from fastapi import APIRouter, Depends, Query, Request
from datetime import datetime

from annotation.auth import Auth, AuthController
from annotation.log import Log, OperationType

from models.scenic import ScenicSpot, ScenicStatus
from models.scenic_category import ScenicCategoryItem
from models.interaction import UserInteraction, ActionType

from schemas.business import ScenicSaveSchema, CategorySaveSchema
from utils.response import ResponseUtil

scenicAPI = APIRouter(prefix="/scenic")


# ---------- 景点分类 CRUD（需在 /{id} 之前定义） ----------

@scenicAPI.get("/categories", summary="获取景点分类列表")
@Auth(permission_list=["scenic_manage"])
async def get_categories(request: Request):
    total_in_table = await ScenicCategoryItem.all().count()
    print("DEBUG: 查到的分类总数(表内全部):", total_in_table)
    items = await ScenicCategoryItem.filter(is_del=False).order_by("sort", "created_at")
    print("DEBUG: is_del=False 过滤后数量:", len(items))
    data = [
        {
            "id": str(c.id),
            "name": c.name,
            "icon": c.icon or "",
            "sort": c.sort,
            "is_show": 0 if int(getattr(c, "is_show", 1)) == 0 else 1,
            "created_at": c.created_at.strftime("%Y-%m-%d %H:%M") if c.created_at else "",
        }
        for c in items
    ]
    return ResponseUtil.success(data=data)


@scenicAPI.post("/category/save", summary="新增/编辑景点分类")
@Auth(permission_list=["scenic_manage"])
@Log(title="景点分类维护", operation_type=OperationType.UPDATE)
async def save_category(request: Request, body: CategorySaveSchema):
    payload = body.model_dump(exclude_unset=True)
    cid = payload.pop("id", None)
    if cid:
        item = await ScenicCategoryItem.get_or_none(id=cid)
        if not item:
            return ResponseUtil.error(msg="分类不存在")
        await item.update_from_dict(payload).save()
        return ResponseUtil.success(msg="更新成功")
    if payload.get("is_show") is None:
        payload["is_show"] = 1
    await ScenicCategoryItem.create(**payload)
    return ResponseUtil.success(msg="新增成功")


@scenicAPI.delete("/category/{id}", summary="删除景点分类")
@Auth(permission_list=["scenic_manage"])
@Log(title="景点分类删除", operation_type=OperationType.DELETE)
async def delete_category(request: Request, id: str):
    item = await ScenicCategoryItem.get_or_none(id=id)
    if item:
        item.is_del = True
        await item.save()
    return ResponseUtil.success(msg="已删除")


def is_opening(hours: str) -> bool:
    """实时判定是否在营业时间内"""
    if not hours or "-" not in hours: return True
    try:
        start, end = hours.split("-")
        now = datetime.now().time()
        return datetime.strptime(start, "%H:%M").time() <= now <= datetime.strptime(end, "%H:%M").time()
    except:
        return True


@scenicAPI.get("/list", summary="获取景点列表（公开/管理通用）")
async def get_list(
        request: Request,  # 🌟 必须放在带默认值的参数前面
        name: Optional[str] = Query(None),
        category: Optional[int] = Query(None),
        category_config_id: Optional[str] = Query(None, description="分类配置表 ID（UUID），与 category 枚举二选一"),
        category_id: Optional[str] = Query(None, description="兼容旧参数，同 category_config_id"),
        status: Optional[int] = Query(None, description="开放状态：0-下架 1-营业 2-维护 3-封禁"),
        current_user: Optional[dict] = Depends(AuthController.get_current_user_optional)
):
    """
    权限逻辑：所有人可查 OPEN 状态的景点。管理员可查所有状态，并可按 status 筛选。
    支持按 category_config_id（分类配置表 UUID）或 category（枚举）筛选。
    """
    is_admin = False
    if current_user:
        is_admin = current_user.get("user_type") in [0, 1]

    query = ScenicSpot.all()
    if not is_admin:
        query = query.filter(status=ScenicStatus.OPEN)
    elif status is not None:
        query = query.filter(status=status)

    if name:
        query = query.filter(name__icontains=name)
    if category:
        query = query.filter(category=category)
    cid = category_config_id or category_id
    if cid:
        query = query.filter(category_config_id=cid)

    spots = await query.order_by("-created_at")

    res = []
    for s in spots:
        # 修正：tortoise 模型对象转字典推荐方式
        data = {
            "id": s.id,
            "name": s.name,
            "category": s.category,
            "category_id": str(s.category_config_id) if s.category_config_id else None,
            "summary": s.summary,
            "main_image": s.main_image,
            "status": s.status,
            "ticket_price": float(s.ticket_price),
            "opening_hours": s.opening_hours,
            "dim_score_1": s.dim_score_1,
            "dim_score_2": s.dim_score_2,
            "dim_score_3": s.dim_score_3,
            "dim_score_4": s.dim_score_4,
            "dim_score_5": s.dim_score_5,
            "is_opening": is_opening(s.opening_hours),
            "created_at": s.created_at.strftime("%Y-%m-%d %H:%M") if s.created_at else ""
        }
        # 实时聚合简单统计
        data['fav_count'] = await UserInteraction.filter(scenic=s, action_type=ActionType.FAVORITE,
                                                         is_valid=True).count()
        res.append(data)

    return ResponseUtil.success(data=res)


@scenicAPI.get("/{id}", summary="获取景点详情")
@Auth(permission_list=["scenic_manage"])
async def get_scenic_detail(
        request: Request,
        id: str,
        current_user: dict = Depends(AuthController.get_current_user)
):
    """
    通过 UUID 查询景点，返回完整信息，支持三段式详情展示（图片、详情、交互统计）。
    含：基础信息、媒体信息、统计信息（like/collect/comment）、当前用户状态（is_liked/is_collected）。
    """
    spot = await ScenicSpot.get_or_none(id=id)
    if not spot:
        return ResponseUtil.error(msg="景点不存在")

    uid = current_user.get("id")
    like_count = await UserInteraction.filter(scenic=spot, action_type=ActionType.LIKE, is_valid=True).count()
    collect_count = await UserInteraction.filter(scenic=spot, action_type=ActionType.FAVORITE, is_valid=True).count()
    comment_count = await UserInteraction.filter(
        scenic=spot, action_type=ActionType.RATING, is_valid=True
    ).count()

    is_liked = False
    is_collected = False
    is_disliked = False
    if uid:
        is_liked = await UserInteraction.filter(
            user_id=uid, scenic=spot, action_type=ActionType.LIKE, is_valid=True
        ).exists()
        is_collected = await UserInteraction.filter(
            user_id=uid, scenic=spot, action_type=ActionType.FAVORITE, is_valid=True
        ).exists()
        is_disliked = await UserInteraction.filter(
            user_id=uid, scenic=spot, action_type=ActionType.DISLIKE, is_valid=True
        ).exists()

    data = {
        "id": spot.id,
        "name": spot.name,
        "category": spot.category,
        "summary": spot.summary,
        "description": spot.description,
        "main_image": spot.main_image,
        "images": spot.images or [],
        "status": spot.status,
        "ticket_price": float(spot.ticket_price),
        "opening_hours": spot.opening_hours,
        "address": spot.address,
        "is_opening": is_opening(spot.opening_hours),
        "created_at": spot.created_at.strftime("%Y-%m-%d %H:%M") if spot.created_at else "",
        "like_count": like_count,
        "collect_count": collect_count,
        "comment_count": comment_count,
        "is_liked": is_liked,
        "is_collected": is_collected,
        "is_disliked": is_disliked,
    }
    return ResponseUtil.success(data=data)


@scenicAPI.post("/save", summary="保存/修改景点（管理员）")
@Auth(permission_list=["scenic_manage"])
@Log(title="景点维护", operation_type=OperationType.UPDATE)
async def save_scenic(
        request: Request,
        data: ScenicSaveSchema,
        user: dict = Depends(AuthController.get_current_user)
):
    print("DEBUG: 收到保存请求数据:", data.model_dump())
    data_dict = data.model_dump(exclude={'id'})
    if data.id:
        spot = await ScenicSpot.get_or_none(id=data.id)
        if not spot: return ResponseUtil.error(msg="景点不存在")
        await spot.update_from_dict(data_dict).save()
        return ResponseUtil.success(msg="更新成功")
    else:
        await ScenicSpot.create(**data_dict)
        return ResponseUtil.success(msg="发布成功")


@scenicAPI.delete("/{id}", summary="软删除景点（管理员）")
@Auth(permission_list=["scenic_manage"])
async def delete_scenic(request: Request, id: str):
    spot = await ScenicSpot.get_or_none(id=id)
    if spot:
        spot.status = ScenicStatus.CLOSED
        await spot.save()
    return ResponseUtil.success(msg="已下架")