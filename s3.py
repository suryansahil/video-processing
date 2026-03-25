import boto3
import os
import tempfile
import threading
import queue
import cv2
import json
from dotenv import load_dotenv
load_dotenv()
s3 = boto3.client('s3')

AWS_BUCKET_NAME = os.getenv('AWS_BUCKET_NAME')
def list_s3_file(prefix):
    res=[]
    response = s3.list_objects_v2(Bucket=AWS_BUCKET_NAME,Prefix=prefix)
    for obj in response.get('Contents', []):
        res.append(obj['Key'])
    return res


#####Using external help to read the file##########
def download_video(key):
    tmp = tempfile.NamedTemporaryFile(delete=False)
    tmp_path = tmp.name
    tmp.close()
    s3.download_file(AWS_BUCKET_NAME, key, tmp_path)
    return tmp_path

def upload_video(file_path, s3_key):
    try:
        s3.upload_file(file_path, AWS_BUCKET_NAME, s3_key)
        print("Upload successful")
    except Exception as e:
        print("Upoload Failed")
