from notifications.models import Notification


def global_context(request):
    if request.user.is_authenticated and not request.path.startswith(('/admin/', '/api/')):
        unread_notifications = Notification.objects.filter(
            user=request.user, is_read=False
        ).count()
        return {
            'unread_notifications_count': unread_notifications,
            'unread_messages_count': 0,
        }
    return {
        'unread_notifications_count': 0,
        'unread_messages_count': 0,
    }
