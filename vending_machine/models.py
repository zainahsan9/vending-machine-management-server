from django.db import models
from django.utils import timezone
import uuid
from cloudinary.models import CloudinaryField


class UserType(models.Model):
    usertype_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'usertype'

    def __str__(self):
        return self.name


class User(models.Model):
    user_id = models.AutoField(primary_key=True)
    first_name = models.CharField(max_length=100, blank=True, null=True)
    last_name = models.CharField(max_length=100, blank=True, null=True)
    username = models.CharField(max_length=150, unique=True)
    userpass = models.CharField(max_length=255, default='')
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    client_code = models.IntegerField(max_length=6, null=True, blank=True)
    image = CloudinaryField('image', db_column='icon', blank=True, null=True)
    usertype = models.ForeignKey(UserType, on_delete=models.SET_NULL, null=True)
    date_joined = models.DateTimeField(default=timezone.now)
    firebase_uid = models.CharField(max_length=128, null=True, blank=True)
    auth_provider = models.CharField(max_length=30, default='local')
    password_must_change = models.BooleanField(default=False)


    parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='children'
    )
    @property
    def is_authenticated(self):
        return True

    class Meta:
        db_table = 'user'




class Project(models.Model):
 
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
    ]
 
    project_id = models.AutoField(primary_key=True)
    project_name = models.CharField(max_length=150)
    project_address = models.TextField(blank=True, null=True)
 
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='projects'
    )
 
    assigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_projects'
    )
 
    created_at = models.DateTimeField(auto_now_add=True)
 
    deployed_status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='inactive'
    )
 
    class Meta:
        db_table = 'project'
 
    def __str__(self):
        return self.project_name
    
    
    
    
class VendingMachine(models.Model):

    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('maintenance', 'Maintenance'),
    ]
    
    DEPLOY_STATUS = [
        ('warehouse','Warehouse'),
        ('Assign_to_client','Assignen To Client'),
        ('deployed','Deployed')
    ]

    machine_name = models.CharField(max_length=150)

    machine_code = models.CharField(
        max_length=50,
        unique=True
    )

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='machines'
        
    )

    owner = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='owned_machines'
    )


    total_quantity = models.PositiveIntegerField(default=0)

    available_quantity = models.PositiveIntegerField(default=0)
    min_level_quantity = models.PositiveBigIntegerField(default=0)

    location = models.TextField(blank=True, null=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='inactive'
    )
    deploy_status = models.CharField(max_length=30,choices=DEPLOY_STATUS,default='warehouse')
    created_by = models.ForeignKey(User,on_delete=models.SET_NULL,null=True,blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.machine_name
    
    

 