from django.contrib import admin
from django.urls import path, include  # 这一行是关键
from django.conf import settings
from django.conf.urls.static import static
from . import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('core.urls')), # 现在 include 就可以正常工作了
 
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)