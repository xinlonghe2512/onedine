from .models import User

def custom_user_context(request):
    user = None
    if 'user_id' in request.session:
        try:
            user = User.objects.get(pk=request.session['user_id'])
        except User.DoesNotExist:
            pass

    return {
        'custom_user': user,
        'is_custom_user_authenticated': user is not None,
    }