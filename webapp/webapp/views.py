from django.shortcuts import render


# Error handling for invalid URL

def error_404(request, exception):
    return render(request, 'error_handling.html', status=404)

def error_500(request):
    return render(request, 'error_handling.html', status=500)

def error_403(request, exception):
    return render(request, 'error_handling.html', status=403)

def error_400(request, exception):
    return render(request, 'error_handling.html', status=400)