import time
import random
import string
import uuid

from itsdangerous import TimestampSigner, SignatureExpired, BadSignature

# 创建一个签名器
secret_key = "team2111.."  # 确保使用一个随机且复杂的密钥
signer = TimestampSigner(secret_key)


def generate_uuid():
    """
    生成一个随机的 uuid
    :return:
    """
    timestamp = int(time.time())
    random_num = random.randint(1000, 9999)
    letters = ''.join(random.choices(string.ascii_letters, k=5))
    uuid = f"{timestamp}{random_num}{letters}"
    return uuid


def generate_token(phone_number, expiration=60 * 60 * 24 * 15):
    # 生成签名的 token，其中 phone_number 是要签名的数据
    token = signer.sign(phone_number)
    return token


def generate_token_by_session_uuid(session_uuid, expiration=60 * 60 * 3):
    # 生成签名的 token，其中 phone_number 是要签名的数据
    # 设置 token 的有效期为 3 小时(所有的会议都是 3 小时）
    token = signer.sign(session_uuid)
    return token


# 模拟的 token 验证函数
def verify_token(token, expiration=60 * 60 * 24 * 15):
    try:
        # 验证 token 并返回数据
        phone_number = signer.unsign(token, max_age=expiration)
        return phone_number
    except SignatureExpired:
        print("Token has expired.")
    except BadSignature:
        print("Invalid token.")
    return None


def generate_verification_code():
    """
    生成一个随机的验证码
    :return:
    """
    return uuid.uuid4().hex[:6]
