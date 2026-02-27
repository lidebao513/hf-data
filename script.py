# 这是一个示例 Python 脚本。
import os
import csv
# 按 Shift+F10 执行或将其替换为您的代码。
# 按 双击 Shift 在所有地方搜索类、文件、工具窗口、操作和设置。
def read_large_file(file_path, encoding="utf-8",chunk_size = 1024 * 8):
    """
     生成器函数：按块读取文件，逐行返回内容
    :param file_path:文件路径
    :param encoding: 文件编码
    :param chunk_size: 每次读取的字节块大小，默认8kb
    :return:
    """
    if not os.path.exists(file_path):
        raise  FileNotFoundError(f"文件不存在")
    with open(file_path,mode ='r',encoding=encoding) as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break #读取完毕，退出

            # 处理块内的行，拆分出完整的行
            lines = chunk.splitlines()
            print(type(chunk))
            for line in lines:
                if not line:
                    continue
                yield  line
def read_large_csv(file_path,delimiter=',',encoding="utf-8",chunk_size=1024*8):
    """

    :param file_path: 文件路径
    :param delimiter: 分隔符
    :param encoding: 文件编码
    :param chunk_size: 每次读取的字符块大小
    :return:  如果conten字段中带换行的数据有问题
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError("not fund file")

    with open(file_path,"r",encoding=encoding,newline="") as f:
        # 单独读取表头
        header_line = f.readline() #按行读取
        if not header_line:
            return
        #把读取到的表头字符串，用csv.reader解析成结构化的列表；参数要求传入一个可迭代的序列（如文件对象，列表）
        # next方法是解析后取出第一行
        headers = csv.reader([header_line.strip()],delimiter=delimiter).__next__()
        # reader = csv_file_path.reader(file_path,delimiter=delimiter)

        buffer =""
        while True:
            chunk= f.read(chunk_size)
            if not chunk:
                #处理最后一块剩余数据
                if buffer.strip():
                    for row in csv.reader([buffer.strip()],delimiter=delimiter):
                        if len(row)==len(headers):
                            yield dict(zip(headers,row))
                break


            buffer += chunk
            #按换行符拆分，处理完整的行
            lines = buffer.splitlines()
            #最后一行可能不完整，留到下一次处理
            buffer = lines.pop() if lines else ""

            for line in lines:
                line = line.strip()
                if not line:
                    continue
                row = csv.reader([line], delimiter=delimiter).__next__()
                # if len(row)==len(headers):
                yield dict(zip(headers,row))

# csv模块的阅读器会自动识别引号包裹的多行字段，不会被字段内的\n拆分，可以彻底解决一个字段内有多行内容的解析问题
def read_large_csv2(file_path,delimiter=',',encoding="utf-8",chunk_size=1024*8):
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"not found")

    with open(file_path,"r",encoding=encoding,newline="",buffering=chunk_size) as f:
        # 直接用reader 读取，原生支持多行的字段
        reader = csv.reader(f,delimiter=delimiter)
        try:
            headers = next(reader)    #获取表头
        except StopIteration:
            return

        for row in reader:
            #跳过空行
            if not row:
                continue
            if len(row)< len(headers):
                # 处理行数据跟表头不一致的情况
                # 使用空字符串补全行数据长度，使其与表头长度一致
                row +=[""] * (len(headers)-len(row))
            elif len(row) >  len(headers):
                row = row[:len(headers)]
            yield dict(zip(headers,row))


def print_hi(name):
    # 在下面的代码行中使用断点来调试脚本。
    print(f'Hi, {name}')  # 按 Ctrl+F8 切换断点。

import pytesseract as tess
from PIL import Image
def print_text():
    tess.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    img = Image.open('data/Screenshot_2025-12-30_104842.png')
    text = tess.image_to_string(img)
    print(text)


# 按装订区域中的绿色按钮以运行脚本。
if __name__ == '__main__':
    print_hi('PyCharm')
    print_text()

    csv_file_path = "data/csv_large_data.csv"
     #遍历生成器，逐行处理csv数据
    for row_num,row_dict in enumerate(read_large_csv(csv_file_path),start=1) :
        print(f"第 {row_num} 行数据：{row_dict}")

    # large_file_path="data/large_data.txt"
    # for line_num, line in enumerate(read_large_file(large_file_path),start=1):
    #     print(f"第 {line_num} 行: {line[:]}")

# 访问 https://www.jetbrains.com/help/pycharm/ 获取 PyCharm 帮助
