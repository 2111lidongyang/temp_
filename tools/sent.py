# encoding: utf-8
# @author: DayDreamer
# @file: sent.py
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
credentials = pika.PlainCredentials('guest', 'guest')
connection = pika.BlockingConnection(pika.ConnectionParameters('8.147.234.106', credentials=credentials))
channel = connection.channel()

# 创建一个队列
channel.queue_declare(queue='hello')

# 发送消息
channel.basic_publish(exchange='test',
                      routing_key='hello',
                      body='Hello, RabbitMQ!')

print(" [x] Sent 'Hello, RabbitMQ!'")

# 关闭连接
connection.close()