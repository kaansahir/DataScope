from django.urls import path
from . import views

urlpatterns = [
    path('upload/', views.upload_dataset, name='upload_dataset'),
    path('list/', views.dataset_list, name='dataset_list'),
    path('delete/<int:dataset_id>/', views.delete_dataset, name='delete_dataset'),
    path('detail/<int:dataset_id>/', views.dataset_detail, name='dataset_detail'),
    path('clean/<int:dataset_id>/', views.clean_dataset, name='clean_dataset'),
    path('clean/<int:dataset_id>/apply/', views.apply_cleaning, name='apply_cleaning'),
    path('save-cleaned/<int:dataset_id>/', views.save_cleaned_dataset, name='save_cleaned_dataset'),
]
