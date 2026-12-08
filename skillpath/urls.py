"""URL routes for the whole SkillPath site."""

from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "SkillPath Administration"
admin.site.site_title = "SkillPath Admin"
admin.site.index_title = "Manage careers, skills, students and requests"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
]
