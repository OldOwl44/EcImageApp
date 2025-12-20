from __future__ import annotations

import os
import re
from logging import DEBUG, FileHandler, Logger, getLogger
from logging.handlers import RotatingFileHandler
from typing import Annotated, List, Set, Tuple

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from ec_image.config.paths import app_dir

config_logger = getLogger(__name__)

# * ----- 設定を読み込む env ファイルを決定する ----- *
env = os.getenv("APP_ENV", "production").lower()
env_file_map = {
    "development": ".envs/.env.development",
    "production": ".envs/.env.production",
    "test": ".envs/.env.test",
}

base_dir = app_dir()
env_path = base_dir / env_file_map.get(env, ".envs/.env")

if not os.path.exists(env_path):
    raise FileNotFoundError(f"環境ファイル '{env_path}' が見つかりません")


# * ----- 設定読み込み用クラスを定義 ----- *
class Settings(BaseSettings):
    app_env: str = "production"
    debug: bool = False

    fonts_dir: str = "assets/fonts"
    image_dir: str = "assets"

    image_extensions: Annotated[List[str], NoDecode] = [".jpg"]
    group_size: int = 20
    recursive_search: bool = True
    thumb_size: Annotated[Tuple[int, int], NoDecode] = (80, 80)
    preview_size: Annotated[Tuple[int, int], NoDecode] = (1000, 1000)

    output_rename_format: str = "{key}_{frame}.jpg"
    frame_offset: int = 50

    @field_validator("image_extensions", mode="before")
    @classmethod
    def split_image_extensions(cls, v) -> List[str]:
        return [ext.strip() for ext in v.split(",")]

    @field_validator("image_extensions")
    @classmethod
    def check_image_extensions(cls, v) -> List[str]:
        usable: Set[str] = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}

        upper = [ext for ext in v if re.search("[A-Z]", ext)]
        invalid = [ext for ext in v if ext not in usable]

        if upper or invalid:
            raise ValueError(
                f"拡張子のリストに不適切な値が含まれています: 大文字={upper}, 無効={invalid}"
            )

        return v

    @field_validator("thumb_size", mode="before")
    @classmethod
    def split_thumb_size(cls, v) -> Tuple[int, int]:
        if isinstance(v, str):
            parts = [p.strip() for p in v.split(",")]
            if len(parts) != 2:
                raise ValueError(
                    "thumb_size は '幅,高さ' の形式で指定してください。(例: 80,80)"
                )
            return int(parts[0]), int(parts[1])

        raise ValueError(f"thumb_size の値を解決できませんでした: {v!r}")

    @field_validator("preview_size", mode="before")
    @classmethod
    def split_preview_size(cls, v) -> Tuple[int, int]:
        if isinstance(v, str):
            parts = [p.strip() for p in v.split(",")]
            if len(parts) != 2:
                raise ValueError(
                    "preview_size は '幅,高さ' の形式で指定してください。(例: 80,80)"
                )
            return int(parts[0]), int(parts[1])

        raise ValueError(f"preview_size の値を解決できませんでした: {v!r}")

    model_config = SettingsConfigDict(env_file=env_path)  # type: ignore


# * ----- 設定読み込みクラスをインスタンス化 ----- *
try:
    config = Settings()
except FileNotFoundError as e:
    config_logger.exception("環境ファイルの読み込みに失敗しました")
    exit(1)
except ValueError as e:
    config_logger.exception("環境設定値に問題があります")
    exit(1)
except Exception as e:
    config_logger.exception("予期せぬエラーが発生しました")
    exit(1)


def logger_setup(logger: Logger) -> None:
    logger.setLevel(DEBUG)
    f_handler = RotatingFileHandler(
        "./log/application.log", maxBytes=4000, backupCount=10
    )
    if not any(isinstance(h, FileHandler) for h in logger.handlers):
        logger.addHandler(f_handler)
