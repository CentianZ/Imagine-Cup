import os
import uuid
import glob
import json
import datetime
import csv
from django.http import JsonResponse
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser

# 导入 Service 和全局进度字典
from .services import VideoInferenceService, PROGRESS_TRACKER

class BaseCORSView(APIView):
    """统一跨域处理基类"""
    def dispatch(self, request, *args, **kwargs):
        if request.method == 'OPTIONS':
            response = JsonResponse({})
        else:
            response = super().dispatch(request, *args, **kwargs)
        
        # 注入跨域头
        response["Access-Control-Allow-Origin"] = "http://127.0.0.1:3000"
        response["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS"
        response["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Requested-With"
        response["Access-Control-Allow-Credentials"] = "true"
        return response

class VideoProcessView(BaseCORSView):
    """处理视频上传并启动异步分析"""
    parser_classes = [MultiPartParser]

    def post(self, request):
        video_obj = request.FILES.get("video")
        if not video_obj:
            return JsonResponse({"error": "No video uploaded"}, status=400)

        report_id = uuid.uuid4().hex[:10]
        base_path = os.path.abspath(settings.MEDIA_ROOT)
        video_path = os.path.join(base_path, f"{report_id}_{video_obj.name.replace(' ', '_')}")
        
        os.makedirs(base_path, exist_ok=True)
        with open(video_path, "wb+") as f:
            for chunk in video_obj.chunks(): 
                f.write(chunk)

        # 在异步分析启动前，立刻在内存中注册进度占位符
        PROGRESS_TRACKER[report_id] = {
            "id": report_id,
            "video_name": video_obj.name,
            "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "status": "processing",
            "current": 0,
            "total": 30
        }

        # 启动异步服务
        VideoInferenceService.start_analysis(video_path, report_id, video_obj.name)

        return JsonResponse({"message": "Upload successful", "report_id": report_id})

class ProgressView(BaseCORSView):
    """提供给前端轮询进度的接口"""
    def get(self, request):
        report_id = request.GET.get('id')
        data = PROGRESS_TRACKER.get(report_id, {"status": "not_found"})
        return JsonResponse(data)

class ReportListView(BaseCORSView):
    """获取所有检测报告历史列表"""
    def get(self, request):
        reports_dir = os.path.join(settings.MEDIA_ROOT, 'reports_data')
        os.makedirs(reports_dir, exist_ok=True)
        
        files = glob.glob(os.path.join(reports_dir, "*.json"))
        history = []
        processed_ids = set()

        # 磁盘上的已完成报告
        for f in files:
            try:
                with open(f, 'r', encoding='utf-8') as j:
                    d = json.load(j)
                    processed_ids.add(d['id'])
                    history.append({
                        "id": d['id'],
                        "timestamp": d['timestamp'],
                        "video_name": d['video_name'],
                        "frame_count": d.get('compute_power_used', 'Done'),
                        "status": "completed"
                    })
            except: 
                continue

        # 内存中的进行中报告
        for r_id, info in PROGRESS_TRACKER.items():
            if r_id not in processed_ids:
                status_text = "Saving Frames..." if info['status'] == "extracting" else "AI Analyzing..."
                history.append({
                    "id": r_id,
                    "timestamp": info['timestamp'],
                    "video_name": info['video_name'],
                    "frame_count": status_text,
                    "status": info['status']
                })
        
        history.sort(key=lambda x: x['timestamp'], reverse=True)
        return JsonResponse({"history": history})

class ReportDetailView(BaseCORSView):
    """获取单份报告的详细检测结果"""
    def get(self, request):
        report_id = request.GET.get('id')
        path = os.path.join(settings.MEDIA_ROOT, 'reports_data', f"{report_id}.json")
        
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                return JsonResponse(json.load(f))
        
        return JsonResponse({
            "error": "Report still processing",
            "results": [] 
        }, status=202)

# backend/core/views.py
import shutil

class AnnotationSaveView(BaseCORSView):
    def post(self, request):
        try:
            data = json.loads(request.body)
            label = data.get('label', 'unlabeled')
            image_name = data.get('image_name')
            
            # 1. 模拟 Azure 风格：物理归档图片到标签文件夹
            # 路径：media/labeled_data/[label]/[image_name]
            export_dir = os.path.join(settings.MEDIA_ROOT, 'labeled_data', label)
            os.makedirs(export_dir, exist_ok=True)
            
            # 寻找原始图片并复制
            source_img = self._find_img_path(image_name)
            if source_img:
                shutil.copy(source_img, os.path.join(export_dir, image_name))

            # 2. 写入 CSV 记录
            row = [
                image_name,
                label,
                data.get('x'),
                data.get('y'),
                data.get('w'),
                data.get('h'),
                data.get('img_width'),
                data.get('img_height'),
                data.get('uniqueId'),
                data.get('source', 'auto'), # 记录来源：'manual' 或 'auto'
                datetime.datetime.now().isoformat()
            ]
            
            csv_path = os.path.join(settings.BASE_DIR, 'user_annotations.csv')
            file_exists = os.path.isfile(csv_path)
            
            with open(csv_path, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(['image_name', 'label', 'x', 'y', 'w', 'h', 'orig_w', 'orig_h', 'unique_id', 'source', 'timestamp'])
                writer.writerow(row)
                
            return JsonResponse({"status": "success"})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    def _find_img_path(self, name):
        """在 media 目录下查找图片的真实物理路径"""
        for root, dirs, files in os.walk(settings.MEDIA_ROOT):
            if name in files:
                return os.path.join(root, name)
        return None

class GetConfirmedAnnotationsView(BaseCORSView):
    """获取所有已在 CSV 中存在的标注 ID，用于前端初始化 UI 状态"""
    def get(self, request):
        csv_path = os.path.join(settings.BASE_DIR, 'user_annotations.csv')
        confirmed_ids = []
        
        if os.path.exists(csv_path):
            try:
                with open(csv_path, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    confirmed_ids = [row['unique_id'] for row in reader if 'unique_id' in row]
            except Exception as e:
                print(f"CSV Read Error: {e}")
                
        return JsonResponse({"confirmedIds": list(set(confirmed_ids))})