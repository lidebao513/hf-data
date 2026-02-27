#SFT数据自动化校验器
#复用边界值分析、等价类划分、合规性检查测试思维，覆盖6条质量红线+json schema校验+敏感词检查+格式校验，输出excel格式校验报告，
# 支持单文件/批量目录校验

import json
import os
import re
from idlelib.iomenu import errors
from os.path import exists

from jsonschema import validate,ValidationError
import pandas as pd

SCHEMA_DIR = "schema"
SENTITIVE_WORDS_FILE="stopwords.txt"
#质量红线校验正则（无意义的内容，过短输出，空内容）
EMPTY_PATTERN = re.compile(r"^\s*$")
TOO_SHORT_OUTPUT = re.compile(r"^.{1,4}$") #输出少于5个字为无意义

def load_schema(schema_type):
    """
    加载指定类型的json schema文件
    :param schema_type:
    :return:
    """
    schema_map={
        "single":"sft_single_round.json",
        "multi":"sft_multi_round.json",
        "multimodel":"sft_multi_model.json"
    }

    schema_path = os.path.join(SCHEMA_DIR,schema_map[schema_type])
    if not os.path.exists(schema_path):
        raise FileNotFoundError("schema file not found")
    with open(schema_path,"r",encoding="utf-8") as f:
        return json.load(f)

def init_sensitive_words():
    """初始化敏感词"""
    if not exists(SENTITIVE_WORDS_FILE):
        with open(SENTITIVE_WORDS_FILE,"w",encoding="utf-8") as f:
            f.write("")
        return  set()
    with open(SENTITIVE_WORDS_FILE,"r",encoding='utf-8') as f:
        return  set([word.strip() for word in f if word.strip()])


def check_sensitive_content(content,sensitive_words):
    """检查内容中是否包含敏感词"""
    for word in sensitive_words:
        if word in content and word !="":
            return True, word
    return False,None


def validate_single_round(data,schema,sensitive_words):
    """单论数据全量校验:schema,质量红线，敏感词，边界值 """
    errors = []
    try:
        #1.json schema 合规性校验
        validate(instance=data,schema=schema)
    except ValidationError as e:
        errors.append(f"schema 违规：{e.message[:60]} ")
        #2.指令校验（质量红线1）
    if EMPTY_PATTERN.match(data["instruction"]):
        errors.append("质量红线：指令为空")
    if len(data["instruction"])>500:
        errors.append("边界值：指令长度太长")
    #3.输出校验（质量红线2/5/6）
    if EMPTY_PATTERN.match(data["output"]):
        errors.append("质量红线：输出为空")
    if TOO_SHORT_OUTPUT.match(data["output"]):
        errors.append("质量红线：输出太短")
    if "回答" in data["instruction"] and not any([k in data["output"] for k in ["python","Python","查询","技术","结果" ]]):
        errors.append("质量红线：答非所问")
    # 4.敏感词校验（质量红线4）
    all_content = data["instruction"]+data["input"]+data["output"]
    is_sensitive, word = check_sensitive_content(all_content,sensitive_words)
    if is_sensitive:
        errors.append(f"质量红线：有敏感词，{word}")
    # 5.格式统一校验（质量红线3）
    if data["input"] and len(data["input"]) <5 and "总结" not in data["instruction"] and "解释" not in data["instruction"]:
        errors.append("格式问题：非总结/解释场景，input 无需填充内容")

    return errors

def load_data(json_file):
    data_list =[]
    if not os.path.exists(json_file):
        raise FileNotFoundError(f"待校验的文件不存在：{json_file}")

    with open(json_file,"r",encoding="utf-8") as f:
        for line in f:
          if line:
              #json.load方法将json格式的字符串解析成对应python数据类型，这里是字典
             data_list.append(json.loads(line))
    return data_list


def validate_multi_round(data,schema,sensitive_words):
    """
    多轮数据全量校验:schema,质量红线+对话逻辑
    :return:
    """
    errors =[]
    #1.schema check
    try:
        validate(instance=data,schema=schema)
    except ValidationError as e :
        errors.append(f"schema违规：{e.message[:60]}")
    conv = data["conversations"]
    #2.对话逻辑校验
    for i in range(1,len(conv)):
        if conv[i]["role"] == conv[i-1]["role"]:
            errors.append("质量红线：连续相同角色，对话逻辑断层")
    #3.内容非空校验
    for c in conv:
        if EMPTY_PATTERN.match(c["content"]) or TOO_SHORT_OUTPUT.match(c["content"]):
            errors.append(f"质量红线：{c['role']}内容为空")
    #4.敏感词校验
    all_content="".join([c["content"] for c in conv])
    is_sensitive,word = check_sensitive_content(all_content,sensitive_words)
    if is_sensitive:
        errors.append(f"质量红线：含敏感词[{word}]")
    return errors


