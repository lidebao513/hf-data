#sft数据构造器，支持规则化造数（模板替换）+LLM辅助造数（QWEN/CHATGPT）
#1. 支持excel模板批量造数，规则化模板造数，LLM辅助造数，输出标准jsonl格式，直接填充场景即可使用
import json

from openai import OpenAI
import os
import pandas as pd
from pyexpat.errors import messages

#输出目录
OUTPUT_DIR="DATA"
EXCEL_TPL_DIR="excel_tpl"
LLM_USE_API = True #True:调用openai类的api，fasle：调用本地
#LLM辅助造数配置
LLM_CLIENT= OpenAI(api_key=os.environ.get('DEEPSEEK_API_KEY'),
                   base_url="https://api.deepseek.com/v1")
LLM_MODEL = "deepseek-chat"
#纯文本单轮数据模板
SINGLE_TEMPLATES ={
    "python技术问答":{"instruction":"请回答以下python技术问题：{question}","input":"","output":"{answer}"},
    "文本总结": {"instruction": "请总结以下内容，核心要点不超过100字：", "input": "{content}", "output": "{summary}"},
    "指令改写": {"instruction": "请将以下指令改写为清晰无歧义的表述：｛origin｝", "input": "", "output": "{rewrite}"},
    "代码解释": {"instruction": "请解释以下python代码的功能和执行逻辑：", "input": "｛code｝", "output": "{answer}"}
}
#多轮对话(python智能客服场景)
MULTI_TPL=[{"role":"user","content":"{q1}"},
            {"role":"assistant","content":"{a1}"},
            {"role":"user","content":"{q2}"},
            {"role": "assistant", "content": "{a2}"}
           ]

#初始化目录
os.makedirs(OUTPUT_DIR,exist_ok=True)
os.makedirs(EXCEL_TPL_DIR,exist_ok=True)
os.makedirs("images",exist_ok=True)

def save_jsonl(data_list,file_name):
    """
    保存为SFT标准数据格式
    :param data_list: SFT数据列表
    :param file_name: 输出文件名
    :return: 输出文件路径
    """
    file_path= os.path.join(OUTPUT_DIR,file_name)
    with open(file_path,"w",encoding="utf-8") as f:
        for data in data_list:
            json.dump(data,f,ensure_ascii=False)
            f.write("\n")
    print(f"数据保存成功：{file_path},共{len(data_list)}条数据")
    return file_path


def build_single_by_tpl(tpl_type,data_list):
    """
    规则化造数：单轮数据模板替换
    :param tpl_type: 模板类型
    :param data_list: 填充数据
    :return: 单轮sft数据列表
    """

    tpl = SINGLE_TEMPLATES[tpl_type]
    sft_data =[]
    for data in data_list:
        item ={
            "instruction":tpl["instruction"].format(**data),
            "input":tpl["input"].format(**data) if tpl["input"] else "",
            "output":tpl["output"].format(**data)
        }
        sft_data.append(item)
    return sft_data

def build_multi_by_ptl(qa_pairs_list):
    """
    规则化造数：多轮对话模板替换
    :param qa_pairs_list: 多轮问答列表
    :return: 多轮SFT数据列表
    """
    sft_data =[]
    for qa in qa_pairs_list:
        conv =[
            {"role": MULTI_TPL[0]["role"],"content":qa["q1"]},
            {"role": MULTI_TPL[1]["role"], "content": qa["a1"]},
            {"role": MULTI_TPL[2]["role"], "content": qa["q2"]},
            {"role": MULTI_TPL[3]["role"], "content": qa["a2"]}
        ]
        sft_data.append({"conversation":conv})
    return sft_data
def build_multi_modal(image_paths,descs,instructions,outputs):
    """
    规则化造数：多模态图文数据
    :param image_paths: 图像路径列表
    :param descs: 图像描述列表
    :param instructions: 指令列表
    :param outputs: 输出答案列表
    :return: 多模态SFT数据列表
    """
    sft_data =[]
    for img,des,ins,out in zip(image_paths,descs,instructions,outputs):
        sft_data.append({
            "instruction":ins,
            "image":img,
            "image_desc":des,
            "output":out
        })
    return sft_data


def build_from_excel(excel_file,tpl_type,output_name):
    """
    excel 模板批量造数
    :param excel_file: excel模板路径（需要与模板字段匹配）
    :param tpl_type: 单轮模板类型
    :param output_name: 输出jsonl文件名
    :return: 输出文件路径
    """
    if not os.path.exists(os.path.join(EXCEL_TPL_DIR,excel_file)):
        raise FileNotFoundError(f"文件不存在：{excel_file}")

    df = pd.read_excel(os.path.join(EXCEL_TPL_DIR,excel_file))
    data_list =df.to_dict("records")
    sft_data = build_single_by_tpl(tpl_type,data_list)
    return save_jsonl(sft_data,output_name)

