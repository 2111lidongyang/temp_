import pika


def callback(ch, method, properties, body):
    print(f" [x] Received {body.decode('utf-8')}")


def receive_message(queue_name=None):
    """
    从指定队列接收消息
    :param queue_name: 要接收消息的队列名
    """
    if queue_name is None:
        return False

    try:
        # 创建RabbitMQ连接
        credentials = pika.PlainCredentials(username='root', password='team2111')  # 密码为team2111
        connection = pika.BlockingConnection(
            pika.ConnectionParameters(host='8.147.234.106', credentials=credentials, port=5674))
        channel = connection.channel()

        channel.queue_declare(queue=queue_name, durable=True)  # 确保队列存在
        channel.basic_consume(queue=queue_name, on_message_callback=callback, auto_ack=True)

        print(f" [*] Waiting for messages in {queue_name}. To exit press CTRL+C")
        channel.start_consuming()  # 开始接收消息
    except Exception as e:
        print(e, 'rabbitmq_tool.receive_message')

    # 开始接收指定队列的消息


receive_message(queue_name='19534998874')
