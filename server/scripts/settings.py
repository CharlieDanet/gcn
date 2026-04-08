# _*_ coding : UTF-8 _*_
# @Comment : 配置加载器 - 从 config.yaml 读取 database + tortoise_apps，生成 DB_CONFIG（唯一数据源）

import yaml
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config.yaml"


def load_db_config():
    """从 config.yaml 读取 database 与 tortoise_apps，生成 Tortoise 所需 DB_CONFIG。"""
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(f"找不到配置文件: {CONFIG_PATH}")

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        conf = yaml.safe_load(f)

    if "database" not in conf:
        raise KeyError("config.yaml 中缺少 database 配置")
    if "tortoise_apps" not in conf:
        raise KeyError("config.yaml 中缺少 tortoise_apps 配置")

    db_info = conf["database"]
    url = (
        f"mysql://{db_info['username']}:{db_info['password']}@"
        f"{db_info['host']}:{db_info['port']}/{db_info['database']}"
    )

    apps = {}
    for app_name, models in conf["tortoise_apps"].items():
        apps[app_name] = {
            "models": list(models),
            "default_connection": "default",
        }

    # return {
    #     "connections": {"default": url},
    #     "apps": apps,
    # }
    # 🌟 关键改动：不再从配置文件读取，直接定义模型路径
    # 确保包含了最新的 models.scenic_category
    return {
        "connections": {"default": url},
        "apps": {
            "system": {
                "models": [
                    "models.user", "models.department", "models.role",
                    "models.config", "models.file", "models.log",
                    "models.permission", "models.casbin", "models.notification"
                ],
                "default_connection": "default",
            },
            "business": {
                "models": [
                    "models.scenic",
                    "models.scenic_category",  # 🌟 必须加上这个，解决之前的报错
                    "models.behavior",
                    "models.interaction",
                    "models.metric"
                ],
                "default_connection": "default",
            }
        },
    }


# 全局变量供 doctor、config、simulation_data 等脚本引用
DB_CONFIG = load_db_config()

# 从 config.yaml 读取 JWT salt，供仿真脚本等使用（不依赖 utils.config）
try:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        _conf = yaml.safe_load(f) or {}
    JWT_SALT = (_conf.get("jwt") or {}).get("salt", "fastapi-vue-admin")
except Exception:
    JWT_SALT = "fastapi-vue-admin"