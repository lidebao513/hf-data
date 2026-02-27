import os
import pytest
from sft_data_builder import build_single_by_tpl,save_jsonl
from sft_data_verifer import batch_verify
# 将造数+验数封装为自动化测试用例，贴合构造+测试一体化需求，可直接执行 pytest -v 运行，生成测试报告

#1.测试数据准备
TEST_PYTHON_QA =[
    {
    "question":"Python的生成器是什么","answer":"Python的生成器是一种特殊的迭代器，使用yield关键字定义。与普通函数不同，生成器函数在每次调用next()时执行到yield语句处暂停，并返回一个值，下次调用时从暂停处继续执行"
    },
    {
    "question": "解释一下Python的装饰器功能", "answer": "Python的装饰器是一种高级功能，允许你在不修改原函数代码的情况下，为函数添加额外的功能。装饰器本质上是一个接受函数作为参数并返回一个新函数的可调用对象。常见的应用场景包括日志记录、性能测试、事务处理、缓存和权限校验等。"
    }
]

TEST_OUTPUT_FILE="test_sft_python_single_2.jsonl"

#2.造数功能测试用例
def test_single_round_template_build():
    """
    测试单论问答模板造数正确性（sft-001）
    :return:
    """
    #执行造数
    sft_data = build_single_by_tpl("python技术问答",TEST_PYTHON_QA)
    #断言
    assert len(sft_data)==2,"造数数量错误"
    for data in sft_data:
        assert "instruction" in data ,"缺失instruction字段"
        assert "output" in data ,"缺失output字段"
        assert data["input"]=="","input字段应为空"

def test_save_jsonl():
    """测试文件保存功能"""
    sft_data =build_single_by_tpl("python技术问答",TEST_PYTHON_QA)
    file_path = save_jsonl(sft_data,TEST_OUTPUT_FILE)
    #断言
    assert  os.path.exists(file_path),"jsonl文件未生成"
    assert  os.path.getsize(file_path)>0,"json文件为空"

def test_single_round_data_quality():
    """
    测试单论数据质量，要求合格率100%（sft-002）
    :return:
    """
    sft_data = build_single_by_tpl("python技术问答", TEST_PYTHON_QA)
    file_path = save_jsonl(sft_data, TEST_OUTPUT_FILE)
    report,_ = batch_verify(file_path,schema_type="single")

    assert report["合格率（%）"]==100.0,"测试数据合格率不达标"

#=======================边界值测试用例==================================
@pytest.mark.parametrize("qa_length,expect_pass",[(2,True),(200,True),(201,False)])
def test_instruction_length_border(qa_length,expect_pass):
    """
    测试指令长度边界值（2字/200字/201字）
    :param qa_lenth:
    :param expect_pass:
    :return:
    """
    border_qa =[{
        "question":"a"*qa_length,"answer":"测试边界值回答"
    }]
    sft_data = build_single_by_tpl("python技术问答", TEST_PYTHON_QA)
    file_path = save_jsonl(sft_data, TEST_OUTPUT_FILE)
    report, _ = batch_verify(file_path, schema_type="single")
    #断言
    if expect_pass:
        assert report["合格率（%）"]==100.0,f"指令{qa_length}长度合格"
    else:
        assert report["合格率（%）"]<100.0,f"指令{qa_length}长度不合格"

@pytest.fixture(scope="session",autouse=True)
def clear_test_file():
    """
    自动化清理测试生成的文件
    :return:
    """
    yield
    test_files =[f for f in os.listdir("../data") if f.startswith("test_")]
    for f in test_files:
        os.remove(os.path.join("../data", f))
    print("测试文件已清理完成")


if __name__=="__main__":
    pytest.main(["-v","--tb=short"])