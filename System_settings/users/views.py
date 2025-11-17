from django.http import JsonResponse
from .models import Users
from django.shortcuts import render
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import permission_required,login_required
from django.views.decorators.csrf import csrf_exempt



from django.contrib.auth.models import Group,Permission
from django.views.decorators.http import require_http_methods
from django.core.exceptions import PermissionDenied,ObjectDoesNotExist




@login_required(login_url="/login_home")
@permission_required('System_settings.Users',raise_exception=True)
def users(request):
    return render(request,'users/users.html')

def list_users(request):
    if request.user.is_superuser:
        users = Users.objects.all().values('id', 'username', 'email', 'first_name', 'last_name', 'is_active', 'is_staff')
    else:
        users = Users.objects.filter().exclude(is_superuser=True).values('id', 'username', 'email', 'first_name', 'last_name', 'is_active', 'is_staff')# except the superuser to see other users superuser can only change another superuser

    return JsonResponse(list(users), safe=False)  # Return a list of user data as JSON






@require_POST
def add_user(request):
    try:
        password = 'Beco123'
        user = Users.objects.create(
            username=request.POST['username'],
            email=request.POST['email'],
            first_name=request.POST.get('first_name', ''),
            last_name=request.POST.get('last_name', ''),
            is_active=request.POST.get('is_active', 'false') == 'true',
            is_staff=request.POST.get('is_staff', 'false') == 'true',
        )
        user.set_password(password)
        user.save()
        return JsonResponse({'message': 'User created successfully', 'id': user.id}, status=201)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)
    












def edit_user(request, user_id):
    try:
        user = Users.objects.get(pk=user_id)
        if request.method == 'GET':
            # Handle GET request: return user's data
            user_data = {
                'id':user.id,
                'email': user.email,
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'is_active': user.is_active,
                'is_staff': user.is_staff,
            }
            return JsonResponse(user_data, status=200)
        
        elif request.method == 'POST':
            # Handle POST request: update user's data
            user.email = request.POST['email']
            user.username = request.POST['username']
            user.first_name = request.POST.get('first_name', '')
            user.last_name = request.POST.get('last_name', '')
            user.is_active = request.POST.get('is_active', 'false') == 'true'
            user.is_staff = request.POST.get('is_staff', 'false') == 'true'
            user.save()
            return JsonResponse({'message': 'User updated successfully'}, status=200)
    except user.DoesNotExist:
        return JsonResponse({'error': 'User not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)
    



@csrf_exempt
def delete_user(request, user_id):
    try:
        user = Users.objects.get(pk=user_id)
        if request.method == 'POST':

            user.delete()
            return JsonResponse({'message': 'User deleted successfully'}, status=204)
        else:
            return JsonResponse({'message': 'invalid http method'}, status=400)
    except user.DoesNotExist:
        return JsonResponse({'error': 'User not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)
    





@login_required
@require_http_methods(["GET"])
def assignable_groups(request, user_id):
 

    user = Users.objects.get(pk=user_id)
    # Fetch groups not currently assigned to the user
    current_groups = user.groups.values_list('id', flat=True)
    assignable_groups = Group.objects.exclude(id__in=current_groups)

    groups_data = [{'id': group.id, 'name': group.name} for group in assignable_groups]
    return JsonResponse({'groups': groups_data})












@login_required
@require_http_methods(["GET"])
def removable_groups(request, user_id):
    if not request.user.has_perm('System_settings.Users.change_users'):
        raise PermissionDenied

    user = Users.objects.get(pk=user_id)
    removable_groups = user.groups.all()

    groups_data = [{'id': group.id, 'name': group.name} for group in removable_groups]
    return JsonResponse({'groups': groups_data})











@require_POST
@csrf_exempt
def assign_groups(request, user_id):
    try:
        user = Users.objects.get(pk=user_id)
        group_ids = request.POST.getlist('groups[]')
        groups = Group.objects.filter(id__in=group_ids)
        user.groups.add(*groups)  # Add new groups to existing ones
        return JsonResponse({'status': 'success', 'message': f'{user.email} groups updated successfully.'})
    except Users.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'User not found'}, status=404)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
    




@login_required
@require_http_methods(["POST"])
@csrf_exempt
def remove_groups(request, user_id):
    if not request.user.has_perm('System_settings.Users.change_user'):
        raise PermissionDenied

    user = Users.objects.get(pk=user_id)
    group_ids = request.POST.getlist('groups[]')  # Adjusted to correctly fetch the data
    print("Group IDs to Remove:", group_ids)  # Should now show ['1']

    groups = Group.objects.filter(id__in=group_ids)
    print("Groups Retrieved:", groups)  # Should now show the correct groups if IDs are valid

    user.groups.remove(*groups)
    user.save()

    return JsonResponse({'message': 'Groups removed successfully.'}, status=200)












def get_assignable_permissions(request, user_id):
    # Fetch permissions that could potentially be assigned to the user
    user = Users.objects.get(id=user_id)
    if user.is_superuser:
        return JsonResponse({'message': 'super user can not be assign Permissions '})
    all_permissions = Permission.objects.all().order_by()  # Clearing any default ordering
    user_permissions = user.user_permissions.all().order_by()  # Clearing any default ordering
    assignable_permissions = all_permissions.difference(user_permissions)
    
    data = [{'id': perm.id, 'name': perm.name} for perm in assignable_permissions]
    return JsonResponse({'permissions': data})

@require_http_methods(["GET"])
def get_removable_permissions(request, user_id):
    user = Users.objects.get(id=user_id)
    # Fetch permissions currently assigned to the user

    if user.is_superuser:
        return JsonResponse({'message': 'super user can not be assign Permissions '})

    removable_permissions = user.user_permissions.all().order_by()  # Clearing any default ordering
    
    data = [{'id': perm.id, 'name': perm.name} for perm in removable_permissions]
    return JsonResponse({'permissions': data})

@require_http_methods(["POST"])
def assign_permissions(request, user_id):
    # Assign selected permissions to the user
    user = Users.objects.get(id=user_id)
    permissions = request.POST.getlist('permissions')
    permissions_objs = Permission.objects.filter(id__in=permissions)
    user.user_permissions.add(*permissions_objs)
    return JsonResponse({'message': 'Permissions assigned successfully.'})

@require_http_methods(["POST"])
def remove_permissions(request, user_id):
    # Remove selected permissions from the user
    user = Users.objects.get(id=user_id)
    permissions = request.POST.getlist('permissions')
    permissions_objs = Permission.objects.filter(id__in=permissions)
    user.user_permissions.remove(*permissions_objs)
    return JsonResponse({'message': 'Permissions removed successfully.'})