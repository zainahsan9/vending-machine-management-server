from tokenize import TokenError

from django.shortcuts import render
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth.hashers import make_password
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth.hashers import check_password
from django.db import models
from rest_framework.permissions import AllowAny,IsAuthenticated
from rest_framework.pagination import PageNumberPagination
import random
from django.db.models import Q, Count
from django.db import transaction
from django.core.paginator import Paginator
from rest_framework_simplejwt.serializers import TokenRefreshSerializer


# -----------serializers imports -----------
from.serializers import ProjectSerializer, UserSerializer, UserTypeSerializer, VendingMachineSerializer

# ------------ Model imports ---------------
from vending_machine.models import Project, User, UserType, VendingMachine





def format_client_code(value):
    if value is None or value == '':
        return None
    return str(value).strip().zfill(6)


def parse_client_code(value):
    code = str(value or '').strip()
    if not code or not code.isdigit() or len(code) != 6:
        return None
    return int(code)



# @api_view(['POST'])
# def login(request):

#     identifier = request.data.get('username') or request.data.get('email')
#     password = request.data.get('userpass')

#     if not identifier or not password:
#         return Response({
#             'message': 'Username/email and password are required'
#         }, status=status.HTTP_400_BAD_REQUEST)

#     try:
#         user = User.objects.select_related('usertype').get(
#             models.Q(username__iexact=identifier) |
#             models.Q(email__iexact=identifier)
#         )
#     except User.DoesNotExist:
#         return Response({
#             'message': 'Invalid username/email or password'
#         }, status=status.HTTP_401_UNAUTHORIZED)

#     if not check_password(password, user.userpass):
#         return Response({
#             'message': 'Invalid username/email or password'
#         }, status=status.HTTP_401_UNAUTHORIZED)

#     refresh = RefreshToken.for_user(user)
#     refresh['role'] = user.usertype.name if user.usertype else None

#     return Response({
#         'message': 'Login successful',
#         'refresh': str(refresh),
#         'access': str(refresh.access_token),
#         'user': {
#             'user_id': user.user_id,
#             'username': user.username,
#             'email': user.email,
#             'first_name': user.first_name,
#             'last_name': user.last_name,
#             'role': user.usertype.name if user.usertype else None,
#             'password_must_change': user.password_must_change
#         }
#     }, status=status.HTTP_200_OK)
    
    
@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):

    identifier = request.data.get('username') or request.data.get('email')
    password = request.data.get('userpass')

    if not identifier or not password:
        return Response({
            'success': False,
            'message': 'Username/email and password are required'
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        user = User.objects.select_related('usertype').get(
            Q(username__iexact=identifier) |
            Q(email__iexact=identifier)
        )

    except User.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Invalid username/email or password'
        }, status=status.HTTP_401_UNAUTHORIZED)

    if not check_password(password, user.userpass):
        return Response({
            'success': False,
            'message': 'Invalid username/email or password'
        }, status=status.HTTP_401_UNAUTHORIZED)

    # Generate JWT tokens without OutstandingToken database records
    refresh = RefreshToken()
    refresh['user_id'] = user.user_id
    refresh['role'] = user.usertype.name if user.usertype else None

    return Response({
        'success': True,
        'message': 'Login successful',
        'refresh': str(refresh),
        'access': str(refresh.access_token),

        'user': {
            'user_id': user.user_id,
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'role': user.usertype.name if user.usertype else None,
            'password_must_change': user.password_must_change
        }
    }, status=status.HTTP_200_OK)
    

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout(request):

    return Response({
        'success': True,
        'message': 'Logout successful'
    }, status=status.HTTP_200_OK)    
        


@api_view(["POST"])
@permission_classes([AllowAny])
def refresh_access_token(request):
    
    serializer= TokenRefreshSerializer(data={
        "refresh":request.data.get("refresh")
    })
    
    if serializer.is_valid():
        return Response({
            "Success":True,
            "access":serializer.validated_data["access"]
        },status=200)
    
    return Response({
        "Success":False,
        "message":"Refresh token is expired or invalid.Please Login again"
    },status=401)






# ------role are added in db/ can be created by using shell ---------
@api_view(['POST'])
def create_role(request):
    serializer = UserTypeSerializer(data=request.data)

    if serializer.is_valid():
        role = serializer.save()

        return Response({
            'message': 'Role Created',
            'id': role.usertype_id
        }, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)





# ==================================================================================
# SUPER ADMIN SECTION
# ==================================================================================

