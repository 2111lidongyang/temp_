# encoding: utf-8
# @author: DayDreamer
# @file: rabbitmq_tool.py
# @time: 2024/6/9 15:36
# @desc: 
"""
Your time is limited,So don't waste it living in someone else's life.
And most important,
Have the courage to follow your heart and intuition.
They somehow already know,
What you truly want to become,Everything else is secondary。
"""

import pika


def sent_message(message, queue_name=None):
    """
    发送消息到队列,APP通知参会人员
    :param message: 通知的消息
    :param queue_name: 通知的队列名（用户的手机号）
    :return: 是否发送成功
    """
    try:
        if queue_name is None:
            return False
        # 创建RabbitMQ连接，有密码的情况需要设置用户名和密码
        credentials = pika.PlainCredentials(username='root', password='team2111')  # 密码为team2111
        connection = pika.BlockingConnection(pika.ConnectionParameters(host='8.147.234.106', credentials=credentials, port=5674))
        channel = connection.channel()
        channel.queue_declare(queue=queue_name, durable=True)  # 声明队列, 队列就是用户的手机号
        channel.basic_publish(exchange='', routing_key=queue_name, body=message.encode('utf-8'))
        print(" [x] Sent 'Hello World!'")
        connection.close()
        return True
    except Exception as e:
        print(e, 'rabbitmq_tool.sent_message')

#
# sent_message(message='您有一场会议即将开始，请提前做好准备。', queue_name='19534998874')