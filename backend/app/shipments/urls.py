from django.urls import path
from . import views

urlpatterns = [
    path('', views.ParcelListCreateView.as_view()),
    path('options/', views.ParcelOptionsView.as_view()),
    path('quote/', views.ParcelQuoteView.as_view()),
    path('images/', views.ImageUploadView.as_view()),
    path('images/<uuid:pk>/', views.ImageDetailView.as_view()),
    path('<int:pk>/', views.ParcelDetailView.as_view()),
    path('<int:pk>/collect/', views.CollectView.as_view()),
    path('<int:pk>/cancel/', views.CancelView.as_view()),
    path('<int:pk>/labels/', views.IssueLabelView.as_view()),
    path('<int:pk>/labels/<uuid:label_id>/', views.LabelView.as_view()),
]