# ---------- Superadmin creates admin ----------
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_admin(request):

    # Verify logged-in user is superadmin
    if not request.user.usertype or request.user.usertype.name.lower() != 'superadmin':
        return Response({
            'success': False,
            'message': 'Only superadmin can create admins'
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        role = UserType.objects.get(name__iexact='admin')
    except UserType.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Admin role not found'
        }, status=status.HTTP_404_NOT_FOUND)

    data = request.data.copy()

    # Assign admin role
    data['usertype'] = role.usertype_id

    # Automatically assign logged-in superadmin as parent
    data['parent'] = request.user.user_id

    # Hash password
    password = data.get('userpass')

    if not password:
        return Response({
            'success': False,
            'message': 'Password is required'
        }, status=status.HTTP_400_BAD_REQUEST)

    data['userpass'] = make_password(password)

    serializer = UserSerializer(data=data)

    if serializer.is_valid():
        user = serializer.save()

        return Response({
            'success': True,
            'message': 'Admin created successfully',
            'user': UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# # ---------- Superadmin updates existing admin ----------
# @api_view(['PUT', 'PATCH'])
# @permission_classes([IsAuthenticated])
# def update_admin(request, user_id):

#     # Check logged-in user's role
#     if (
#         not request.user.usertype
#         or request.user.usertype.name.lower() != 'superadmin'
#     ):
#         return Response({
#             'success': False,
#             'message': 'Only superadmin can update admins'
#         }, status=status.HTTP_403_FORBIDDEN)

#     try:
#         admin = User.objects.get(
#             user_id=user_id,
#             usertype__name__iexact='admin'
#         )
#     except User.DoesNotExist:
#         return Response({
#             'success': False,
#             'message': 'Admin not found'
#         }, status=status.HTTP_404_NOT_FOUND)

#     data = request.data.copy()

#     # Prevent changing protected fields
#     protected_fields = [
#         'user_id',
#         'usertype',
#         'parent',
#         'created_by',
#         'date_joined',
#     ]

#     for field in protected_fields:
#         data.pop(field, None)

#     # Hash password only when provided
#     password = data.get('userpass')

#     if password:
#         data['userpass'] = make_password(password)
#     else:
#         data.pop('userpass', None)

#     serializer = UserSerializer(
#         admin,
#         data=data,
#         partial=True
#     )

#     if serializer.is_valid():
#         updated_admin = serializer.save()

#         return Response({
#             'success': True,
#             'message': 'Admin updated successfully',
#             'user': UserSerializer(updated_admin).data
#         }, status=status.HTTP_200_OK)

#     return Response({
#         'success': False,
#         'errors': serializer.errors
#     }, status=status.HTTP_400_BAD_REQUEST)


# ---------- Admin / Superadmin updates any user ----------
@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def update_admin(request, user_id):

    # Check logged-in user's role
    if (
        not request.user.usertype
        or request.user.usertype.name.lower() not in ['admin', 'superadmin']
    ):
        return Response({
            'success': False,
            'message': 'Only admin or superadmin can update users'
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        user = User.objects.get(user_id=user_id)
    except User.DoesNotExist:
        return Response({
            'success': False,
            'message': 'User not found'
        }, status=status.HTTP_404_NOT_FOUND)

    # Prevent updating own role or protected fields
    data = request.data.copy()

    protected_fields = [
        'user_id',
        'usertype',
        'parent',
        'date_joined',
        'created_by',
    ]

    for field in protected_fields:
        data.pop(field, None)

    # Hash password only when provided
    password = data.get('userpass')

    if password:
        data['userpass'] = make_password(password)
    else:
        data.pop('userpass', None)

    serializer = UserSerializer(
        user,
        data=data,
        partial=True
    )

    if serializer.is_valid():
        updated_user = serializer.save()

        return Response({
            'success': True,
            'message': 'User updated successfully',
            'user': UserSerializer(updated_user).data
        }, status=status.HTTP_200_OK)

    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)

# ---------- Superadmin deletes multiple admins ----------

# @api_view(['DELETE'])
# @permission_classes([IsAuthenticated])
# def delete_admin(request):
#     # Check superadmin permission
#     if (
#         not request.user.usertype
#         or request.user.usertype.name.lower() != 'superadmin'
#     ):
#         return Response({
#             'success': False,
#             'message': 'Only superadmin can delete admins'
#         }, status=status.HTTP_403_FORBIDDEN)

#     admin_ids = request.data.get('user_ids', [])

#     if not isinstance(admin_ids, list) or not admin_ids:
#         return Response({
#             'success': False,
#             'message': 'Please provide admin IDs'
#         }, status=status.HTTP_400_BAD_REQUEST)

#     try:
#         admin_ids = list(set(int(user_id) for user_id in admin_ids))
#     except (ValueError, TypeError):
#         return Response({
#             'success': False,
#             'message': 'Invalid user IDs'
#         }, status=status.HTTP_400_BAD_REQUEST)

#     try:
#         with transaction.atomic():

#             admins = User.objects.filter(
#                 user_id__in=admin_ids,
#                 usertype__name__iexact='admin'
#             )

#             found_ids = list(
#                 admins.values_list('user_id', flat=True)
#             )

#             # Ensure every selected ID belongs to an admin
#             missing_ids = list(set(admin_ids) - set(found_ids))

#             if missing_ids:
#                 return Response({
#                     'success': False,
#                     'message': 'Some selected users are not admins or do not exist',
#                     'invalid_ids': missing_ids
#                 }, status=status.HTTP_400_BAD_REQUEST)

#             deleted_count = admins.count()

#             admins.delete()

#         return Response({
#             'success': True,
#             'message': f'{deleted_count} admin(s) deleted successfully',
#             'deleted_count': deleted_count,
#             'deleted_ids': found_ids
#         }, status=status.HTTP_200_OK)

#     except Exception as e:
#         return Response({
#             'success': False,
#             'message': 'Unable to delete admins',
#             'error': str(e)
#         }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



from django.db import transaction

@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_admin(request):

    # Check logged-in user's role
    if (
        not request.user.usertype
        or request.user.usertype.name.lower() not in ['admin', 'superadmin']
    ):
        return Response({
            'success': False,
            'message': 'Only admin or superadmin can delete users'
        }, status=status.HTTP_403_FORBIDDEN)

    user_ids = request.data.get('user_ids', [])

    if not isinstance(user_ids, list) or not user_ids:
        return Response({
            'success': False,
            'message': 'Please provide user IDs'
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        user_ids = list(set(int(user_id) for user_id in user_ids))
    except (ValueError, TypeError):
        return Response({
            'success': False,
            'message': 'Invalid user IDs'
        }, status=status.HTTP_400_BAD_REQUEST)

    # Prevent deleting the currently logged-in user
    if request.user.user_id in user_ids:
        return Response({
            'success': False,
            'message': 'You cannot delete your own account'
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        with transaction.atomic():

            users = User.objects.filter(user_id__in=user_ids)

            found_ids = list(
                users.values_list('user_id', flat=True)
            )

            # Validate all selected IDs
            missing_ids = list(set(user_ids) - set(found_ids))

            if missing_ids:
                return Response({
                    'success': False,
                    'message': 'Some users do not exist',
                    'invalid_ids': missing_ids
                }, status=status.HTTP_404_NOT_FOUND)

            deleted_count = users.count()

            users.delete()

        return Response({
            'success': True,
            'message': f'{deleted_count} user(s) deleted successfully',
            'deleted_count': deleted_count,
            'deleted_ids': found_ids
        }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            'success': False,
            'message': 'Unable to delete users',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
def get_all_users(request):
    type = request.Get.get("type","all")
    
    if type == "all":
        users = User.objects.exclude(usertype__name__iexect="superadmin")
    elif type == ["admin","client","customer"]:
        users = User.objects.filter(usertype__name__iexect=type)
    
    else:
        return Response({
            "Message":"Chose correct role"},status=400
        )
    
    paginator = PageNumberPagination()
    paginator.page_size = 10
    paginator.page_size_query_param = 'page_size'
    paginator.max_page_size = 100
    
    paginated_users = paginator.paginate_queryseta(users,request)
    
    serializer = UserSerializer(paginated_users,many=True)
    
    return Response({
        "success": True,
        "total_users": paginator.page.paginator.count,
        "total_pages": paginator.page.paginator.num_pages,
        "current_page": paginator.page.number,
        "next": paginator.get_next_link(),
        "previous": paginator.get_previous_link(),
        "users": serializer.data
    }, status=status.HTTP_200_OK)
          
        


"""
All machines	/superadmin/all-vending-machines/
Warehouse machines	?deploy_status=warehouse
Assigned to client	?deploy_status=Assign_to_client
Deployed machines	?deploy_status=deployed
Active machines	?status=active
Inactive machines	?status=inactive
Specific project	?project_id=1
Specific admin	?admin_id=2
Search machine	?search=VM-001
Page 2	?page=2
20 per page	?page_size=20
"""
    
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_all_vending_machines_superadmin(request):

    # Only superadmin can access
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != 'superadmin'
    ):
        return Response({
            'success': False,
            'message': 'Only superadmin can view all vending machines'
        }, status=status.HTTP_403_FORBIDDEN)
        
    # ==============================
    # MACHINE STATISTICS
    # ==============================

    all_machines = VendingMachine.objects.all()

    machine_stats = all_machines.aggregate(
        total_machines=Count('pk'),

        active_machines=Count(
            'pk',
            filter=Q(status='active')
        ),

        inactive_machines=Count(
            'pk',
            filter=Q(status='inactive')
        ),

        maintenance_machines=Count(
            'pk',
            filter=Q(status='maintenance')
        ),

        deployed_machines=Count(
            'pk',
            filter=Q(deploy_status='deployed')
        ),

        assigned_machines=Count(
            'pk',
            filter=Q(deploy_status='Assign_to_client')
        ),

        warehouse_machines=Count(
            'pk',
            filter=Q(deploy_status='warehouse')
        )
    )


    machines = VendingMachine.objects.select_related(
        'project',
        'owner',
        'created_by',
        'created_by__usertype'
    ).all().order_by('-created_at')

    # Filter by deployment status
    deploy_status = request.GET.get('deploy_status')
    if deploy_status:
        machines = machines.filter(deploy_status__iexact=deploy_status)

    # Filter by machine status
    machine_status = request.GET.get('status')
    if machine_status:
        machines = machines.filter(status__iexact=machine_status)

    # Filter by project ID
    project_id = request.GET.get('project_id')
    if project_id:
        machines = machines.filter(project__project_id=project_id)

    # Filter by admin ID
    admin_id = request.GET.get('admin_id')
    if admin_id:
        machines = machines.filter(
            created_by__user_id=admin_id,
            created_by__usertype__name__iexact='admin'
        )

    # Search by machine name or code
    search = request.GET.get('search')
    if search:
        machines = machines.filter(
            Q(machine_name__icontains=search) |
            Q(machine_code__icontains=search)
        )

    # Pagination
    paginator = PageNumberPagination()
    paginator.page_size = 10
    paginator.page_size_query_param = 'page_size'
    paginator.max_page_size = 100

    paginated_machines = paginator.paginate_queryset(
        machines, request
    )

    machine_list = []

    for machine in paginated_machines:
        machine_list.append({
            'id': machine.pk,
            'machine_name': machine.machine_name,
            'machine_code': machine.machine_code,

            'project': {
                'project_id': machine.project.project_id,
                'project_name': machine.project.project_name
            } if machine.project else None,

            'owner': {
                'user_id': machine.owner.user_id,
                'username': machine.owner.username
            } if machine.owner else None,

            'created_by': {
                'user_id': machine.created_by.user_id,
                'username': machine.created_by.username
            } if machine.created_by else None,

            'total_quantity': machine.total_quantity,
            'available_quantity': machine.available_quantity,
            'min_level_quantity': machine.min_level_quantity,
            'location': machine.location,
            'status': machine.status,
            'deploy_status': machine.deploy_status,
            'created_at': machine.created_at,
            'updated_at': machine.updated_at
        })

    return Response({
        'success': True,
        'machine_stats': machine_stats,
        'total_machines': paginator.page.paginator.count,
        'total_pages': paginator.page.paginator.num_pages,
        'current_page': paginator.page.number,
        'page_size': paginator.get_page_size(request),
        'next': paginator.get_next_link(),
        'previous': paginator.get_previous_link(),
        'filters': {
            'deploy_status': deploy_status,
            'status': machine_status,
            'project_id': project_id,
            'admin_id': admin_id,
            'search': search
        },
        'machines': machine_list
    }, status=status.HTTP_200_OK)
    
    








'''
Purpose	API endpoint
Get all users	superadmin/users/
Get admins	superadmin/users/?role=admin
Get clients	superadmin/users/?role=client
Get customers	superadmin/users/?role=customer
Search users	superadmin/users/?search=ali
Second page	superadmin/users/?page=2
20 users per page	superadmin/users/?page_size=20
Combined filters	superadmin/users/?role=admin&search=ali&page=1&page_size=10
'''
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_all_users_superadmin(request):

    # Only superadmin can access this API
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != 'superadmin'
    ):
        return Response({
            'success': False,
            'message': 'Only superadmin can view users'
        }, status=status.HTTP_403_FORBIDDEN)

    # Exclude all superadmin users
    users = User.objects.exclude(
        usertype__name__iexact='superadmin'
    ).select_related(
        'usertype', 'parent'
    ).order_by('-date_joined')

    # Filter by role
    role = request.GET.get('role')

    if role:
        allowed_roles = ['admin', 'client', 'customer']

        if role.lower() not in allowed_roles:
            return Response({
                'success': False,
                'message': 'Invalid role',
                'allowed_roles': allowed_roles
            }, status=status.HTTP_400_BAD_REQUEST)

        users = users.filter(usertype__name__iexact=role)

    # Search filter
    search = request.GET.get('search')

    if search:
        users = users.filter(
            Q(username__icontains=search) |
            Q(email__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search) |
            Q(phone_number__icontains=search)
        )

    # Pagination
    paginator = PageNumberPagination()
    paginator.page_size = 10
    paginator.page_size_query_param = 'page_size'
    paginator.max_page_size = 100

    paginated_users = paginator.paginate_queryset(users, request)

    user_list = []

    for user in paginated_users:
        user_list.append({
            'user_id': user.user_id,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'username': user.username,
            'email': user.email,
            'phone_number': user.phone_number,
            'address': user.address,
            'client_code': user.client_code,
            'image': user.image.url if user.image else None,
            'role': user.usertype.name if user.usertype else None,
            'parent': {
                'user_id': user.parent.user_id,
                'username': user.parent.username,
                'email': user.parent.email
            } if user.parent else None,
            'auth_provider': user.auth_provider,
            'date_joined': user.date_joined
        })

    return Response({
        'success': True,
        'message': 'Users retrieved successfully',
        'total_users': paginator.page.paginator.count,
        'total_pages': paginator.page.paginator.num_pages,
        'current_page': paginator.page.number,
        'page_size': paginator.get_page_size(request),
        'next': paginator.get_next_link(),
        'previous': paginator.get_previous_link(),
        'filters': {
            'role': role,
            'search': search
        },
        'users': user_list
    }, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_stats(request):
    # Only superadmin can access this API
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != 'superadmin'
    ):
        return Response({
            'success': False,
            'message': 'Only superadmin can view users'
        }, status=status.HTTP_403_FORBIDDEN)
    
    try:
        total_user = User.objects.count()
        total_machine = VendingMachine.objects.count()
        deployed_machines = VendingMachine.objects.filter(deploy_status="deployed").count()
        under_maintenance = VendingMachine.objects.filter(status="maintenance").count()
        
        return Response({
            "message":"stats fetched successfully",
            "total_users":total_user,
            "total_machines":total_machine,
            "deployed_machine":deployed_machines,
            "under_maintenance":under_maintenance
        },status=200)
    except Exception as e :
        return Response({
            "error":str(e)
        },status=400)   








# get all clients according to admin
# used for admin section also 
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_clients(request, user_id):


    # Only superadmin and admin can access this API
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() not in ["superadmin", "admin"]
    ):
        return Response({
            "success": False,
            "message": "Only superadmin and admin can view clients"
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        admin = User.objects.get(
            user_id=user_id,
            usertype__name__iexact="admin"
        )

        # Get clients belonging to this admin
        clients = User.objects.filter(
            parent=admin,
            usertype__name__iexact="client"
        ).select_related(
            "usertype", "parent"
        ).order_by("-date_joined")

        # Search
        search = request.GET.get("search", "").strip()

        if search:
            clients = clients.filter(
                Q(username__icontains=search) |
                Q(email__icontains=search) |
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(phone_number__icontains=search) |
                Q(client_code__icontains=search)
            )

        # Pagination
        paginator = PageNumberPagination()
        paginator.page_size = 10
        paginator.page_size_query_param = "page_size"
        paginator.max_page_size = 100

        paginated_clients = paginator.paginate_queryset(
            clients, request
        )

        client_list = []

        for client in paginated_clients:
            client_list.append({
                "user_id": client.user_id,
                "first_name": client.first_name,
                "last_name": client.last_name,
                "username": client.username,
                "email": client.email,
                "phone_number": client.phone_number,
                "address": client.address,
                "client_code": client.client_code,
                "image": client.image.url if client.image else None,
                "role": client.usertype.name if client.usertype else None,
                "parent": {
                    "user_id": client.parent.user_id,
                    "username": client.parent.username,
                    "email": client.parent.email
                } if client.parent else None,
                "auth_provider": client.auth_provider,
                "date_joined": client.date_joined
            })

        return Response({
            "success": True,
            "message": "Clients retrieved successfully",
            "admin_id": admin.user_id,
            "total_clients": paginator.page.paginator.count,
            "total_pages": paginator.page.paginator.num_pages,
            "current_page": paginator.page.number,
            "page_size": paginator.get_page_size(request),
            "next": paginator.get_next_link(),
            "previous": paginator.get_previous_link(),
            "filters": {
                "search": search
            },
            "clients": client_list
        }, status=status.HTTP_200_OK)

    except User.DoesNotExist:
        return Response({
            "success": False,
            "message": "Admin not found"
        }, status=status.HTTP_404_NOT_FOUND)



# get all clients according to admin
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_client_project(request, user_id):

    # Only superadmin can access this API
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != "superadmin"
    ):
        return Response({
            "success": False,
            "message": "Only superadmin can view projects"
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        # Check whether client exists
        client = User.objects.get(
            user_id=user_id,
            usertype__name__iexact="client"
        )

        # Get all projects assigned to this client
        projects = Project.objects.filter(
            assigned_to=client
        ).order_by("-created_at")

        # Search
        search = request.GET.get("search", "").strip()

        if search:
            search_filter = (
                Q(assigned_to__username__icontains=search) |
                Q(assigned_to__email__icontains=search) |
                Q(assigned_to__first_name__icontains=search) |
                Q(assigned_to__last_name__icontains=search)
            )

            # Automatically include Project text fields
            for field in Project._meta.get_fields():
                if (
                    getattr(field, "concrete", False) and
                    field.get_internal_type() in ["CharField", "TextField"]
                ):
                    search_filter |= Q(
                        **{f"{field.name}__icontains": search}
                    )

            projects = projects.filter(search_filter)

        # Pagination
        paginator = PageNumberPagination()
        paginator.page_size = 10
        paginator.page_size_query_param = "page_size"
        paginator.max_page_size = 100

        paginated_projects = paginator.paginate_queryset(
            projects, request
        )

        serializer = ProjectSerializer(
            paginated_projects,
            many=True
        )

        return Response({
            "success": True,
            "message": "Projects retrieved successfully",
            "client_id": client.user_id,
            "total_projects": paginator.page.paginator.count,
            "total_pages": paginator.page.paginator.num_pages,
            "current_page": paginator.page.number,
            "page_size": paginator.get_page_size(request),
            "next": paginator.get_next_link(),
            "previous": paginator.get_previous_link(),
            "filters": {
                "search": search
            },
            "projects": serializer.data
        }, status=status.HTTP_200_OK)

    except User.DoesNotExist:
        return Response({
            "success": False,
            "message": "Client not found"
        }, status=status.HTTP_404_NOT_FOUND)
        
        
        
        
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_vending_machine(request, project_id):

    # Only superadmin can access this API
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != "superadmin"
    ):
        return Response({
            "success": False,
            "message": "Only superadmin can view vending machines"
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        # Check whether project exists
        project = Project.objects.get(
            project_id=project_id
        )

        # Get machines belonging to this project
        machines = VendingMachine.objects.filter(
            project=project
        ).select_related(
            "project", "owner", "created_by"
        ).order_by("-created_at")

        # Search
        search = request.GET.get("search", "").strip()

        if search:
            machines = machines.filter(
                Q(machine_name__icontains=search) |
                Q(machine_code__icontains=search) |
                Q(location__icontains=search) |
                Q(status__icontains=search) |
                Q(deploy_status__icontains=search) |
                Q(owner__username__icontains=search) |
                Q(owner__email__icontains=search)
            )

        # Optional status filter
        status_filter = request.GET.get("status")

        if status_filter:
            machines = machines.filter(
                status__iexact=status_filter
            )

        # Optional deployment status filter
        deploy_status = request.GET.get("deploy_status")

        if deploy_status:
            machines = machines.filter(
                deploy_status__iexact=deploy_status
            )

        # Pagination
        paginator = PageNumberPagination()
        paginator.page_size = 10
        paginator.page_size_query_param = "page_size"
        paginator.max_page_size = 100

        paginated_machines = paginator.paginate_queryset(
            machines, request
        )

        machine_list = []

        for machine in paginated_machines:
            machine_list.append({
                "machine_id": machine.pk,
                "machine_name": machine.machine_name,
                "machine_code": machine.machine_code,
                "project": {
                    "project_id": machine.project.project_id,
                    "project_name": str(machine.project)
                } if machine.project else None,
                "owner": {
                    "user_id": machine.owner.user_id,
                    "username": machine.owner.username,
                    "email": machine.owner.email
                } if machine.owner else None,
                "total_quantity": machine.total_quantity,
                "available_quantity": machine.available_quantity,
                "min_level_quantity": machine.min_level_quantity,
                "location": machine.location,
                "status": machine.status,
                "deploy_status": machine.deploy_status,
                "created_by": {
                    "user_id": machine.created_by.user_id,
                    "username": machine.created_by.username
                } if machine.created_by else None,
                "created_at": machine.created_at,
                "updated_at": machine.updated_at
            })

        return Response({
            "success": True,
            "message": "Vending machines retrieved successfully",
            "project_id": project.project_id,
            "total_machines": paginator.page.paginator.count,
            "total_pages": paginator.page.paginator.num_pages,
            "current_page": paginator.page.number,
            "page_size": paginator.get_page_size(request),
            "next": paginator.get_next_link(),
            "previous": paginator.get_previous_link(),
            "filters": {
                "search": search,
                "status": status_filter,
                "deploy_status": deploy_status
            },
            "machines": machine_list
        }, status=status.HTTP_200_OK)

    except Project.DoesNotExist:
        return Response({
            "success": False,
            "message": "Project not found"
        }, status=status.HTTP_404_NOT_FOUND)
            
    
    
    

# ==================================================================================
# ADMIN SECTION
# ==================================================================================

# -------------admin create client -------------
@api_view(['POST'])
def create_client(request):

    try:
        role = UserType.objects.get(name__iexact='client')
        print("role:",role)
    except UserType.DoesNotExist:
        return Response({
            'message': 'Client role not found'
        }, status=status.HTTP_404_NOT_FOUND)

    # Generate unique 6-digit client code
    while True:
        client_code = random.randint(100000, 999999)

        if not User.objects.filter(client_code=client_code).exists():
            break

    data = request.data.copy()

    data['client_code'] = client_code
    data['usertype'] = role.usertype_id
    data['parent'] = data.get('created_by')
    data['userpass'] = make_password(data.get('userpass'))

    serializer = UserSerializer(data=data)

    if serializer.is_valid():
        user = serializer.save()

        return Response({
            'message': 'Client Created Successfully',
            'user': UserSerializer(user).data,
            'client_code': format_client_code(user.client_code)
        }, status=status.HTTP_201_CREATED)

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )
    



# admin create project and at the time creation can assign to client at the time of creation 
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_project(request):

    # Only admin can create project
    if not request.user.usertype or request.user.usertype.name.lower() != 'admin':
        return Response({
            'success': False,
            'message': 'Only admin can create projects'
        }, status=status.HTTP_403_FORBIDDEN)

    data = request.data.copy()

    # Admin ID automatically assigned as project owner
    data['user'] = request.user.user_id

    # Validate assigned client if provided
    assigned_to = data.get('assigned_to')

    if assigned_to:
        try:
            client = User.objects.get(
                user_id=assigned_to,
                usertype__name__iexact='client'
            )
        except User.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Invalid client ID'
            }, status=status.HTTP_400_BAD_REQUEST)

    serializer = ProjectSerializer(data=data)

    if serializer.is_valid():
        project = serializer.save()

        return Response({
            'success': True,
            'message': 'Project created successfully',
            'project': {
                'project_id': project.project_id,
                'project_name': project.project_name,
                'project_address': project.project_address,
                'admin_id': project.user.user_id,
                'assigned_client_id': project.assigned_to.user_id if project.assigned_to else None,
                'deployed_status': project.deployed_status,
                'created_at': project.created_at
            }
        }, status=status.HTTP_201_CREATED)

    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)
    
    
# admin later assign project to a client
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def assign_project_to_client(request):
    
    # Only admin can assign projects
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != 'admin'
    ):
        return Response({
            'success': False,
            'message': 'Only admin can assign projects to clients'
        }, status=status.HTTP_403_FORBIDDEN)

    project_id = request.data.get('project_id')
    client_id = request.data.get('client_id')

    if not project_id or not client_id:
        return Response({
            'success': False,
            'message': 'Project ID and Client ID are required'
        }, status=status.HTTP_400_BAD_REQUEST)

    # Get project
    try:
        project = Project.objects.get(
            project_id=project_id,
            user=request.user
        )
    except Project.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Project not found or does not belong to you'
        }, status=status.HTTP_404_NOT_FOUND)

    # Get client
    try:
        client = User.objects.get(
            user_id=client_id,
            usertype__name__iexact='client'
        )
    except User.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Client not found'
        }, status=status.HTTP_404_NOT_FOUND)

    # Assign client to project
    project.assigned_to = client
    project.save(update_fields=['assigned_to'])

    return Response({
        'success': True,
        'message': 'Project assigned to client successfully',
        'project': {
            'project_id': project.project_id,
            'project_name': project.project_name,
            'admin_id': project.user.user_id,
            'client_id': client.user_id,
            'client_name': client.username,
            'client_code': format_client_code(client.client_code)
        }
    }, status=status.HTTP_200_OK)



