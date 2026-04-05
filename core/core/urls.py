from django.contrib import admin
from django.urls import path, include
from recipe import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Admin Panel
    path('admin/', admin.site.urls),

    # Recipe Views (Frontend)
    path('', views.recipes, name='recipes'),
    path('update/<int:id>/', views.update_recipe, name='update_recipe'),
    path('delete/<int:id>/', views.delete_recipe, name='delete_recipe'),

    # Authentication
    path('signup/', views.signup, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Google Login via allauth
    path('accounts/', include('allauth.urls')),
    path('google-login/', views.google_login, name='google_login'),

    # API Endpoints (Frontend will call these)
    path('api/recipes/', views.api_get_recipes, name='api_get_recipes'),        # GET recipes
    path('api/recipes/add/', views.api_add_recipe, name='api_add_recipe'),      # POST new recipe
    path('', include('pwa.urls')),  # Add this
 ]

# Media files (for image upload)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
