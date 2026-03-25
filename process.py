import tempfile
import queue
import cv2
import json
import os
import shutil
from queue import Queue
from threading import Thread
from concurrent.futures import ProcessPoolExecutor
from s3 import download_video,upload_video,list_s3_file
from anonymize import Anonymize
import datetime
from db import write_metadata,init_db
import warnings
warnings.filterwarnings("ignore", category=UserWarning)
import logging
from utils import is_video_file

BATCH_SIZE = int(os.getenv('BATCH_SIZE', 16))
QUEUE_SIZE = int(os.getenv('QUEUE_SIZE', 64))


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(processName)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler("pipeline.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)
####### Used external code to process video #####
# def process_video(input_path,model):
#     cap = cv2.VideoCapture(input_path)

#     fps = int(cap.get(cv2.CAP_PROP_FPS)) or 25
#     width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
#     height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

#     output_path = os.path.join(
#         tempfile.gettempdir(),
#         f"processed_{os.path.basename(input_path)}"
#     )

#     fourcc = cv2.VideoWriter_fourcc(*"mp4v")
#     out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

#     while True:
#         ret, frame = cap.read()
#         if not ret:
#             break

#         processed = model.infer_dummy(frame)
#         out.write(processed)

#     cap.release()
#     out.release()
#     cv2.destroyAllWindows()

#     return output_path
###############################################

def process_video_parallel(input_path,model,test=True):
    try:
        cap = cv2.VideoCapture(input_path)
        if not cap.isOpened():
            logger.error(f"Invalid video: {input_path}")
            return {
                "input_path": input_path,
                "status": "FAILED"
            }
        fps = cap.get(cv2.CAP_PROP_FPS)
        fps = int(fps) if fps and fps > 0 else 25
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0

        output_path = os.path.join(
            tempfile.gettempdir(),
            f"processed_{os.path.basename(input_path)}"
        )

        out = cv2.VideoWriter(
            output_path,
            cv2.VideoWriter_fourcc(*"mp4v"),
            fps,
            (width, height)
        )

        read_q = Queue(maxsize=QUEUE_SIZE)
        write_q = Queue(maxsize=QUEUE_SIZE)


        def reader():
            try:
                while True:
                    ret, frame = cap.read()
                    if not ret:
                        read_q.put(None)
                        break
                    read_q.put(frame)
            except Exception as e:
                logger.exception(f"Reader failed {e}")
                read_q.put(None)


        def processor():
            try:
                batch = []

                while True:
                    frame = read_q.get()

                    if frame is None:
                        if batch:
                            if test:
                                results = model.infer_dummy(batch)
                            else:
                                results = model.infer(batch)
                            for r in results:
                                write_q.put(r)
                        write_q.put(None)
                        break

                    batch.append(frame)

                    if len(batch) == BATCH_SIZE:
                        results = model.infer_dummy(batch)
                        for r in results:
                            write_q.put(r)
                        batch = []
            except Exception as e:
                logger.exception(f"Processor failed {e}")
                write_q.put(None)


        def writer():
            try:
                while True:
                    frame = write_q.get()
                    if frame is None:
                        break
                    out.write(frame)
            except Exception as e:
                logger.exception(f"Writer failed {e}")
                write_q.put(None)

        t1 = Thread(target=reader)
        t2 = Thread(target=processor)
        t3 = Thread(target=writer)

        t1.start(); t2.start(); t3.start()
        t1.join(); t2.join(); t3.join()

        
        return {
            "input_path": input_path,
            "output_path": output_path,
            "fps": fps,
            "width": width,
            "height": height,
            "frame_count":frame_count,
            "duration": frame_count / fps if fps else 0,
            "status": "SUCCESS"
        }
    except Exception as e:
        logger.exception(f"Failed processing {input_path}")
        return {
            "input_path": input_path,
            "status": "FAILED"
        }
    finally:
        if cap:
            cap.release()
        if 'out' in locals():
            out.release()
        
###############################################

def run_pipeline(input_key,model):
    logger.info(f"Processing {input_key}")
    start=datetime.datetime.now()
    video_path = download_video(input_key)
    try:
        # output_path = process_video(video_path,model)
        response = process_video_parallel(video_path,model)
        if response['status']=='SUCCESS':
            local_filename = f"processed_{os.path.basename(input_key)}"
            local_path = os.path.join('./', local_filename)

            # shutil.copy2(response['output_path'], local_path)
            # logger.info(f"Saved locally: {local_path}")
            output_key = input_key.replace('input','output')
            upload_video(response['output_path'], output_key)
            logger.info(f"Uploaded to S3: {output_key}")
            logger.info(f"Finished {input_key}")
            logger.info(f"time elapsed {datetime.datetime.now()-start}")
            response['output_path']=output_key
        response['input_path']=input_key
        write_metadata(response)
    except Exception as e:
        logger.exception(f"Failed processing {input_key}")
        
    finally:
        os.remove(video_path)

def worker(file):
    model = Anonymize()
    run_pipeline(file, model)

if __name__ == "__main__":
    files= list_s3_file("be-challenge")
    init_db()
    model = Anonymize()
    f=0
    end=0
    files = [
        f for f in files
        if not f.endswith("/") and is_video_file(f)
    ]
    # with ProcessPoolExecutor(max_workers=1) as executor:
    #     executor.map(worker, files)
    for file in files:
        logger.info(f"[{file}] Processing started")
        run_pipeline(file,model)
        if f==end:
            break
        f+=1
