import base64
import smtplib
import time
from email.mime.text import MIMEText


def send_QQ_email_plain(receiver_email, receiver_name, mtime, address, content, master, title, user_phone, am_or_pm):
    """
    param: receiver_email: 接收方的邮箱账号，不一定是QQ邮箱
    param: receiver_name: 发送方的昵称
    param: mtime: 会议时间
    param: address: 会议地点
    param: content: 会议内容、议题等
    param: master: 主持人
    param: title: 标题
    param: user_phone: 会议主持人的手机号
    param: am_or_pm: 上午还是下午
    :return:
    :return:
    """
    sender = user = '2192329581@qq.com'  # 发送方的邮箱账号
    passwd = 'teqqodbfkucrdiij'  # 授权码

    receiver = str(receiver_email)  # 接收方的邮箱账号，不一定是QQ邮箱
    now = time.strftime('%Y-%m-%d', time.localtime(time.time()))
    print(f"当前时间：{now}")
    if am_or_pm == '0':
        # 9点的会议
        now_time = now + "09:00:00"
    else:
        now_time = now + "13:00:00"
    meet_code_name = str(address) + "_" + str(now_time) + ".png"

    codeurl = 'http://43.143.229.40:9000/taijiavatar/' + meet_code_name

    # 纯文本内容
    msg = MIMEText(f'会议通知：您有一场会议待参加。\n会议时间：{mtime}\n会议地点：{address}\n会议标题：{title}\n会议内容：{content}\n主持人：{master}\n'
                   f'会议主持人手机号：{user_phone}\n\n请持该会议邀请码：{codeurl}，准时参加会议(会议开始前30分钟有效)。\n\n此为系统自动发送的邮件，请勿回复。', 'plain', 'utf-8')

    # From 的内容是有要求的，前面的abc为自己定义的 nickname，如果是ASCII格式，则可以直接写
    msg['From'] = f'=?UTF-8?B?{base64.b64encode("智能会议室".encode()).decode()}?= <2192329581@qq.com>'
    msg['To'] = receiver
    msg['Subject'] = '尊敬的{}，您好！您有一场会议待参加，请及时安排。'.format(receiver_name)  # 点开详情后的标题
    msg['Date'] = time.strftime('%a, %d %b %Y %H:%M:%S %z')  # 邮件发送时间

    try:
        # 建立 SMTP 、SSL 的连接，连接发送方的邮箱服务器
        smtp = smtplib.SMTP_SSL('smtp.qq.com', 465)

        # 登录发送方的邮箱账号
        smtp.login(user, passwd)

        # 发送邮件 发送方，接收方，发送的内容
        smtp.sendmail(sender, receiver, msg.as_string())

        print('邮件发送成功')

        smtp.quit()
    except Exception as e:
        print(e)
        print('发送邮件失败')


def send_email_back(receiver_email, receiver_name, mtime, address):
    """
    param: receiver_email: 接收方的邮箱账号，不一定是QQ邮箱
    param: receiver_name: 发送方的昵称
    param: mtime: 会议时间
    param: address: 会议地点
    param: content: 会议内容、议题等
    param: master: 主持人
    param: title: 标题
    param: user_phone: 会议主持人的手机号
    :return:
    :return:
    """
    sender = user = '2192329581@qq.com'  # 发送方的邮箱账号
    passwd = 'teqqodbfkucrdiij'  # 授权码

    receiver = str(receiver_email)  # 接收方的邮箱账号，不一定是QQ邮箱

    # 纯文本内容
    msg = MIMEText(f'会议通知：您有一场会议被取消。\n会议时间：{mtime}\n会议地点：{address}\n\n此为系统自动发送的邮件，请勿回复。', 'plain', 'utf-8')

    # From 的内容是有要求的，前面的abc为自己定义的 nickname，如果是ASCII格式，则可以直接写
    msg['From'] = f'=?UTF-8?B?{base64.b64encode("智能会议室".encode()).decode()}?= <2192329581@qq.com>'
    msg['To'] = receiver
    msg['Subject'] = '尊敬的{}，您好！您有一场会议被取消，请及时安排。'.format(receiver_name)  # 点开详情后的标题
    msg['Date'] = time.strftime('%a, %d %b %Y %H:%M:%S %z')  # 邮件发送时间

    try:
        # 建立 SMTP 、SSL 的连接，连接发送方的邮箱服务器
        smtp = smtplib.SMTP_SSL('smtp.qq.com', 465)

        # 登录发送方的邮箱账号
        smtp.login(user, passwd)

        # 发送邮件 发送方，接收方，发送的内容
        smtp.sendmail(sender, receiver, msg.as_string())

        print('邮件发送成功')

        smtp.quit()
    except Exception as e:
        print(e)
        print('发送邮件失败')


def send_email_forgetpassword(receiver_email, receiver_name, code):
    """
    param: receiver_email: 接收方的邮箱账号，不一定是QQ邮箱
    param: receiver_name: 发送方的昵称
    param: code: 验证码
    :return:
    :return:
    """
    sender = user = '2192329581@qq.com'  # 发送方的邮箱账号
    passwd = 'teqqodbfkucrdiij'  # 授权码

    receiver = str(receiver_email)  # 接收方的邮箱账号，不一定是QQ邮箱

    # 纯文本内容
    msg = MIMEText(f'尊敬的{receiver_name}，您好！\n\n您的验证码为：{code}\n\n请妥善保管您的验证码，以防泄露。\n\n此为系统自动发送的邮件，请勿回复。', 'plain', 'utf-8')

    # From 的内容是有要求的，前面的abc为自己定义的 nickname，如果是ASCII格式，则可以直接写
    msg['From'] = f'=?UTF-8?B?{base64.b64encode("智能会议室".encode()).decode()}?= <2192329581@qq.com>'
    msg['To'] = receiver
    msg['Subject'] = '智能会议室密码重置验证码'  # 点开详情后的标题
    msg['Date'] = time.strftime('%a, %d %b %Y %H:%M:%S %z')  # 邮件发送时间

    try:
        # 建立 SMTP 、SSL 的连接，连接发送方的邮箱服务器
        smtp = smtplib.SMTP_SSL('smtp.qq.com', 465)

        # 登录发送方的邮箱账号
        smtp.login(user, passwd)

        # 发送邮件 发送方，接收方，发送的内容
        smtp.sendmail(sender, receiver, msg.as_string())

        print('邮件发送成功')

        smtp.quit()
    except Exception as e:
        print(e)
        print('发送邮件失败')