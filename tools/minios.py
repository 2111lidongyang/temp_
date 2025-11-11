# encoding: utf-8
# @author: DayDreamer
# @file: minios.py
# @time: 2024/6/4 21:29
# @desc: 
"""
Your time is limited,So don't waste it living in someone else's life.
And most important,
Have the courage to follow your heart and intuition.
They somehow already know,
What you truly want to become,Everything else is secondary。
"""
# 从minio库中导入Minio客户端类
import logging
import re
from datetime import timedelta, datetime

from minio import Minio
from minio.commonconfig import GOVERNANCE
from minio.retention import Retention


class MinioCommand:
    def __init__(self, ip: str, api_port: str, access_key: str, secret_key: str, secure=False):
        self.ip = ip
        self.api_port = api_port
        self.__access_key = access_key
        self.__secret_key = secret_key
        self.client = Minio(
            endpoint=self.ip + ':' + self.api_port,
            access_key=self.__access_key,
            secret_key=self.__secret_key,
            secure=secure
        )

    def CreateBucket(self, BucketName: str) -> bool:
        """
        创建存储桶
        @Author: ChuanCheng Shi
        :param BucketName: 桶名字
        :return: bool
        """
        try:
            self.client.make_bucket(BucketName, location="us-east-1")
            return True
        except BaseException as e:
            logging.debug(str(e))
            return False

    def DelBucket(self, BucketName: str) -> bool:
        """
        删除存储桶
        @Author: ChuanCheng Shi
        :param BucketName: 桶名字
        :return: bool
        """
        try:
            self.client.remove_bucket(BucketName)
            return True
        except BaseException as e:
            print(e)
            logging.debug(str(e))
            return False

    def DelObject(self, BucketName: str, ObjectName: str) -> bool:
        """
        删除存储桶中的文件
        @Author: Daydreamer
        :param BucketName: 桶名字
        :param ObjectName: 文件名
        :return: bool
        """
        try:
            self.client.remove_object(BucketName, ObjectName)
            return True
        except BaseException as e:
            print('minio中的{}文件删除失败，请重新尝试！！！'.format(ObjectName))
            logging.debug(str(e))
            return False

    def GetObjectListFromBucket(self, BucketName: str) -> list:
        """
        获取桶内数据信息
        @Author: ChuanCheng Shi
        :param BucketName: 桶名称
        :return:
        """
        if self.client.bucket_exists(BucketName):
            objects = self.client.list_objects(BucketName)
            obj_list = [obj.object_name for obj in objects]
            return obj_list
        else:
            logging.warning(msg="Maybe your Bucket is Empty")
            return []

    def DownloadObjectFromBucket(self, ObjectName: str, BucketName: str, SavePath: str) -> bool:
        """
        下载文件到本地, 函数会优先检查桶内是否存在该文件，在进行下载，后续需要更新文件路径检测机制
        :param ObjectName: 文件名
        :param BucketName: 桶名称
        :param SavePath: 保存路径
        :return: bool
        """
        # TODO 添加保存地址判断
        if ObjectName in self.GetObjectListFromBucket(BucketName):
            self.client.fget_object(BucketName, ObjectName, SavePath)
            return True
        else:
            return False

    def GetObjectLink(self, ObjectName: str, BucketName: str) -> str:
        """
        获取一个存储对象的链接
        :param ObjectName: 文件名
        :param BucketName: 桶名称
        :return: 链接
        """
        if ObjectName in self.GetObjectListFromBucket(BucketName):
            return "http://" + self.ip + ":" + self.api_port + "/" + BucketName + "/" + ObjectName
        else:
            return "No Link"

    def GetObjectSize(self, ObjectName: str, BucketName: str) -> str:
        """
        获取一个存储对象的大小
        :param ObjectName: 文件名
        :param BucketName: 桶名称
        :return: 文件大小(字节)
        """
        if ObjectName in self.GetObjectListFromBucket(BucketName):
            ObjectSize = self.client.stat_object(BucketName, ObjectName)
            return ObjectSize.size
        else:
            return 'not exist Object'

    def UploadObject(self, ObjectName: str, BucketName: str, ObjectPath: str, content_type: str = None,
                     set_retention: bool = False) -> bool:
        """
        # 上传文件到minio
        :param ObjectName:
        :param BucketName:
        :param ObjectPath:
        :return:
        """
        try:
            if set_retention:  # 是否设置过期时间
                date = datetime.utcnow().replace(
                    hour=0, minute=0, second=0, microsecond=0,
                ) + timedelta(days=3)
                retention_policy = Retention(GOVERNANCE, date)
                self.client.fput_object(BucketName, ObjectName, ObjectPath, content_type, retention=retention_policy)
            else:
                self.client.fput_object(BucketName, ObjectName, ObjectPath, content_type)
            logging.debug("Upload Success!")
            return True
        except BaseException as e:
            logging.warning(str(e))
            return False

# if __name__ == '__main__':
#     m = MinioCommand(ip="43.143.229.40", api_port="9000", access_key="GFRTW6X53IYFASR3FN2Q",
#                      secret_key="NE1+SErpSxo+hABqdhPEwIlkEMz22x02t22y+8XF")
#
# if __name__ == '__main__': minio_client = MinioCommand(ip='192.168.1.100', api_port='9000',
# access_key='minioadmin', secret_key='minioadmin', secure=False) # minio_client.CreateBucket('test') #
# minio_client.DelBucket('test') minio_client.UploadObject('test.txt', 'test', 'D:\\test.txt', 'text/plain')
