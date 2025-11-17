from django.contrib.auth.models import Permission
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from .models import Menues  # Ensure you have the correct import for your Menues model
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.contrib.contenttypes.models import ContentType
from django.forms.models import model_to_dict


from django.db.models import Q








def fetch_permitted_items(user, parent=None):
    """
    Recursively fetch items based on permissions, starting from a given parent.
    If no parent is specified, fetches top-level items.
    This function allows users to access Menues where they have at least one permission of the content type,
    or where the content type is null, implying that the Menue is accessible to anyone.
    """
    if user.is_superuser:
        items = Menues.objects.filter(parent=parent)  # Superuser gets all items under the parent
    else:
        user_permissions = Permission.objects.filter(user=user) | Permission.objects.filter(group__user=user)
        content_type_ids = user_permissions.values_list('content_type_id', flat=True).distinct()
        # Fetch items that match one of the content types in user's permissions or where content type is null
        items = Menues.objects.filter(parent=parent).filter(
            Q(content_type_id__in=content_type_ids) | Q(content_type__isnull=True)
        )
    
    # Construct a list of dictionaries to avoid direct assignment to model reverse relation
    result = []
    for item in items:
        # Recursive call to get children and adding to the dictionary
        children = fetch_permitted_items(user, parent=item)
        result.append({
            'item': item,
            'children': children
        })

    return result


def side_bar_context(request):
    """
    Context processor that provides sidebar items filtered by user permissions.
    """
    if not request.user.is_authenticated:
        return {'sidebar_items': []}  # Return empty if not authenticated

    sidebar_items = fetch_permitted_items(request.user)  # Fetch top-level items with permissions
    return {'sidebar_items': sidebar_items}





def menue(request):
   parent_menus = Menues.objects.filter(parent__isnull=True)  # Assuming 'parent__isnull=True' identifies top-level menus
   return render(request, 'menues/side_bar_items.html', {'parent_menus': parent_menus})


def sidebar_items(request):
    """
    Returns JSON data required by DataTables for the sidebar items.
    Adds an optional filter for parent ID.
    """
    parent_id = request.GET.get('parent_id')  # Retrieve parent_id from query parameters, if present
    if parent_id:
        # Filter the menu items to only those whose parent_id matches the provided value
        data = Menues.objects.filter(parent_id=parent_id).order_by('-created_at')
    else:
        # If no parent_id is provided, return all menu items
        data = Menues.objects.all().order_by('-created_at')

    # Convert the queryset to a list of dictionaries suitable for JSON serialization
    menu_list = list(data.values('id', 'title', 'icon_name', 'url', 'parent_id','parent_id__title', 'order'))
    return JsonResponse(menu_list, safe=False)


def get_content_types(request):
    content_types = ContentType.objects.all().order_by('model')
    data = [{'id': ct.id, 'name': f"{ct.app_label}  .   {ct.model}"} for ct in content_types]
    return JsonResponse(data, safe=False)




@csrf_exempt
@require_POST
def add_menue(request):
    # Mandatory fields check
    title = request.POST.get('title')
    icon_name = request.POST.get('icon_name')
    if not title or not icon_name:
        return JsonResponse({'status': 'error', 'message': 'Title and icon name are required.'}, status=400)

    # Optional fields
    url = request.POST.get('url', '')
    order = request.POST.get('order', 0)
    parent_id = request.POST.get('parent_id')

    # Handling parent_id if it's provided
    parent = None
    if parent_id:
        try:
            parent = Menues.objects.get(id=int(parent_id))
        except Menues.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Specified parent does not exist.'}, status=400)
        except ValueError:
            return JsonResponse({'status': 'error', 'message': 'Invalid parent ID.'}, status=400)

    # Create a new menu item
    new_menu = Menues(
        title=title,
        icon_name=icon_name,
        url=url,
        order=int(order) if str(order).isdigit() else 0,
        parent=parent
    )
    new_menu.save()

    return JsonResponse({
        'status': 'success',
        'menuId': new_menu.id,
        'message': 'New menu item created successfully.'
    })





@csrf_exempt
def edit_menu(request, id):
    menu = get_object_or_404(Menues, id=id)
    
    if request.method == 'GET':
        menu_data = model_to_dict(menu)
        # Assuming 'content_type' is a ForeignKey to ContentType
        menu_data['content_type'] = menu.content_type_id  # Just use the ID, or use a meaningful string
        return JsonResponse(menu_data)

    elif request.method == 'POST':
        data = request.POST
        menu.title = data.get('title')
        menu.icon_name = data.get('icon_name')
        menu.url = data.get('url')
        menu.parent_id = data.get('parent_id')

        # Update content type if needed, ensure you are handling the ID correctly
        content_type_id = data.get('content_type')
        if content_type_id:
            menu.content_type_id = content_type_id

        menu.order = data.get('order', 0)
        menu.save()
        return JsonResponse({'message': 'Menu updated successfully!'})
    




@csrf_exempt
def delete_menue(request, id):
    menu = get_object_or_404(Menues, id=id)
    menu.delete()
    return JsonResponse({'message': 'Menu deleted successfully!'})