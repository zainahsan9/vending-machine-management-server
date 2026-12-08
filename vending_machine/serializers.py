from rest_framework import serializers
from .models import UserType,User,Project,VendingMachine


class UserTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserType
        fields= "__all__"
        

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model=User
        fields = "__all__"
        
class ProjectSerializer(serializers.ModelSerializer):
    assigned_to_details = serializers.SerializerMethodField()
    
    class Meta:
        model= Project
        fields="__all__"
    
    def get_assigned_to_details(self, obj):
        if not obj.assigned_to:
            return None

        user = obj.assigned_to

        return {
            "user_id": user.user_id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "username": user.username,
            "email": user.email,
            "phone_number": user.phone_number,
        }
        
class VendingMachineSerializer(serializers.ModelSerializer):
    class Meta:
        model=VendingMachine
        fields="__all__"