def validate_multimodel(data,schema,sensitive_words):
    """
     多模态数据全量校验：schema+图文对齐+路径有效性
    :return:
    """
    errors=[]
    #1.schema 校验
    try:
        validate(instance=data,schema=schema)
    except ValidationError as e:
        errors.append(f"schema违规：{e.message[:60]}")
    #2.图像路径校验
    if not os.path.exists(data["image"]) and not data["image"].startswith(("http://")):
        errors.append("质量红线：图像路径不存在且非网络地址")
    #3.图文对齐校验
    if data["image_desc"] and data["image_desc"] not in data["output"] and len(data["image_desc"]) >5 :
        errors.append("质量红线：图文未对齐，输出与图像描述不一致")
    #4.敏感词校验
    all_content =data["instruction"] +data["image_desc"]+data["output"]
    is_sensitive, word = check_sensitive_content(all_content, sensitive_words)
    if is_sensitive:
        errors.append(f"质量红线：含敏感词[{word}]")
    #5.输出无意义校验
    if TOO_SHORT_OUTPUT.match(data["output"]):
        errors.append("质量红线：输出无意义（少于5个字）")
    return errors

def batch_verify(file_path,schema_type):
    """
    批量校验 jsonl文件，输出excel校验报告

    :param file_path: 文件路径
    :param schema_type: 数据类型
    :return: 校验汇总报告，问题明细
    """
    #1.初始化资源
    schema = load_schema(schema_type)
    sensitive_words = init_sensitive_words()
    validate_fun = {
        "single":validate_single_round,
        "multi":validate_multi_round,
        "multimodel":validate_multimodel
    }[schema_type]

    #2.读取jsonl文件数据
    data_list = load_data(file_path)
    #3.逐行校验
    verify_detail=[]
    total = len(data_list)
    pass_num = 0
    for idx , data in enumerate(data_list):
        errors = validate_fun(data, schema, sensitive_words)
        if not errors:
            pass_num +=1
        verify_detail.append({
            "数据索引":idx,
            "是否合格": "是" if not errors else "否",
            "问题类型":"|".join(errors) if errors else "无"
        })
    #4.生成汇总报告
    pass_rate =round(pass_num/total*100,2)
    summary = {
        "校验文件":os.path.basename(file_path),
        "数据总数":total,
        "合格数":pass_num,
        "不合格数":total-pass_num,
        "合格率（%）":pass_rate,
        "校验时间":pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    #保存excel报告
    report_path = file_path.replace(".jsonl","_SFT数据校验报告.xlsx")
    with pd.ExcelWriter(report_path,engine="openpyxl") as writer:
        pd.DataFrame([summary]).to_excel(writer,sheet_name="校验汇总数据",index =False)
        pd.DataFrame(verify_detail).to_excel(writer,sheet_name="问题明细",index=False)
    print(f"\n SFT数据校验汇总：{summary}")
    print(f"校验报告已保存：{report_path}")
    return summary,verify_detail

DATA_DIR="data/"
def verify_dir(schema_type, dir_path=DATA_DIR):
    print(f"开始批量校验{dir_path}路径下所有jsonl文件")
    all_summary=[]
    for file in os.listdir(dir_path):
        if file.endswith(".jsonl") and not "校验报告" in file:
            file_path = os.path.join(dir_path,file)
            summary,_ = batch_verify(file_path, schema_type)
            all_summary.append(summary)
    #保存目录批量校验总报告
    total_report = pd.DataFrame(all_summary)
    total_report_path = os.path.join(dir_path,f"SFT数据批量校验总报告_{pd.Timestamp.now().strftime('%Y%m%d')}.xlsx")
    total_report.to_excel(total_report_path,index=False)
    print(f"\n 目录批量校验完成，总报告保存：{total_report_path}")
    return total_report

if __name__ == "__main__":
    # for data in load_data("data/sft_python_single_50.jsonl"):
    #     print(validate_single_round(data,schema=load_schema("single"),sensitive_words=init_sensitive_words()))
    # batch_verify("data/sft_python_single_50.jsonl","single")
    # batch_verify("data/sft_python_multi_20.jsonl","multi")
    batch_verify("data/sft_multi_model.jsonl","multimodel")


