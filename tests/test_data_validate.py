import pytest
from datasets import Dataset
from loguru import logger
from src.data_loader import init_dataset
from src.validate_utils import (calculate_missing_rate,check_numeric_range,check_enum_value,calulate_duplicate_num)

#初始化数据集和配置，所有用例共享
@pytest.fixture(scope="module") #module级别：整个文件仅执行一次
def dataset_and_config():
    dataset,config = init_dataset()
    yield dataset,config
    logger.info("数据校验用例执行完成，资源释放")

#testcase1：校验必填字段是否存在
def test_required_columns(dataset_and_config):
    dataset ,config = dataset_and_config
    required_cols = config["validate_rules"]["required_columns"]
    actual_cols = dataset.column_names
    assert  set(required_cols).issubset(set(actual_cols)),\
        f"缺失必选字段：{set(required_cols)}- {set(actual_cols)}"
    logger.success("必选字段校验通过")

#testcase2:校验字段数据类型是否符合要求
def test_column_dtypes(dataset_and_config):
    dataset ,config = dataset_and_config
    dtype_rules = config["validate_rules"]["column_dtypes"]
    #dataset 的schema获取字段类型
    dataset_schema = dataset.features
    for col , expect_dtype in dtype_rules.items():
        actual_dtype = str(dataset_schema[col].dtype)
        assert actual_dtype == expect_dtype,\
            f"字段{col}类型不匹配：预期{expect_dtype}，实际{actual_dtype}"
    logger.success("字段类型校验通过")

#testcase3：校验字段值域、枚举值


#testcase4：校验唯一字段无重复


#testcase5：校验字段缺失值不超过阈值