# admin create vending machine and later add it project or time of creation can be
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_vending_machine(request):

    # Only admin can create
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != 'admin'
    ):
        return Response({
            'success': False,
            'message': 'Only admin can create vending machines'
        }, status=status.HTTP_403_FORBIDDEN)

    data = request.data.copy()

    # Optional project assignment
    project_id = data.get('project_id') or data.get('project')

    if project_id:
        try:
            project = Project.objects.get(
                project_id=project_id,
                user=request.user
            )
            data['project'] = project.project_id
            data['deploy_status'] = 'Assign_to_client'

        except Project.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Invalid project ID'
            }, status=status.HTTP_404_NOT_FOUND)

    else:
        data['project'] = None
        data['deploy_status'] = 'warehouse'

    data.pop('project_id', None)

    # Backend controlled fields
    data['created_by'] = request.user.user_id
    data['owner'] = None
    data['status'] = 'inactive'

    serializer = VendingMachineSerializer(data=data)

    if serializer.is_valid():
        machine = serializer.save()

        return Response({
            'success': True,
            'message': 'Vending machine created successfully',
            'machine': {
                'id': machine.pk,
                'machine_name': machine.machine_name,
                'machine_code': machine.machine_code,
                'project': machine.project.project_id if machine.project else None,
                'created_by': machine.created_by.user_id,
                'owner': None,
                'total_quantity': machine.total_quantity,
                'available_quantity': machine.available_quantity,
                'min_level_quantity': machine.min_level_quantity,
                'status': machine.status,
                'deploy_status': machine.deploy_status,
                'location': machine.location
            }
        }, status=status.HTTP_201_CREATED)

    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)






