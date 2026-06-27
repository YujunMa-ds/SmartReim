import pdfplumber
import pytesseract
from PIL import Image
import os

# 配置Tesseract OCR引擎路径
pytesseract.pytesseract.tesseract_cmd = r'D:\Tools\tessetact\Tesseract-OCR\tesseract.exe'


class Ltinerary(object):

   def __init__(self, sum, value_list, path, time, state, payment_path):
       self.sum = sum  # 实例属性
       self.value_list = value_list  # 实例属性
       self.path = path  # 实例属性
       self.time = time  # 实例属性
       self.state = state  # 实例属性
       self.payment_path = payment_path

class Invoice(object):

    def __init__(self, sum, path):
        self.sum = sum  # 实例属性
        self.path = path  # 实例属性

class Payment(object):

    def __init__(self, value, path, name, time):
        self.value = value  # 实例属性
        self.path = path  # 实例属性
        self.name = name  # 实例属性
        self.time = time  # 实例属性

def extract_text(pdf_path):
    with pdfplumber.open(pdf_path) as pdf:
        text = ""
        for page in pdf.pages:
            text += page.extract_text() + "\n"
    return text

def extract_ltinerary(pdf_path):
    text = extract_text(pdf_path)
    text = text.split("\n")
    value = list()
    sum = ""
    time = ""
    for item in text:
        if "合计" in item:
            sum = item
            sum = (sum.split("合计")[1]).split("元")[0]
            sum = sum.replace(".", "")
        elif "元" in item:
            val = (item.split(" ")[-1]).replace("元", "").replace(".", "")
            value.append(val)
            t = item.split(" ")
            for i in t:
                if "-" in i:
                    time = i
                    time = ''.join(filter(str.isdigit, time))
                elif ":" in i:
                    time = time + i
                    time = ''.join(filter(str.isdigit, time))
    lti = Ltinerary(sum, value, pdf_path, time, "mismatch", "no_path")
    return lti

def extract_payvalue(image):
    try:
        img = Image.open(image)
        img = img.crop((int(img.size[0] / 3), 0, int(2 * img.size[0] / 3), int(img.size[1] / 2)))
        text = pytesseract.image_to_string(img, lang='chi_sim')
        text = text.split("成")[0]
        text = text.replace(" ", "")
        text = text.split('\n')

        for item in reversed(text):
            value = "error"
            if '.' in item:
                value = item
                value = value.replace(".", "")
                value = value.replace("-", "")
                break
        return value
    except Exception as e:
        print(f"提取支付金额失败: {image} - {str(e)}")
        return "error"

def extract_paytime(image):
    try:
        img = Image.open(image)
        img = img.crop((0, int(img.size[1] / 3), int(img.size[0]*0.67), int(2 * img.size[1] / 3)))
        text = pytesseract.image_to_string(img, lang='chi_sim')
        text = text.replace(" ", "")
        text = text.split('\n')

        for item in text:
            value = "error"
            if '-' in item:
                if ':' in item:
                    value = item
                    value = ''.join(filter(str.isdigit, value))
                    value = value[:-2]
                    break
        return value
    except Exception as e:
        print(f"提取支付时间失败: {image} - {str(e)}")
        return "error"
