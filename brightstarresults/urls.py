# brightstarresults/urls.py
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('brightstarapp.urls')),  # remove namespace to match template URLs
]