# Admin update vending machine
@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def update_vending_machine(request, machine_id):

    # Only admin can update
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != 'admin'
    ):
        return Response({
            'success': False,
            'message': 'Only admin can update vending machines'
        }, status=status.HTTP_403_FORBIDDEN)

    # Get machine created by this admin
    try:
        machine = VendingMachine.objects.get(
            pk=machine_id,
            created_by=request.user
        )
    except VendingMachine.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Vending machine not found'
        }, status=status.HTTP_404_NOT_FOUND)

    data = request.data.copy()

    # Optional project assignment / removal
    if 'project_id' in data or 'project' in data:

        project_id = data.get('project_id') or data.get('project')

        if project_id:
            try:
                project = Project.objects.get(
                    project_id=project_id,
                    user=request.user
                )

                data['project'] = project.project_id
                data['deploy_status'] = 'Assign_to_client'

            except Project.DoesNotExist:
                return Response({
                    'success': False,
                    'message': 'Invalid project ID'
                }, status=status.HTTP_404_NOT_FOUND)

        else:
            data['project'] = None
            data['deploy_status'] = 'warehouse'

        data.pop('project_id', None)

    # Protect backend-controlled fields
    data.pop('id', None)
    data.pop('created_by', None)
    data.pop('owner', None)

    serializer = VendingMachineSerializer(
        machine,
        data=data,
        partial=True
    )

    if serializer.is_valid():
        updated_machine = serializer.save()

        return Response({
            'success': True,
            'message': 'Vending machine updated successfully',
            'machine': {
                'id': updated_machine.pk,
                'machine_name': updated_machine.machine_name,
                'machine_code': updated_machine.machine_code,
                'project': (
                    updated_machine.project.project_id
                    if updated_machine.project else None
                ),
                'created_by': (
                    updated_machine.created_by.user_id
                    if updated_machine.created_by else None
                ),
                'owner': (
                    updated_machine.owner.user_id
                    if updated_machine.owner else None
                ),
                'total_quantity': updated_machine.total_quantity,
                'available_quantity': updated_machine.available_quantity,
                'min_level_quantity': updated_machine.min_level_quantity,
                'status': updated_machine.status,
                'deploy_status': updated_machine.deploy_status,
                'location': updated_machine.location
            }
        }, status=status.HTTP_200_OK)

    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)







