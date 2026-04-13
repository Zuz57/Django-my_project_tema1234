from django.shortcuts import render
from rest_framework import viewsets, permissions
from .models import Task
from .serializers import TaskSerializer

class TaskViewSet(viewsets.ModelViewSet):
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated] # Только для вошедших

    def get_queryset(self):
        return Task.objects.filter(owner=self.request.user) # Фильтр "только свои"

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user) # Авто-назначение владельца
# Create your views here.
