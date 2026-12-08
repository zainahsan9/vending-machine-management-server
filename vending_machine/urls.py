from django.urls import path
from . import views

urlpatterns = [
    path("create/admin/",views.create_admin,name="create admin"),
    path("create/client/",views.create_client,name="create client"),
    path("register/customer/",views.create_customer,name="customer register"),
    path("login/",views.login,name="login"),
    path("logout/",views.logout,name="logout"),
    path(
    'token/refresh/',
    views.refresh_access_token,
    name='refresh_access_token'
),
    path("custome/link/client/code/",views.link_client_code,name="customer link to client"),
    path("admin/create/project/",views.create_project,name="admin create project"),
    path("assign/project/",views.assign_project_to_client,name="admin assign project to client"),
    path("create/vending/machine/",views.create_vending_machine,name="create vending machine"),
    path('assign/machines/to/project/',views.assign_machines_to_project,name="assing machine into a project"),
    path('admin/vending/machines/',views.get_admin_vending_machines,name='get_admin_vending_machines'),
    path(
    'superadmin/all-vending-machines/',
    views.get_all_vending_machines_superadmin,
    name='get_all_vending_machines_superadmin'
),
    path(
    'superadmin/users/',
    views.get_all_users_superadmin,
    name='get_all_users_superadmin'
),
path("superadmin/get/stats/",views.get_stats,name="User and machine stats for superadmin"),
path(
    'update/admin/<int:user_id>/',
    views.update_admin,
    name='update_admin'
),
path(
    'delete/admin/',
    views.delete_admin,
    name='delete_admin'
),

path(
    "admin/<int:user_id>/clients/",
    views.get_clients,
    name="get_clients"
),
path("client/<int:user_id>/projects/",views.get_client_project,name="get_projects"),
path("project/<int:project_id>/machines/",views.get_vending_machine,name="get_vending_machine"),
path("admin/dashboard/stats/", views.get_admin_stats,name="get_admin_stats"),
path("admin/client/projects/",views.get_projects,name="admin projects or specefic client project if id is given"),
path(
    'admin/vending-machines/',
    views.get_vending_machines,
    name='get_vending_machines'
),

path(
    'admin/vending-machines/<int:machine_id>/update/',
    views.update_vending_machine,
    name='update_vending_machine'
),

path(
    'admin/vending-machines/<int:machine_id>/delete/',
    views.delete_vending_machine,
    name='delete_vending_machine'
),

path(
    'client/dashboard/stats/',
    views.get_client_dashboard_stats,
    name='get_client_dashboard_stats'
),

path(
    'client/projects/',
    views.get_client_projects,
    name='get_client_projects'
),

path(
    'client/projects/<int:project_id>/machines/',
    views.get_client_project_machines,
    name='get_client_project_machines'
),

path(
    'client/machines/',
    views.get_client_all_machines,
    name='get_client_all_machines'
),

]
