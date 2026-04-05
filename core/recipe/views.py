from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q
from .models import Recipe

# Auth imports
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages

# Google login imports
import json
from django.http import JsonResponse, Http404
from django.views.decorators.csrf import csrf_exempt
from google.oauth2 import id_token
from google.auth.transport import requests
from django.contrib.auth.models import User
from django.utils.text import slugify

# REST framework imports
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .serializers import RecipeSerializer

# ✅ Pagination import
from django.core.paginator import Paginator


# ---------------- AUTH VIEWS ----------------

def signup(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            username = form.cleaned_data.get('username')
            raw_password = form.cleaned_data.get('password1')
            user = authenticate(request, username=username, password=raw_password)

            if user is not None:
                login(request, user)
                request.session['signup_success'] = True
                return redirect('recipes')
            else:
                messages.error(request, "Signup successful but unable to log you in. Please login manually.")
                return redirect('login')
        else:
            messages.error(request, "Signup failed. Please correct the errors below.")
    else:
        form = UserCreationForm()
    return render(request, 'signup.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            request.session['login_success'] = True
            return redirect('recipes')
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


# ---------------- GOOGLE LOGIN ----------------

@csrf_exempt
def google_login(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method'}, status=400)

    try:
        data = json.loads(request.body)
        token = data.get('token')

        if not token:
            return JsonResponse({'success': False, 'error': 'Token missing'}, status=400)

        idinfo = id_token.verify_oauth2_token(
            token,
            requests.Request(),
            '308061645578-qrvu9c8oevdb4b3o325pqphv7dskg8im.apps.googleusercontent.com'
        )

        email = idinfo.get('email')
        name = idinfo.get('name', '')
        username = slugify(email.split('@')[0])

        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                'username': username,
                'first_name': name.split()[0] if name else '',
            }
        )

        login(request, user)
        request.session['login_success'] = True

        return JsonResponse({'success': True, 'created': created})

    except ValueError:
        return JsonResponse({'success': False, 'error': 'Invalid token'}, status=401)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


# ---------------- RECIPE CRUD ----------------

@login_required
def recipes(request):
    user = request.user
    login_success = request.session.pop('login_success', False)
    signup_success = request.session.pop('signup_success', False)

    if request.method == 'POST':
        recipe_name = request.POST.get('recipe_name')
        recipe_description = request.POST.get('recipe_description')
        recipe_image = request.FILES.get('recipe_image')

        Recipe.objects.create(
            user=user,
            recipe_name=recipe_name,
            recipe_description=recipe_description,
            recipe_image=recipe_image
        )
        messages.success(request, "Recipe added successfully!")
        return redirect('recipes')

    search_query = request.GET.get('search', '')

    if search_query:
        recipe_list = Recipe.objects.filter(
            Q(recipe_name__icontains=search_query) |
            Q(recipe_description__icontains=search_query)
        ).order_by('-id')
    else:
        recipe_list = Recipe.objects.all().order_by('-id')

    # ✅ Apply pagination: 10 recipes per page
    paginator = Paginator(recipe_list, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'recipes.html', {
        'recipes': page_obj,
        'search_query': search_query,
        'login_success': login_success,
        'signup_success': signup_success,
        'user': user,
    })


@login_required
def update_recipe(request, id):
    recipe = get_object_or_404(Recipe, id=id)

    if request.method == 'POST':
        recipe.recipe_name = request.POST.get('recipe_name')
        recipe.recipe_description = request.POST.get('recipe_description')

        if request.FILES.get('recipe_image'):
            recipe.recipe_image = request.FILES.get('recipe_image')

        recipe.save()
        messages.success(request, "Recipe updated successfully!")
        return redirect('recipes')

    return render(request, 'update_recipe.html', {'recipe': recipe})


@login_required
def delete_recipe(request, id):
    recipe = get_object_or_404(Recipe, id=id)
    recipe.delete()
    messages.success(request, "Recipe deleted successfully!")
    return redirect('recipes')


# ---------------- API VIEWS ----------------

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_get_recipes(request):
    recipes = Recipe.objects.all()
    serializer = RecipeSerializer(recipes, many=True)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_add_recipe(request):
    data = request.data.copy()
    data['user'] = request.user.id
    serializer = RecipeSerializer(data=data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=201)
    return Response(serializer.errors, status=400)
