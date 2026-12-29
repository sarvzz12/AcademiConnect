from notifications.models import Notification

def global_context(request):
    if request.user.is_authenticated:
        unread_notifications = Notification.objects.filter(user=request.user, is_read=False).count()
        recent_notifications = Notification.objects.filter(user=request.user)[:5]
        return {
            'unread_notifications_count': unread_notifications,
            'recent_notifications': recent_notifications,
            'unread_messages_count': 0,
        }
    return {
        'unread_notifications_count': 0,
        'recent_notifications': [],
        'unread_messages_count': 0,
    }