# Admin delete vending machine
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_vending_machine(request, machine_id):

    # Only admin can delete
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != 'admin'
    ):
        return Response({
            'success': False,
            'message': 'Only admin can delete vending machines'
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        machine = VendingMachine.objects.get(
            pk=machine_id,
            created_by=request.user
        )
    except VendingMachine.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Vending machine not found'
        }, status=status.HTTP_404_NOT_FOUND)

    machine_name = machine.machine_name
    machine_id = machine.pk

    machine.delete()

    return Response({
        'success': True,
        'message': f'Vending machine {machine_name} deleted successfully',
        'deleted_machine_id': machine_id
    }, status=status.HTTP_200_OK)


# add available vending machine in a project 
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def assign_machines_to_project(request):

    # Only admin can assign machines
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != 'admin'
    ):
        return Response({
            'success': False,
            'message': 'Only admin can assign machines to a project'
        }, status=status.HTTP_403_FORBIDDEN)

    project_id = request.data.get('project_id')
    machine_ids = request.data.get('machine_ids')

    # Validate project ID
    if not project_id:
        return Response({
            'success': False,
            'message': 'Project ID is required'
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        project = Project.objects.get(
            project_id=project_id,
            user=request.user
        )
    except Project.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Project not found'
        }, status=status.HTTP_404_NOT_FOUND)

    # Validate machine IDs
    if not isinstance(machine_ids, list) or not machine_ids:
        return Response({
            'success': False,
            'message': 'Please provide a list of machine IDs'
        }, status=status.HTTP_400_BAD_REQUEST)

    # Get only unassigned machines
    machines = VendingMachine.objects.filter(
        pk__in=machine_ids,
        project__isnull=True
    )

    found_ids = set(machines.values_list('pk', flat=True))
    requested_ids = set(machine_ids)

    invalid_ids = requested_ids - found_ids

    if invalid_ids:
        return Response({
            'success': False,
            'message': 'Some machines do not exist or are already assigned to a project',
            'invalid_machine_ids': list(invalid_ids)
        }, status=status.HTTP_400_BAD_REQUEST)

    # Assign all machines to project
    updated_count = machines.update(
    project=project,
    deploy_status='Assign_to_client'
)

    return Response({
        'success': True,
        'message': f'{updated_count} machines assigned to project successfully',
        'project': {
            'project_id': project.project_id,
            'project_name': project.project_name
        },
        'total_assigned': updated_count
    }, status=status.HTTP_200_OK)




