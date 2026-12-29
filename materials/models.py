from django.db import models
from django.conf import settings

class Material(models.Model):
    title = models.CharField(max_length=200)
    subject = models.CharField(max_length=100, default='Java Programming')
    description = models.TextField(blank=True)
    target_class = models.CharField(max_length=100, default='BSc IT - II Year')
    file = models.FileField(upload_to='materials/')
    file_size = models.CharField(max_length=20, default='1.5 MB')
    file_type = models.CharField(max_length=10, default='PDF')
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='uploaded_materials')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({self.file_type}) - {self.subject}"
