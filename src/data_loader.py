#数据集加载
#统一封装本地文件和hugging face hub数据集的加载逻辑，处理异常（如文件不存在、hub数据集未下载），并搭配日志记录
from datasets import load_dataset, Dataset
from loguru import logger
import yaml
import os

#加载配置文件
def load_config(config_path = "config/valiate_cofig.yalm"):
    try:
        with open(config_path,"r",encoding="utf-8") as f:
            config =yaml.safe_load(f)
            logger.success(f"配置文件加载成功：{config_path}")
            return config
    except FileNotFoundError:
        logger.error(f"配置文件不存在：{config_path}")
        raise
    except Exception as e:
        logger.error(f"配置文件加载失败：{e}")
        raise

#核心： hugging datasets 加载数据集
def load_hf_dataset(config):
    ds_config = config["dataset"]
    try:
        if ds_config["type"] =="local":
            dataset = load_dataset(
                ds_config["format"],
                data_files=ds_config["path"],
                split=ds_config["split"]
                                   )
        elif ds_config["type"]=="hub":
            # 加载hugging face hub数据集（需联网，如imdb,mnist）
            dataset = load_dataset(
                ds_config["path"],
                split=ds_config["split"]
            )
        else:
            raise ValueError(f"不支持数据类型：{ds_config['type']},仅支持local/hub")
        logger.success(f"数据集加载成功：{ds_config['path']}")
    except FileNotFoundError:
        logger.error(f"本地数据文件不存在：{ds_config['path']}")
        raise
    except Exception as e:
        logger.error(f"数据集加载失败：{e}")
        raise

#初始化：加载配置+数据集
def init_dataset():
    config = load_config()
    dataset = load_hf_dataset(config)
    return config,dataset

#日志配置
logger.add(
    "logs/validation_{time.YYYYMMDD}.log",
    level="INFO",
    rotation="1 day",
    retention="7 days",
    encoding="utf-8"
)