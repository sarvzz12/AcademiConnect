from django.db import models
from django.conf import settings

class AcademicGroup(models.Model):
    name = models.CharField(max_length=200, default='BSc IT - II Year')
    description = models.TextField(blank=True, default='Official Class Academic Discussion Group')
    target_class = models.CharField(max_length=100, default='BSc IT - II Year')
    teacher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='managed_groups')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} (Teacher: {self.teacher.get_full_name_or_username()})"

class GroupMember(models.Model):
    group = models.ForeignKey(AcademicGroup, on_delete=models.CASCADE, related_name='members')
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='group_memberships')
    can_chat = models.BooleanField(default=False)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('group', 'student')

    def __str__(self):
        status = "Can Chat" if self.can_chat else "View Only"
        return f"{self.student.get_full_name_or_username()} in {self.group.name}: {status}"

class Message(models.Model):
    group = models.ForeignKey(AcademicGroup, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_group_messages')
    content = models.TextField(blank=True, default='')
    attachment = models.FileField(upload_to='messages/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Group Message by {self.sender.get_full_name_or_username()} at {self.created_at.strftime('%Y-%m-%d %H:%M')}"
