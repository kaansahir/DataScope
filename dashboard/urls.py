from django.urls import path
from . import views

urlpatterns = [
    path('', views.overview_dashboard, name='overview'),
    path('<int:dataset_id>/', views.dataset_dashboard, name='dataset_dashboard'),
    path('compare/', views.compare_datasets, name='compare_datasets'),
    path('<int:dataset_id>/export-pdf/', views.export_pdf, name='export_pdf'),
    path('clean/', views.clean_list, name='clean_list'),
    path('analyses/', views.analyses_list, name='analyses_list'),
]