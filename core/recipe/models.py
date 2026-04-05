from django.db import models
from django.contrib.auth.models import User

class Recipe(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    recipe_name = models.CharField(max_length=100)
    recipe_description = models.TextField()
    recipe_image = models.ImageField(upload_to="recipe/", blank=True, null=True)
    recipe_view_count = models.PositiveIntegerField(default=0)  # default 0 for views

    def __str__(self):
        return self.recipe_name
