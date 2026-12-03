from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter

from accounts import views

router = DefaultRouter()
router.register('addresses', views.AddressViewSet, basename='address')

app_name = 'accounts_api'

urlpatterns = [
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', obtain_auth_token, name='login'),
    path('me/', views.MeView.as_view(), name='me'),
    path('', include(router.urls)),
]
