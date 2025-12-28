import os
import uuid
import glob
import json
import datetime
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
        response["Access-Control-Allow-Origin"] = "http://127.0.0.1:3000"
        response["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS"
        response["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Requested-With"
        response["Access-Control-Allow-Credentials"] = "true"
        return response

class VideoProcessView(BaseCORSView):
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
            for chunk in video_obj.chunks(): f.write(chunk)

        # 【关键修改】在异步分析启动前，立刻在内存中注册进度占位符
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

# ... BaseCORSView 和其他类保持不变 ...

class ReportListView(BaseCORSView):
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
            except: continue

        # 内存中的进行中报告（包含抽帧中和分析中）
        for r_id, info in PROGRESS_TRACKER.items():
            if r_id not in processed_ids:
                # 统一显示给前端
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
    def get(self, request):
        report_id = request.GET.get('id')
        path = os.path.join(settings.MEDIA_ROOT, 'reports_data', f"{report_id}.json")
        
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                return JsonResponse(json.load(f))
        
        # 如果文件不存在，返回 202 表示“正在处理中”或明确的空结构
        return JsonResponse({
            "error": "Report still processing",
            "results": [] # 给前端一个空数组，防止 .map() 崩溃
        }, status=202)