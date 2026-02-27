# 通用校验工具，
# 将值域校验、缺失率校验、重复值校验等通用逻辑封装为工具函数，pytest可直接调用
from datasets import Dataset
from loguru import logger
import  numpy as np
#计算字段缺失率
def calculate_missing_rate(dataset:Dataset,column):
    #hf datasets 用filter统计缺失值
    missing_num=len(dataset.filter(lambda x : x[column] is None or np.isnan(x[column])))
    missing_rate = missing_num/len(dataset) if len(dataset)>0 else 1.0
    logger.info(f"字段{column}缺失率：{missing_rate:4f}")
    return missing_rate

#校验数值字段值域
def check_numeric_range(value,min_val,max_vale):
    if np.isnan(value):
        return True
    return min_val <= value <=max_vale

#校验枚举字段值
def check_enum_value(value,enum_list):
    if value is None:
        return  True
    return value in enum_list

#统计字段重复数
def calulate_duplicate_num(dataset:Dataset,column):
    #转换为pandas，方便去重（dataset 可无缝转换）
    df = dataset.to_pandas()
    duplicate_num = df[column].duplicate().sum()
    logger.info(f"字段{column} 重复数：{duplicate_num}")