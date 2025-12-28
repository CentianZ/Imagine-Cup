 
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

# --- Azure 多个 Key 配置 (F0 频率限制保护) ---
# 如果你有多个 Key，可以在此处添加，程序会自动并行分配任务
# --- 支持多个 Azure Key 轮询或并行 ---
 


def get_azure_client(index=0):
    """根据索引获取 Azure 客户端"""
    cred = AZURE_CREDENTIALS[index % len(AZURE_CREDENTIALS)]
    return ComputerVisionClient(cred["endpoint"], CognitiveServicesCredentials(cred["key"]))

class VideoInferenceService:
    @staticmethod
    def start_analysis(video_path, report_id, original_filename):
        """由 View 调用，启动异步分析流程"""
        # 默认处理 30 帧，确保覆盖全视频
        target_count = 30 
        
        # 已经在 View 中初始化了 PROGRESS_TRACKER，此处确保数据同步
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
            # 为每个报告创建独立的图片文件夹
            daily_dir = os.path.join(base_media_path, 'detected_frames', today_str, report_id)
            os.makedirs(daily_dir, exist_ok=True)

            # --- 阶段 1: 等距抽帧 (确保覆盖整个视频开头到结尾) ---
            cap = cv2.VideoCapture(video_path)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            # 根据目标张数动态计算步长
            step = max(1, total_frames // target_count) 
            
            frame_paths = []
            frame_id = 0
            extracted_count = 0
            
            while cap.isOpened() and extracted_count < target_count:
                ret, frame = cap.read()
                if not ret: break
                
                # 到达计算好的帧位置时保存图片
                if frame_id % step == 0:
                    fname = f"frame_{extracted_count}.jpg"
                    fpath = os.path.join(daily_dir, fname)
                    cv2.imwrite(fpath, frame)
                    frame_paths.append(fpath)
                    extracted_count += 1
                frame_id += 1
            cap.release()

            # --- 阶段 2: 多线程/多 Key 并发 AI 分析 ---
            PROGRESS_TRACKER[report_id]["status"] = "analyzing"
            all_detections = []
            lock = threading.Lock() # 确保结果写入时的线程安全

            num_keys = len(AZURE_CREDENTIALS)
            # 将图片路径切片分配给不同的 Key 任务
            chunks = [frame_paths[i::num_keys] for i in range(num_keys)]

            def worker(image_chunk, key_index):
                az_client = get_azure_client(key_index)
                for fpath in image_chunk:
                    with open(fpath, "rb") as stream:
                        try:
                            # 调用 Azure 目标检测接口
                            result = az_client.detect_objects_in_stream(stream)
                            
                            # 获取图片相对于 MEDIA_ROOT 的相对路径，供前端生成 URL
                            rel_path = os.path.relpath(fpath, base_media_path)
                            furl = f"http://127.0.0.1:8000{settings.MEDIA_URL}{rel_path}"

                            with lock:
                                if result.objects:
                                    for obj in result.objects:
                                        # 记录识别物体的标签、置信度以及 Bounding Box 坐标 (0.0 - 1.0)
                                        box = obj.rectangle
                                        all_detections.append({
                                            "object": obj.object_property,
                                            "confidence": float(obj.confidence),
                                            "image_url": furl,
                                            "x": box.x,
                                            "y": box.y,
                                            "w": box.w,
                                            "h": box.h
                                        })
                                # 更新实时进度
                                PROGRESS_TRACKER[report_id]["current"] += 1
                            
                            # 遵守免费版 F0 每分钟 20 次的限制 (3.2秒安全间隔)
                            time.sleep(3.2) 
                        except Exception as e:
                            print(f"Azure API Error at Key {key_index}: {e}")

            # 启动并发工作线程
            threads = []
            for i in range(num_keys):
                t = threading.Thread(target=worker, args=(chunks[i], i))
                threads.append(t)
                t.start()

            for t in threads:
                t.join() # 等待所有线程完成

            # --- 阶段 3: 生成 JSON 报告并保存磁盘 ---
            report_data = {
                "id": report_id,
                "timestamp": PROGRESS_TRACKER[report_id]["timestamp"],
                "video_name": original_filename,
                "compute_power_used": f"{len(frame_paths)} Frames",
                "results": all_detections if all_detections else []
            }
            
            # 保存到 reports_data 目录
            reports_dir = os.path.join(base_media_path, 'reports_data')
            os.makedirs(reports_dir, exist_ok=True)
            report_path = os.path.join(reports_dir, f"{report_id}.json")
            
           # --- 阶段 3: 保存 JSON 报告 ---
            # ... (前面的代码不变) ...
            
            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(report_data, f, ensure_ascii=False, indent=4)
                f.flush() # 强制写入磁盘
                os.fsync(f.fileno()) # 确保操作系统已同步文件

            # 延迟 500ms，确保前端在轮询到 completed 时，文件已经可以被读取
            time.sleep(0.5) 
            
  

            # 标记内存中的状态为已完成
            PROGRESS_TRACKER[report_id]["status"] = "completed"
            
            # 清理原始视频节省磁盘空间
            if os.path.exists(video_path):
                os.remove(video_path)
            
        except Exception as e:
            PROGRESS_TRACKER[report_id]["status"] = "failed"
            print(f"Service Error: {e}")