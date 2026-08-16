from rest_framework import permissions


class IsRoomOwner(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.owner_id == request.user.id


class IsRoomMember(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.memberships.filter(user=request.user, status="ACTIVE").exists()


class IsRoomOwnerOrReadOnly(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return obj.memberships.filter(user=request.user, status__in=["ACTIVE", "PENDING"]).exists()
        return obj.owner_id == request.user.id


class IsVerifiedUser(permissions.BasePermission):
    message = "Identity verification is required to perform this action."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        identity = getattr(request.user, "identity_verifications", None)
        if identity is None:
            return False
        return identity.filter(status="VERIFIED").exists()
