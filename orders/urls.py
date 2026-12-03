from django.urls import path

from orders import views

app_name = 'orders'

urlpatterns = [
    path('checkout/', views.CheckoutView.as_view(), name='checkout'),
    path('', views.OrderListView.as_view(), name='order-list'),
    path('<str:order_number>/', views.OrderDetailView.as_view(), name='order-detail'),
    path('<str:order_number>/tracking/', views.OrderTrackingView.as_view(), name='order-tracking'),
    path('<str:order_number>/cancel/', views.CancelOrderView.as_view(), name='order-cancel'),
    path('<str:order_number>/items/<int:item_id>/cancel/', views.CancelOrderItemView.as_view(), name='item-cancel'),
    path('<str:order_number>/items/<int:item_id>/return/', views.RequestReturnView.as_view(), name='item-return'),
    path('<str:order_number>/items/<int:item_id>/return/cancel/', views.CancelReturnView.as_view(), name='return-cancel'),
]
