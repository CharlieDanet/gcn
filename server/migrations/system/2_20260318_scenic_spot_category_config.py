# 景点表增加 category_config_id 外键（关联分类配置表）
from tortoise import BaseDBAsyncClient

RUN_IN_TRANSACTION = True


async def upgrade(db: BaseDBAsyncClient) -> str:
    return """
    ALTER TABLE `business_scenic_spot`
    ADD COLUMN `category_config_id` CHAR(36) NULL COMMENT '关联分类配置表' AFTER `category`,
    ADD CONSTRAINT `fk_scenic_spot_category_config`
      FOREIGN KEY (`category_config_id`) REFERENCES `business_scenic_category` (`id`) ON DELETE SET NULL;
    """


async def downgrade(db: BaseDBAsyncClient) -> str:
    return """
    ALTER TABLE `business_scenic_spot`
    DROP FOREIGN KEY `fk_scenic_spot_category_config`,
    DROP COLUMN `category_config_id`;
    """
