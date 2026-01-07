 
import os
import cv2
import io
import time
import uuid
import datetime
import json
import threading
from django.conf import settings
from azure.cognitiveservices.vision.computervision import ComputerVisionClient
from msrest.authentication import CognitiveServicesCredentials

# 全局进度追踪字典
PROGRESS_TRACKER = {}

  # === Configure your Azure information ===
# --- Azure 多个 Key 配置 (F0 频率限制保护) ---
# 如果你有多个 Key，可以在此处添加，程序会自动并行分配任务
# --- 支持多个 Azure Key 轮询或并行 ---
AZURE_CREDENTIALS = [
    {"endpoint": "https:// ", "key": " "},
    {"endpoint": "https:// /", "key": " "}, # 如果有多个Key，取消注释
    
]


def get_azure_client(index=0):
    """根据索引获取 Azure 客户端"""
    cred = AZURE_CREDENTIALS[index % len(AZURE_CREDENTIALS)]
    return ComputerVisionClient(cred["endpoint"], CognitiveServicesCredentials(cred["key"]))

class VideoInferenceService:
    @staticmethod
    def start_analysis(video_path, report_id, original_filename):
        """由 View 调用，启动异步分析流程"""
        target_count = 30 
        
        if report_id not in PROGRESS_TRACKER:
            PROGRESS_TRACKER[report_id] = {
                "id": report_id,
                "video_name": original_filename,
                "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "status": "extracting",
                "current": 0,
                "total": target_count
            }

        thread = threading.Thread(
            target=VideoInferenceService._run_pipeline, 
            args=(video_path, report_id, original_filename, target_count)
        )
        thread.start()

    @staticmethod
    def _run_pipeline(video_path, report_id, original_filename, target_count):
        """核心处理流水线：抽帧 -> 并发分析 -> 归档"""
        try:
            base_media_path = os.path.abspath(settings.MEDIA_ROOT)
            today_str = datetime.date.today().strftime("%Y%m%d")
            daily_dir = os.path.join(base_media_path, 'detected_frames', today_str, report_id)
            os.makedirs(daily_dir, exist_ok=True)

            # --- 阶段 1: 使用 UUID 抽帧 ---
            cap = cv2.VideoCapture(video_path)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            step = max(1, total_frames // target_count) 
            
            frame_paths = []
            frame_counter = 0
            extracted_count = 0
            
            while cap.isOpened() and extracted_count < target_count:
                ret, frame = cap.read()
                if not ret: break
                
                if frame_counter % step == 0:
                    # 修改处：生成 12 位短 UUID 作为文件名
                    fname = f"{uuid.uuid4().hex[:12]}.jpg"
                    fpath = os.path.join(daily_dir, fname)
                    cv2.imwrite(fpath, frame)
                    frame_paths.append(fpath)
                    extracted_count += 1
                frame_counter += 1
            cap.release()

            # --- 阶段 2: AI 分析 ---
            PROGRESS_TRACKER[report_id]["status"] = "analyzing"
            all_detections = []
            lock = threading.Lock()

            num_keys = len(AZURE_CREDENTIALS)
            chunks = [frame_paths[i::num_keys] for i in range(num_keys)]

            def worker(image_chunk, key_index):
                az_client = get_azure_client(key_index)
                for fpath in image_chunk:
                    with open(fpath, "rb") as stream:
                        try:
                            img = cv2.imread(fpath)
                            img_h, img_w = img.shape[:2]

                            result = az_client.detect_objects_in_stream(stream)
                            rel_path = os.path.relpath(fpath, base_media_path)
                            # 构建完整 URL
                            furl = f"http://127.0.0.1:8000{settings.MEDIA_URL}{rel_path}"

                            with lock:
                                if result.objects:
                                    for obj in result.objects:
                                        box = obj.rectangle
                                        all_detections.append({
                                            "object": obj.object_property,
                                            "confidence": float(obj.confidence),
                                            "image_url": furl,
                                            "x": box.x / img_w,
                                            "y": box.y / img_h,
                                            "w": box.w / img_w,
                                            "h": box.h / img_h
                                        })
                                PROGRESS_TRACKER[report_id]["current"] += 1
                            
                            time.sleep(3.2) # F0 限制保护
                        except Exception as e:
                            print(f"Azure API Error: {e}")

            threads = []
            for i in range(num_keys):
                t = threading.Thread(target=worker, args=(chunks[i], i))
                threads.append(t)
                t.start()

            for t in threads:
                t.join()

            # --- 阶段 3: 保存报告 ---
            report_data = {
                "id": report_id,
                "timestamp": PROGRESS_TRACKER[report_id]["timestamp"],
                "video_name": original_filename,
                "compute_power_used": f"{len(frame_paths)} Frames",
                "results": all_detections
            }
            
            reports_dir = os.path.join(base_media_path, 'reports_data')
            os.makedirs(reports_dir, exist_ok=True)
            report_path = os.path.join(reports_dir, f"{report_id}.json")
            
            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(report_data, f, ensure_ascii=False, indent=4)
                f.flush()
                os.fsync(f.fileno())

            time.sleep(0.5) 
            PROGRESS_TRACKER[report_id]["status"] = "completed"
            
            if os.path.exists(video_path):
                os.remove(video_path)
            
        except Exception as e:
            PROGRESS_TRACKER[report_id]["status"] = "failed"
            print(f"Service Error: {e}")