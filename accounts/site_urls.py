from django.urls import path

from accounts import site_views

app_name = 'accounts'

urlpatterns = [
    path('login/', site_views.SiteLoginView.as_view(), name='login'),
    path('logout/', site_views.SiteLogoutView.as_view(), name='logout'),
    path('register/', site_views.RegisterView.as_view(), name='register'),
]
