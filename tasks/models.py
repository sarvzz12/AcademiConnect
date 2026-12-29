from django.db import models
from django.conf import settings

class Task(models.Model):
    PRIORITY_CHOICES = (
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High'),
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    subject = models.CharField(max_length=100, default='Java Programming')
    target_class = models.CharField(max_length=100, default='BSc IT - II Year')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='Medium')
    deadline = models.DateTimeField()
    attachment = models.FileField(upload_to='tasks/', blank=True, null=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='created_tasks')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['deadline']

    def __str__(self):
        return f"{self.title} ({self.priority}) - {self.target_class}"

class StudentTaskCompletion(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='completions')
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='task_completions')
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        unique_together = ('task', 'student')

    def __str__(self):
        return f"{self.student.username} - {self.task.title}: {'Done' if self.is_completed else 'Pending'}"
