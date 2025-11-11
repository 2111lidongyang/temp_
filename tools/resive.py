# encoding: utf-8
# @author: DayDreamer
# @file: resive.py
# @time: 2024/6/9 17:30
# @desc: 
"""
Your time is limited,So don't waste it living in someone else's life.
And most important,
Have the courage to follow your heart and intuition.
They somehow already know,
What you truly want to become,Everything else is secondary。
"""
import pika

# 连接到 RabbitMQ 服务器
credentials = pika.PlainCredentials(username='root', password='team2111')  # 密码为team2111
connection = pika.BlockingConnection(
    pika.ConnectionParameters(host='8.147.234.106', credentials=credentials, port=5674))
channel = connection.channel()

# 创建一个队列
channel.queue_declare(queue='19534998874')

# 定义接收消息的回调函数
def callback(ch, method, properties, body):
    print(" [x] Received %r" % body)

# 监听队列并设置回调函数
channel.basic_consume(queue='hello',
                      on_message_callback=callback,
                      auto_ack=True)

print(' [*] Waiting for messages. To exit press CTRL+C')
channel.start_consuming()