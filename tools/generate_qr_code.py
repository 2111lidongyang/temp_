# encoding: utf-8
# @author: DayDreamer
# @file: generate_qr_code.py
# @time: 2024/9/16 21:57
# @desc: 
"""
Your time is limited,So don't waste it living in someone else's life.
And most important,
Have the courage to follow your heart and intuition.
They somehow already know,
What you truly want to become,Everything else is secondary。
"""
import qrcode


def create_qr_code(token):
    """生成二维码并保存为文件"""
    try:
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(token)
        qr.make(fit=True)
        print('44444444444')
        img = qr.make_image(fill_color="black", back_color="white")
        img.save("qrcode.png")
        print('55555555555555')
        return True
    except Exception as e:
        print(e)
        return False
