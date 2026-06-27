import extract as ex
import os
from PyPDF2 import PdfMerger
from docx import Document
from docx.shared import Inches
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.enum.text import WD_BREAK
import shutil

def process_invoices(invoice_folder):
    invoice_list = []
    invoice_files = os.listdir(invoice_folder)

    for invoice_file in invoice_files:
        invoice_path = os.path.join(invoice_folder, invoice_file)
        text = ex.extract_text(invoice_path)
        text = text.split("小写")[1]
        text = text.split("\n")[0]
        text = text.replace(" ", "")
        text = text.split("¥")[1]
        text = text.replace(".", "")

        invoice_list.append(ex.Invoice(text, invoice_path))

    return invoice_list

def merge_pdfs(file_list, output_name):
    merger = PdfMerger()
    for file_path in file_list:
        merger.append(file_path)
    merger.write(output_name)
    merger.close()

def process_ltineraries(ltinerary_folder):
    ltinerary_list = []
    ltinerary_files = os.listdir(ltinerary_folder)

    for ltinerary_file in ltinerary_files:
        ltinerary_path = os.path.join(ltinerary_folder, ltinerary_file)
        ltinerary_list.append(ex.extract_ltinerary(ltinerary_path))

    return ltinerary_list

def match_invoice_ltinerary(invoice_list, ltinerary_list):
    matched_ltineraries = []

    for invoice in invoice_list:
        matched = False
        for ltinerary in ltinerary_list:
            if ltinerary.sum == invoice.sum:
                matched_ltineraries.append(ltinerary.path)
                matched = True
                break
        if not matched:
            print(f"未匹配的发票: {invoice.path} (索引: {invoice_list.index(invoice)})")

    return matched_ltineraries

def create_signal_ltinerary_list(ltinerary_list):
    signal_ltinerary_list = []

    for ltinerary in ltinerary_list:
        for item in ltinerary.value_list:
            signal_ltinerary_list.append(ex.Ltinerary(
                ltinerary.sum, item, ltinerary.path, ltinerary.time,
                ltinerary.state, ltinerary.payment_path
            ))

    return signal_ltinerary_list

def process_payments(payment_folder):
    payment_list = []
    payment_files = os.listdir(payment_folder)

    for payment_file in payment_files:
        payment_path = os.path.join(payment_folder, payment_file)
        payment_list.append(ex.Payment(
            ex.extract_payvalue(payment_path),
            payment_path,
            payment_file,
            0
        ))

    return payment_list

def handle_error_payments(payment_list):
    error_payments = []
    valid_payments = []

    for payment in payment_list:
        if payment.value == "error":
            error_payments.append(payment)
        else:
            valid_payments.append(payment)

    if error_payments:
        error_dir = "./result/error"
        if not os.path.exists(error_dir):
            os.makedirs(error_dir)

        for payment in error_payments:
            shutil.copy(payment.path, os.path.join(error_dir, payment.name))

    return valid_payments

def match_payments_by_amount(signal_ltinerary_list, payment_list):
    for ltinerary in signal_ltinerary_list:
        for payment in payment_list:
            if ltinerary.value_list == payment.value:
                ltinerary.state = "match"
                ltinerary.payment_path = payment.path
                payment_list.remove(payment)
                break

def match_payments_by_time(signal_ltinerary_list, payment_list):
    for payment in payment_list:
        payment.time = ex.extract_paytime(payment.path)

    for ltinerary in signal_ltinerary_list:
        if ltinerary.state == "mismatch" and ltinerary.time != "":
            for payment in payment_list:
                try:
                    time_diff = abs(int(payment.time) - int(ltinerary.time))
                    if time_diff < 20000:
                        value_diff = abs(int(payment.value) - int(ltinerary.value_list))
                        if value_diff < 500:
                            ltinerary.state = "match"
                            ltinerary.payment_path = payment.path
                            payment_list.remove(payment)
                            break
                except (ValueError, TypeError):
                    continue

