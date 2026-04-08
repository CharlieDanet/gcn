# _*_ coding : UTF-8 _*_
# @Comment : 临时脚本 - 向 system_permission 插入“测试专用”顶级菜单与“二级测试”子菜单，并分配给管理员角色
# 使用方式：在 server 目录下执行 python add_test_menu.py
#
# 插入数据后刷新权限缓存（本脚本已自动清除 Redis 用户缓存，以下供手动刷新时参考）：
# 1) authAPI：用户重新登录后会自动拉取最新菜单；或调用 GET /auth/routes 会先读 Redis，无缓存则从 Casbin 查并写入。
# 2) Redis：删除 user_info:* 与 user_routes:*，使下次请求 /auth/info 或 /auth/routes 时重新从 Casbin 加载并写回缓存。

import asyncio
import sys
from pathlib import Path

# 确保以 server 为工作目录，便于解析 models / utils
if Path(__file__).resolve().parent != Path.cwd():
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from tortoise import Tortoise

from models import SystemPermission, SystemRole
from models.permission import PermissionType
from utils.casbin import CasbinEnforcer
from utils.config import config
from utils.database import _build_db_connection, _build_db_apps
from utils.get_redis import RedisKeyConfig, RedisUtil
from utils.log import logger


# 顶级菜单
TOP_MENU = {
    "title": "测试中心",
    "name": "TestCenter",
    "path": "/test",
    "component": "/index/index",
    "menu_type": PermissionType.MENU,
    "parent_id": None,
    "min_user_type": 0,
    "order": 999,
}
# 二级菜单（parent 在插入顶级后填充）
SUB_MENU_TEMPLATE = {
    "title": "功能验证",
    "name": "TestSub",
    "path": "/test/sub",
    "component": "/test/index",
    "menu_type": PermissionType.MENU,
    "min_user_type": 0,
    "order": 999,
}

# 分配给该角色（通常为超级管理员使用的角色）
ADMIN_ROLE_CODE = "admin"


async def init_tortoise():
    """初始化 Tortoise-ORM（使用 config.yaml 中的 database 配置）"""
    db_config = config.database()
    tortoise_config = {
        "connections": _build_db_connection(db_config),
        "apps": _build_db_apps(),
        "use_tz": False,
        "timezone": getattr(db_config, "timezone", "Asia/Shanghai"),
    }
    await Tortoise.init(config=tortoise_config)
    logger.info("Tortoise-ORM 初始化完成")


async def clear_user_cache(redis):
    """清除 Redis 中的用户信息与用户路由缓存，使权限/菜单生效"""
    for key_pattern in (f"{RedisKeyConfig.USER_INFO.key}:*", f"{RedisKeyConfig.USER_ROUTES.key}:*"):
        keys = []
        async for key in redis.scan_iter(match=key_pattern):
            keys.append(key)
        if keys:
            await redis.delete(*keys)
            logger.info(f"已清除缓存 key 数量: {len(keys)} ({key_pattern})")


async def main():
    redis = None
    try:
        await init_tortoise()

        # 若已存在同名/同 path 的菜单则跳过插入，避免重复
        existing_top = await SystemPermission.get_or_none(
            name=TOP_MENU["name"], path=TOP_MENU["path"], is_del=False
        )
        if existing_top:
            logger.info(f"顶级菜单已存在: id={existing_top.id}, name={existing_top.name}")
            top_perm = existing_top
        else:
            top_perm = await SystemPermission.create(is_del=False, **TOP_MENU)
            logger.info(f"已创建顶级菜单: id={top_perm.id}, title={top_perm.title}")

        sub_template = {**SUB_MENU_TEMPLATE, "parent_id": top_perm.id}
        existing_sub = await SystemPermission.get_or_none(
            name=sub_template["name"], path=sub_template["path"], is_del=False
        )
        if existing_sub:
            logger.info(f"二级菜单已存在: id={existing_sub.id}, name={existing_sub.name}")
            sub_perm = existing_sub
        else:
            sub_perm = await SystemPermission.create(is_del=False, **sub_template)
            logger.info(f"已创建二级菜单: id={sub_perm.id}, title={sub_perm.title}")

        # 初始化 Redis 与 Casbin，并将两个菜单权限赋给管理员角色
        redis = await RedisUtil.create_redis_connection()
        await CasbinEnforcer.init(redis)

        role = await SystemRole.filter(code=ADMIN_ROLE_CODE, is_del=False).first()
        if not role:
            logger.warning(f"未找到角色 code={ADMIN_ROLE_CODE}，请手动在【角色管理】中为对应角色分配上述菜单权限")
        else:
            for perm in (top_perm, sub_perm):
                added = await CasbinEnforcer.add_permission_for_role(
                    role.code, str(perm.id), "menu"
                )
                if added:
                    logger.info(f"已为角色 {role.code} 添加菜单权限: {perm.title} ({perm.id})")
                else:
                    logger.info(f"角色 {role.code} 已拥有菜单权限: {perm.title} ({perm.id})")

        # 清除用户缓存，使前端重新拉取路由后能看到新菜单
        await clear_user_cache(redis)
        logger.success("测试菜单添加完成。请重新登录或刷新前端以看到「测试中心」与「功能验证」菜单。")

    except Exception as e:
        logger.error(f"执行失败: {e}", exc_info=True)
        raise
    finally:
        await Tortoise.close_connections()
        if redis:
            await RedisUtil.close_redis_connection(redis)
        logger.info("数据库与 Redis 连接已关闭")


if __name__ == "__main__":
    asyncio.run(main())
