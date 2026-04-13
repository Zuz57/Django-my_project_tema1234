from django.db import models
from django.contrib.auth.models import User

class Task(models.Model):
    # Варианты выбора (Choices)
    STATUS_CHOICES = [('new', 'New'), ('in_progress', 'In Progress'), ('done', 'Done')]
    PRIORITY_CHOICES = [('low', 'Low'), ('medium', 'Medium'), ('high', 'High')]

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new', db_index=True)
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tasks')
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title