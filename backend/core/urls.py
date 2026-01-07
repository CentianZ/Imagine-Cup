# backend/core/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('process-video/', views.VideoProcessView.as_view()),
    path('reports-list/', views.ReportListView.as_view()),
    path('get-report/', views.ReportDetailView.as_view()),
    path('get-progress/', views.ProgressView.as_view()),
    
    # 修复这里：改用 AnnotationSaveView.as_view()
    path('save-annotation/', views.AnnotationSaveView.as_view(), name='save_annotation'),
    
    # 新增：获取已标注 ID 列表的接口
    path('get-confirmed-ids/', views.GetConfirmedAnnotationsView.as_view(), name='get_confirmed_ids'),
]