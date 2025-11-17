from django.http import JsonResponse
from django.shortcuts import render

from .Menues.models import Menues


# Create your views here.
def sidebar_items(request):
    """
    Returns JSON data required by DataTables for the sidebar items.
    """
    data = Menues.objects.all()
    return JsonResponse(list(data.values('id', 'title', 'icon_name', 'url', 'parent_id', 'order')), safe=False)