# list of machines
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_admin_vending_machines(request):

    # Only admin can access
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != 'admin'
    ):
        return Response({
            'success': False,
            'message': 'Only admin can view their vending machines'
        }, status=status.HTTP_403_FORBIDDEN)

    machines = VendingMachine.objects.filter(
        created_by=request.user
    ).select_related(
        'project', 'owner', 'created_by'
    ).order_by('-created_at')

    # Pagination
    paginator = PageNumberPagination()
    paginator.page_size = 10
    paginator.page_size_query_param = 'page_size'
    paginator.max_page_size = 100

    paginated_machines = paginator.paginate_queryset(
        machines, request
    )

    machine_list = []

    for machine in paginated_machines:
        machine_list.append({
            'id': machine.pk,
            'machine_name': machine.machine_name,
            'machine_code': machine.machine_code,
            'project': {
                'project_id': machine.project.project_id,
                'project_name': machine.project.project_name
            } if machine.project else None,
            'owner': machine.owner.user_id if machine.owner else None,
            'total_quantity': machine.total_quantity,
            'available_quantity': machine.available_quantity,
            'min_level_quantity': machine.min_level_quantity,
            'location': machine.location,
            'status': machine.status,
            'deploy_status': machine.deploy_status,
            'created_at': machine.created_at,
            'updated_at': machine.updated_at
        })

    return Response({
        'success': True,
        'total_machines': paginator.page.paginator.count,
        'total_pages': paginator.page.paginator.num_pages,
        'current_page': paginator.page.number,
        'page_size': paginator.get_page_size(request),
        'next': paginator.get_next_link(),
        'previous': paginator.get_previous_link(),
        'machines': machine_list
    }, status=status.HTTP_200_OK)



# Admin Dashboard Stats
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_admin_stats(request):

    # Only admin can access
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != 'admin'
    ):
        return Response({
            'success': False,
            'message': 'Only admin can view their dashboard stats'
        }, status=status.HTTP_403_FORBIDDEN)

    # Total clients created by this admin
    total_clients = User.objects.filter(
        parent=request.user,
        usertype__name__iexact='client'
    ).count()

    # Total machines created by this admin
    total_machines = VendingMachine.objects.filter(
        created_by=request.user
    ).count()

    # Total projects created by this admin
    total_projects = Project.objects.filter(
        user=request.user
    ).count()

    return Response({
        'success': True,
        'message': 'Admin stats fetched successfully',
        'stats': {
            'total_clients': total_clients,
            'total_machines': total_machines,
            'total_projects': total_projects
        }
    }, status=status.HTTP_200_OK)




# get all project of admin or by giving client id specfic client project
# @api_view(['GET'])
# @permission_classes([IsAuthenticated])
# def get_projects(request):

#     # Only admin can access
#     if (
#         not request.user.usertype or
#         request.user.usertype.name.lower() != 'admin'
#     ):
#         return Response({
#             'success': False,
#             'message': 'Only admin can view their projects'
#         }, status=status.HTTP_403_FORBIDDEN)

#     client_id = request.GET.get("client_id")

#     if client_id:
#         try:
#             # Check whether client belongs to this admin
#             client = User.objects.get(
#                 user_id=client_id,
#                 parent=request.user,
#                 usertype__name__iexact="client"
#             )

#             projects = Project.objects.filter(
#                 assigned_to=client
#             ).order_by("-created_at")

#         except User.DoesNotExist:
#             return Response({
#                 "success": False,
#                 "message": "Client not found or does not belong to you"
#             }, status=status.HTTP_404_NOT_FOUND)

#     else:
#         # Get all projects created by this admin
#         projects = Project.objects.filter(
#             user=request.user
#         ).order_by("-created_at")

#     serializer = ProjectSerializer(projects, many=True)

#     return Response({
#         "success": True,
#         "message": "Projects fetched successfully",
#         "total_projects": projects.count(),
#         "projects": serializer.data
#     }, status=status.HTTP_200_OK)
    
# @api_view(['GET'])
# @permission_classes([IsAuthenticated])
# def get_projects(request):

