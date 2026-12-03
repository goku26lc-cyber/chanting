from django.contrib import admin
from django.urls import path

from myapp import views, sync_api

urlpatterns = [
    path("login_get/", views.login_get, name="login_get"),
    path("login_post/", views.login_post, name="login_post"),
    path("homepage/", views.homepage, name="homepage"),
    path("add_guru/", views.add_guru, name="add_guru"),
    path("add_guru_post/", views.add_guru_post, name="add_guru_post"),
    path("view_guru/", views.view_guru, name="view_guru"),
    path("edit_guru/<int:id>/", views.edit_guru, name="edit_guru"),
    path("edit_guru_post/", views.edit_guru_post, name="edit_guru_post"),
    path("delete_guru/<int:id>/", views.delete_guru, name="delete_guru"),
    path("view_users/", views.view_users, name="view_users"),
    path("changepassword_get/", views.changepassword_get, name="change_password_get"),
    path("changepassword_post/", views.changepassword_post, name="change_password_post"),
    path("view_complaints/", views.view_complaints, name="view_complaints"),
    path("reply_complaint/<int:id>/", views.reply_complaint, name="reply_complaint"),
    path("reply_complaint_post/", views.reply_complaint_post, name="reply_complaint_post"),
    path("review_guru/<int:id>/", views.review_guru, name="view_reviews"),
    path("logout_get/", views.logout_get, name="logout"),
    path("guru_homepage/", views.guru_homepage, name="guru_homepage"),
    path("guru_profile/", views.guru_profile, name="guru_profile"),
    path("edit_guru_profile/", views.edit_guru_profile, name="edit_guru_profile"),
    path("edit_guru_profile_post/", views.edit_guru_profile_post, name="edit_guru_profile_post"),
    path("add_mantra/", views.add_mantra, name="add_mantra"),
    path("add_mantra_post/", views.add_mantra_post, name="add_mantra_post"),
    path("view_mantra/", views.view_mantra, name="view_mantra"),
    path("edit_mantra/<int:id>/", views.edit_mantra, name="edit_mantra"),
    path("update_mantra_post/", views.update_mantra_post, name="update_mantra_post"),
    path("delete_mantra/<int:id>/", views.delete_mantra, name="delete_mantra"),
    path("add_video/", views.add_video, name="add_video"),
    path("add_video_post/", views.add_video_post, name="add_video_post"),
    path("view_video/", views.view_video, name="view_video"),
    path("edit_video/<int:id>/", views.edit_video_get, name="edit_video"),
    path("edit_video_post/", views.edit_video_post, name="edit_video_post"),
    path("delete_video/<int:id>/", views.delete_video, name="delete_video"),
    path("view_requests/", views.view_requests, name="view_requests"),
    path("guru_approve_request/<int:id>/", views.guru_approve_request, name="guru_approve_request"),  
    path("guru_reject_request/<int:id>/", views.guru_reject_request, name="guru_reject_request"),
    path("view_approved_users/", views.view_approved_users, name="view_approved_users"),
    path('chat1/<id>', views.chat1, name='chat1'),
    path('chat_view/', views.chat_view, name='chat_view'),
    path('chat_send/<str:msg>/', views.chat_send, name='chat_send'),
    
    #########users
    
    # path('user_signup/', views.user_signup, name='user_signup'),
    # path('user_login_post/', views.user_login_post, name='user_login_post'),
    # path('user_view_profile/', views.user_view_profile, name='user_view_profile'),
    # path('user_edit_profile/', views.user_edit_profile, name='user_edit_profile'),
    # path('user_view_guru/', views.user_view_guru, name='user_view_gurus'),
    # path('user_send_request/', views.user_send_request, name='user_send_request'),
    # path('user_view_approved_requests/', views.user_view_approved_requests, name='user_view_approved_requests'),
    # path('user_view_mantras/', views.user_view_mantras, name='user_view_mantras'),
    # path('get_japa_status/', views.get_japa_status, name='get_japa_status'),
    # path('update_japa_count/', views.update_japa_count, name='update_japa_count'),
    # path('get_user_statistics/', views.get_user_statistics, name='get_user_statistics'),
    # path('send_review_guru/',views.send_review_guru, name='send_review_guru'),
    # path('send_compliant/', views.send_compliant, name='send_complaint'),
    # path('user_view_reply/', views.user_view_reply, name='user_view_reply'),
    # path('user_changepassword_post/',views.user_changepassword_post, name='user_changepassword_post'),
    # path('User_sendchat/', views.User_sendchat, name='User_sendchat'),
    # path('User_viewchat/', views.User_viewchat, name='User_viewchat'),
    # path('user_view_video/', views.user_view_video, name='user_view_video'),
    # path('user_view_count/', views.user_view_count, name='user_view_count'),
    # path('user_today_count/', views.user_today_count, name='user_today_count'),

    
    # ============ API URLs (new) ============
    # Authentication
    path('api/register/', views.user_register, name='api_register'),
    path('api/login/', views.user_login, name='api_login'),
    path('api/logout/', views.user_logout, name='api_logout'),
    path('api/forget-password/', views.forget_password, name='api_forget_password'),
    
    # Profile
    path('api/profile/', views.get_user_profile, name='api_profile'),
    path('api/edit-profile/', views.edit_user_profile, name='api_edit_profile'),
    path('api/change-password/', views.change_password, name='api_change_password'),
    
    # Guru
    path('api/gurus/', views.list_gurus, name='api_gurus'),
    path('api/send-request/', views.send_request_to_guru, name='api_send_request'),
    path('api/my-requests/', views.get_user_requests, name='api_my_requests'),
    
    # Mantra
    path('api/mantras/', views.get_mantras, name='api_mantras'),
    path('api/japa-status/', views.get_japa_status, name='api_japa_status'),
    path('api/update-japa/', views.update_japa_count, name='api_update_japa'),
    
    # Low-traffic counting API (offline-first)
    path('api/japa-today/', sync_api.japa_today, name='api_japa_today'),
    path('api/sync-japa/', sync_api.sync_japa, name='api_sync_japa'),

    # Video
    path('api/videos/', views.get_guru_videos, name='api_videos'),
    
    # Review
    path('api/review/', views.review_guru, name='api_review'),
    path('api/reviews/', views.get_guru_reviews, name='api_reviews'),
    
    # Complaint
    path('api/complaint/', views.submit_complaint, name='api_complaint'),
    path('api/complaints/', views.get_complaints, name='api_complaints'),
    
    # Statistics
    path('api/statistics/', views.get_user_statistics, name='api_statistics'),
    path('api/dashboard-count/', views.get_dashboard_count, name='api_dashboard_count'),
    path('api/today-count/', views.get_today_count, name='api_today_count'),
    
    # Chat
    path('api/send-chat/', views.send_chat, name='api_send_chat'),
    path('api/get-chat/', views.get_chat, name='api_get_chat'),
    
    # Guru specific
    path('api/guru/requests/', views.get_guru_requests, name='api_guru_requests'),
    path('api/guru/approve/<int:request_id>/', views.approve_request, name='api_approve'),
    path('api/guru/reject/<int:request_id>/', views.reject_request, name='api_reject'),
    path('api/guru/approved-users/', views.get_approved_users, name='api_approved_users'),
]