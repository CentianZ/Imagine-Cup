from django.urls import path
from .views import VideoProcessView, ReportListView, ReportDetailView, ProgressView

urlpatterns = [
    path('process-video/', VideoProcessView.as_view()),
    path('reports-list/', ReportListView.as_view()),
    path('get-report/', ReportDetailView.as_view()),
    path('get-progress/', ProgressView.as_view()), # 新增进度接口
]