#     # Only admin can access
#     if (
#         not request.user.usertype or
#         request.user.usertype.name.lower() != 'admin'
#     ):
#         return Response({
#             'success': False,
#             'message': 'Only admin can view their projects'
#         }, status=status.HTTP_403_FORBIDDEN)

#     client_id = request.GET.get("client_id")

#     # Client filtering
#     if client_id:
#         try:
#             client = User.objects.get(
#                 user_id=client_id,
#                 parent=request.user,
#                 usertype__name__iexact="client"
#             )

#             projects = Project.objects.filter(
#                 assigned_to=client
#             )

#         except User.DoesNotExist:
#             return Response({
#                 "success": False,
#                 "message": "Client not found or does not belong to you"
#             }, status=status.HTTP_404_NOT_FOUND)

#     else:
#         projects = Project.objects.filter(
#             user=request.user
#         )

#     # Search
#     search = request.GET.get("search", "").strip()

#     if search:
#         projects = projects.filter(
#             Q(project_name__icontains=search) |
#             Q(project_address__icontains=search)
#         )

#     # Ordering
#     projects = projects.order_by("-created_at")

#     # Pagination
#     paginator = PageNumberPagination()
#     paginator.page_size = 10
#     paginator.page_size_query_param = "page_size"
#     paginator.max_page_size = 100

#     paginated_projects = paginator.paginate_queryset(
#         projects,
#         request
#     )

#     serializer = ProjectSerializer(
#         paginated_projects,
#         many=True
#     )

#     return Response({
#         "success": True,
#         "message": "Projects fetched successfully",
#         "total_projects": paginator.page.paginator.count,
#         "total_pages": paginator.page.paginator.num_pages,
#         "current_page": paginator.page.number,
#         "page_size": paginator.get_page_size(request),
#         "next": paginator.get_next_link(),
#         "previous": paginator.get_previous_link(),
#         "filters": {
#             "client_id": client_id,
#             "search": search
#         },
#         "projects": serializer.data
#     }, status=status.HTTP_200_OK)



@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_projects(request):

    # Only admin can access
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != 'admin'
    ):
        return Response({
            'success': False,
            'message': 'Only admin can view their projects'
        }, status=status.HTTP_403_FORBIDDEN)

    client_id = request.GET.get("client_id")

    if client_id:
        try:
            client = User.objects.get(
                user_id=client_id,
                parent=request.user,
                usertype__name__iexact="client"
            )

            projects = Project.objects.filter(
                assigned_to=client,
                user=request.user
            )

        except User.DoesNotExist:
            return Response({
                "success": False,
                "message": "Client not found or does not belong to you"
            }, status=status.HTTP_404_NOT_FOUND)

    else:
        projects = Project.objects.filter(
            user=request.user
        )

    # Optimize assigned user retrieval
    projects = projects.select_related("assigned_to")

    # Search
    search = request.GET.get("search", "").strip()

    if search:
        projects = projects.filter(
            Q(project_name__icontains=search) |
            Q(project_address__icontains=search)
        )

    # Ordering
    projects = projects.order_by("-created_at")

    # Pagination
    paginator = PageNumberPagination()
    paginator.page_size = 10
    paginator.page_size_query_param = "page_size"
    paginator.max_page_size = 100

    paginated_projects = paginator.paginate_queryset(
        projects,
        request
    )

    serializer = ProjectSerializer(
        paginated_projects,
        many=True
    )

    return Response({
        "success": True,
        "message": "Projects fetched successfully",
        "total_projects": paginator.page.paginator.count,
        "total_pages": paginator.page.paginator.num_pages,
        "current_page": paginator.page.number,
        "page_size": paginator.get_page_size(request),
        "next": paginator.get_next_link(),
        "previous": paginator.get_previous_link(),
        "filters": {
            "client_id": client_id,
            "search": search
        },
        "projects": serializer.data
    }, status=status.HTTP_200_OK)





@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_vending_machines(request):

    # Only admin can access
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != 'admin'
    ):
        return Response({
            'success': False,
            'message': 'Only admin can view their vending machines'
        }, status=status.HTTP_403_FORBIDDEN)

    project_id = request.GET.get("project_id")

    # Base queryset
    if project_id:

        try:
            # Verify project belongs to logged-in admin
            project = Project.objects.get(
                project_id=project_id,
                user=request.user
            )

        except Project.DoesNotExist:
            return Response({
                "success": False,
                "message": "Project not found or does not belong to you"
            }, status=status.HTTP_404_NOT_FOUND)

        # Get machines of selected project
        machines = VendingMachine.objects.filter(
            project=project,
            created_by=request.user
        )

    else:
        # Get all machines created by logged-in admin
        machines = VendingMachine.objects.filter(
            created_by=request.user
        )

    # Optimize related objects
    machines = machines.select_related(
        "project",
        "owner",
        "created_by"
    )

    # Search
    search = request.GET.get("search", "").strip()

    if search:
        machines = machines.filter(
            Q(machine_name__icontains=search) |
            Q(machine_code__icontains=search) |
            Q(location__icontains=search) |
            Q(status__icontains=search) |
            Q(deploy_status__icontains=search) |
            Q(owner__username__icontains=search) |
            Q(owner__email__icontains=search)
        )

    # Optional status filters
    status_filter = request.GET.get("status")
    if status_filter:
        machines = machines.filter(
            status__iexact=status_filter
        )

    deploy_status = request.GET.get("deploy_status")
    if deploy_status:
        machines = machines.filter(
            deploy_status__iexact=deploy_status
        )

    # Ordering
    machines = machines.order_by("-created_at")

    # Pagination
    paginator = PageNumberPagination()
    paginator.page_size = 10
    paginator.page_size_query_param = "page_size"
    paginator.max_page_size = 100

    paginated_machines = paginator.paginate_queryset(
        machines,
        request
    )

    # Serializer
    serializer = VendingMachineSerializer(
        paginated_machines,
        many=True
    )

    return Response({
        "success": True,
        "message": "Vending machines fetched successfully",

        "project_id": project_id,

        "total_machines": paginator.page.paginator.count,
        "total_pages": paginator.page.paginator.num_pages,
        "current_page": paginator.page.number,
        "page_size": paginator.get_page_size(request),

        "next": paginator.get_next_link(),
        "previous": paginator.get_previous_link(),

        "filters": {
            "project_id": project_id,
            "search": search,
            "status": status_filter,
            "deploy_status": deploy_status
        },

        "machines": serializer.data

    }, status=status.HTTP_200_OK)



# ==================================================================================
# CUSTOMER SECTION
# ================================================================================== 