def handle_mismatch_payments(payment_list):
    if payment_list:
        mismatch_dir = "./result/mismatch"
        if not os.path.exists(mismatch_dir):
            os.makedirs(mismatch_dir)

        for payment in payment_list:
            shutil.copy(payment.path, os.path.join(mismatch_dir, payment.name))

def create_payment_report(signal_ltinerary_list, output_name):
    doc = Document()
    doc.sections[0].left_margin = 1 * 360000
    doc.sections[0].right_margin = 1 * 360000
    doc.sections[0].top_margin = 1 * 360000
    doc.sections[0].bottom_margin = 1 * 360000

    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    run = paragraph.add_run("")

    for ltinerary in signal_ltinerary_list:
        if ltinerary.state == "match":
            run.add_picture(ltinerary.payment_path, height=Inches(8.9))
        else:
            run.add_break(WD_BREAK.PAGE)
            run.add_text(f"{ltinerary.path}\t{ltinerary.value_list}")
            run.add_break(WD_BREAK.PAGE)

    doc.save(output_name)

def main():
    # 文件夹路径
    invoice_folder = "./invoice"
    ltinerary_folder = "./ltinerary"
    payment_folder = "./payment"

    # 处理发票
    invoice_list = process_invoices(invoice_folder)
    invoice_paths = [invoice.path for invoice in invoice_list]
    merge_pdfs(invoice_paths, "发票.pdf")

    # 处理行程单
    ltinerary_list = process_ltineraries(ltinerary_folder)
    matched_ltinerary_paths = match_invoice_ltinerary(invoice_list, ltinerary_list)
    merge_pdfs(matched_ltinerary_paths, "行程单.pdf")

    # 创建信号行程单列表
    signal_ltinerary_list = create_signal_ltinerary_list(ltinerary_list)

    # 处理支付凭证
    payment_list = process_payments(payment_folder)
    payment_list = handle_error_payments(payment_list)

    # 按金额匹配支付凭证
    match_payments_by_amount(signal_ltinerary_list, payment_list)

    # 按时间匹配支付凭证
    match_payments_by_time(signal_ltinerary_list, payment_list)

    # 处理不匹配的支付凭证
    handle_mismatch_payments(payment_list)

    # 创建付款记录报告
    create_payment_report(signal_ltinerary_list, "付款记录.docx")

if __name__ == "__main__":
    main()
# for images in payment_images_list:
#     print(images)
# for images in payment_images_list:
#     if "m" not in images:
#         run.add_picture(images, height=Inches(8.9))
#     else:
#         run.add_break(WD_BREAK.PAGE)
#         run.add_text(images)
#         run.add_break(WD_BREAK.PAGE)

# for ltinerary in signal_ltinerary_list:
#     state = 0
#     for payment in payment_list:
#         if ltinerary.value_list == payment.value:
#             run.add_picture(payment.path, height=Inches(8.9))
#             payment_list.remove(payment)
#             signal_ltinerary_list.remove(ltinerary)
#             state = 1
#             break
#     if state == 0:
#         run.add_break(WD_BREAK.PAGE)
#         run.add_text(ltinerary.path + "\t" + str(signal_ltinerary_list.index(ltinerary)) + "\t"
#                      + str(signal_ltinerary_list.index(ltinerary)))
#         run.add_break(WD_BREAK.PAGE)
#


# for payment in payment_list:
#     payment.time = ex.extract_paytime(payment.path)
#     print(payment.time)
#
# for ltinerary in signal_ltinerary_list:
#     state = 0
#     for payment in payment_list:
#         if abs(int(payment.time) - int(ltinerary.time)) < 10000:
#
#     # print(ltinerary.time)
#     # for payment in payment_list:
#
#
# for payment in payment_list:
#     if not os.path.exists("./result/mismatch"):  # 判断是否存在文件夹如果不存在则创建为文件夹
#         os.makedirs("./result/mismatch")
#     shutil.copy(payment.path, "./result/mismatch/" + payment.name)