def llm_assist_build(prompt,num=50,sft_type="single"):
    """
    LLM辅助造数：调用api、本地模型生成，需人工校验
    :param prompt: 造数提示词
    :param num: 生成数据
    :param sft_type: 数据类型
    :return: LLM生成的SFT数据列表
    """
    system_prompt=(f"你是专业的SFT数据标注工程师，生成数据{num}条的{sft_type}类型的数据,仅输出json列表，无多余解释，严格遵循格式规范，"
                   f"内容准确且无敏感信息。")
    messages =[
        {"role":"system","content":system_prompt} ,
        {"role":"user","content":prompt}
    ]
   #api调用模型
    if LLM_USE_API:
        response = LLM_CLIENT.chat.completions.create(
            model=LLM_MODEL,
            messages= messages,
            temperature=0.7,
            max_tokens=4096
        )
        try:

            if response:
                text_data = response.choices[0].message.content
                json_data=text_data.replace('```json', '').replace('```', '').strip()
                sft_data = json.loads(json_data)
                print(f"LLM生成成功，共 {len(sft_data)} 条，需要人工校验后使用")
                return sft_data
        except:
            raise  Exception("LLM输出非标准json，需调整造数指令！")
    else:
        from transformers import AutoTokenizer,AutoModelForCausalLM
        tokenizer = AutoTokenizer.from_pretrained("QWen/QWen-7B-Chat")
        model = AutoModelForCausalLM.from_pretrained("QWen/QWen-7B-Chat").to("cuda")
        inputs = tokenizer.apply_chat_template(messages,return_tensors="pt").to("cuda")
        outputs = model.generate(inputs,max_new_tokens=4096,temperature=0.7)
        res = tokenizer.decode(outputs[0],skip_special_tokens=True)
        try:
            sft_data = json.loads(res.split("assistant")[-1].strip())
            print(f"LLM生成成功，共 {len(sft_data)} 条，需要人工校验后使用")
            return sft_data
        except:
            raise  Exception("本地LLM输出非标准json，需调整造数指令！")




if __name__=="__main__":
    #1.从excel中读取问答指令数据
    # build_from_excel("python_qa.xlsx","python技术问答","sft_excel_single.jsonl")

    #2.规则化模板造数-生成50条数据

    # python_qa=[{
    #     "question":"python中列表和元组的区别是什么","answer":"列表是可变类型，支持增删改查；元组是不可变类型，仅支持查询"},
    #     {"question": "python中如何处理异常",
    #     "answer": "使用try-except-finally结构，try包裹报错代码，except捕获异常，finally无论是否报错都会执行"}]
    # python_qa_50 = python_qa * 25
    # single_data = build_single_by_tpl("python技术问答",python_qa_50)
    # save_jsonl(single_data,"sft_python_single_50.jsonl")

    #3.规则化模板造数-生成20条python客服多轮对话数据
    # python_multi_qa=[
    #     {"q1":"python中怎么安装第三方包，用什么命令","a1":"使用pip install 库名，国内加载镜像 -i 镜像地址",
    #     "q2":"pip报错找不到模块","a2":"用python -m pip install 库名，或者检查python的环境变量配置"}
    # ]
    #
    # python_multi_20 = python_multi_qa * 10
    # multi_data = build_multi_by_ptl(python_multi_20)
    # save_jsonl(multi_data,"sft_python_multi_20.jsonl")

    # img_paths =["images/图片_2026-01-19-351.png","images/图片_2026-01-19-352.png"]
    # instructions=["根据以上图片描述图片信息","修改图片，添加灰色背景"]
    # outputs=["图片包含一个人形大脑，周边是很繁杂的事情，显得整个画面很烦躁","我还没有这个功能需要学习哦"]
    # multi_modal_data=build_multi_modal(img_paths,["picture1","picture2"],instructions,outputs)
    # save_jsonl(multi_modal_data,"sft_multi_model.jsonl")

    #4.使用大模型辅助造数-生成10条python文本总结SFT数据（需人工校验）
    llm_data = llm_assist_build("生成10条python技术文本总结SFT数据，按instruction-input-output格式，input为文档片段，"
                                "output为100字以内",num=10)

    save_jsonl(llm_data,"sft_python_10_llm.jsonl")