# --- customer register by itself
@api_view(['POST'])
def create_customer(request):

    try:
        role = UserType.objects.get(name__iexact='customer')
    except UserType.DoesNotExist:
        return Response({
            'message': 'Customer role not found'
        }, status=status.HTTP_404_NOT_FOUND)

    data = request.data.copy()

    data['usertype'] = role.usertype_id
    data['parent'] = None
    data['userpass'] = make_password(data.get('userpass'))

    serializer = UserSerializer(data=data)

    if serializer.is_valid():
        user = serializer.save()

        return Response({
            'message': 'Customer Registered Successfully',
            'user': UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )
    
    
    # 


    
    
# Client dashboard stats
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_client_dashboard_stats(request):

    # Only client can access
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != 'client'
    ):
        return Response({
            'success': False,
            'message': 'Only clients can view dashboard statistics'
        }, status=status.HTTP_403_FORBIDDEN)

    # Get client's assigned projects
    projects = Project.objects.filter(
        assigned_to=request.user
    )

    # Get machines belonging to client's projects
    machines = VendingMachine.objects.filter(
        project__in=projects
    )

    # Project count
    total_projects = projects.count()

    # Machine statistics
    machine_stats = machines.aggregate(
        total_machines=Count('pk'),
        active_machines=Count(
            'pk',
            filter=Q(status='active')
        ),
        inactive_machines=Count(
            'pk',
            filter=Q(status='inactive')
        ),
        maintenance_machines=Count(
            'pk',
            filter=Q(status='maintenance')
        )
    )

    return Response({
        'success': True,
        'message': 'Client dashboard statistics retrieved successfully',
        'stats': {
            'total_projects': total_projects,
            'total_machines': machine_stats['total_machines'],
            'active_machines': machine_stats['active_machines'],
            'inactive_machines': machine_stats['inactive_machines'],
            'maintenance_machines': machine_stats['maintenance_machines']
        }
    }, status=status.HTTP_200_OK)

    
    
    
    
    # Client get all assigned projects
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_client_projects(request):

    # Only client can access
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != 'client'
    ):
        return Response({
            'success': False,
            'message': 'Only clients can view their projects'
        }, status=status.HTTP_403_FORBIDDEN)

    search = request.query_params.get('search', '').strip()

    # Get client's assigned projects
    projects = Project.objects.filter(
        assigned_to=request.user
    ).select_related('assigned_to').order_by('-project_id')

    # Search projects
    if search:
        projects = projects.filter(
            Q(project_name__icontains=search) |
            Q(project_address__icontains=search)
        )

    # Pagination
    page = int(request.query_params.get('page', 1))
    page_size = min(
        int(request.query_params.get('page_size', 10)),
        100
    )

    paginator = Paginator(projects, page_size)
    page_obj = paginator.get_page(page)

    serializer = ProjectSerializer(
        page_obj.object_list,
        many=True
    )

    return Response({
        'success': True,
        'message': 'Client projects retrieved successfully',
        'total_projects': paginator.count,
        'total_pages': paginator.num_pages,
        'current_page': page_obj.number,
        'projects': serializer.data
    }, status=status.HTTP_200_OK)






# Client get machines of a specific project
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_client_project_machines(request, project_id):

    # Only client can access
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != 'client'
    ):
        return Response({
            'success': False,
            'message': 'Only clients can view project machines'
        }, status=status.HTTP_403_FORBIDDEN)

    # Validate project belongs to logged-in client
    try:
        project = Project.objects.get(
            project_id=project_id,
            assigned_to=request.user
        )
    except Project.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Project not found or not assigned to this client'
        }, status=status.HTTP_404_NOT_FOUND)

    search = request.query_params.get('search', '').strip()

    # Get project machines
    machines = VendingMachine.objects.filter(
        project=project
    ).select_related(
        'project',
        'owner',
        'created_by'
    ).order_by('-pk')

    # Search machines
    if search:
        machines = machines.filter(
            Q(machine_name__icontains=search) |
            Q(machine_code__icontains=search) |
            Q(location__icontains=search) |
            Q(status__icontains=search) |
            Q(deploy_status__icontains=search)
        )

    # Pagination
    page = int(request.query_params.get('page', 1))
    page_size = min(
        int(request.query_params.get('page_size', 10)),
        100
    )

    paginator = Paginator(machines, page_size)
    page_obj = paginator.get_page(page)

    serializer = VendingMachineSerializer(
        page_obj.object_list,
        many=True
    )

    return Response({
        'success': True,
        'message': 'Project machines retrieved successfully',
        'project': {
            'project_id': project.project_id,
            'project_name': project.project_name
        },
        'total_machines': paginator.count,
        'total_pages': paginator.num_pages,
        'current_page': page_obj.number,
        'machines': serializer.data
    }, status=status.HTTP_200_OK)



# Client get all vending machines across assigned projects
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_client_all_machines(request):

    # Only client can access
    if (
        not request.user.usertype or
        request.user.usertype.name.lower() != 'client'
    ):
        return Response({
            'success': False,
            'message': 'Only clients can view their vending machines'
        }, status=status.HTTP_403_FORBIDDEN)

    search = request.query_params.get('search', '').strip()

    # Get all projects assigned to this client
    projects = Project.objects.filter(
        assigned_to=request.user
    )

    # Get all machines belonging to those projects
    machines = VendingMachine.objects.filter(
        project__in=projects
    ).select_related(
        'project',
        'owner',
        'created_by'
    ).order_by('-pk')

    # Search machines
    if search:
        machines = machines.filter(
            Q(machine_name__icontains=search) |
            Q(machine_code__icontains=search) |
            Q(location__icontains=search) |
            Q(status__icontains=search) |
            Q(deploy_status__icontains=search) |
            Q(project__project_name__icontains=search)
        )

    # Pagination
    page = int(request.query_params.get('page', 1))
    page_size = min(
        int(request.query_params.get('page_size', 10)),
        100
    )

    paginator = Paginator(machines, page_size)
    page_obj = paginator.get_page(page)

    serializer = VendingMachineSerializer(
        page_obj.object_list,
        many=True
    )

    return Response({
        'success': True,
        'message': 'Client vending machines retrieved successfully',
        'total_machines': paginator.count,
        'total_pages': paginator.num_pages,
        'current_page': page_obj.number,
        'machines': serializer.data
    }, status=status.HTTP_200_OK)










# --------- customer link to the client by this api  -----
@api_view(['POST'])
def link_client_code(request):

    customer_id = request.data.get('customer_id')
    client_code = parse_client_code(
        request.data.get('client_code')
    )

    if not customer_id or client_code is None:
        return Response({
            'success': False,
            'message': 'Customer ID and valid 6-digit client code are required'
        }, status=status.HTTP_400_BAD_REQUEST)

    try:
        customer = User.objects.get(
            user_id=customer_id,
            usertype__name__iexact='customer'
        )
    except User.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Customer not found'
        }, status=status.HTTP_404_NOT_FOUND)

    try:
        client = User.objects.get(
            client_code=client_code,
            usertype__name__iexact='client'
        )
    except User.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Invalid client code'
        }, status=status.HTTP_404_NOT_FOUND)

    # Assign client as customer parent
    customer.parent = client
    customer.save(update_fields=['parent'])

    return Response({
        'success': True,
        'message': 'Client linked successfully',
        'customer': {
            'user_id': customer.user_id,
            'username': customer.username,
            'parent_id': client.user_id,
            'parent_name': client.username,
            'client_code': format_client_code(client.client_code)
        }
    }, status=status.HTTP_200_OK)
    
    


