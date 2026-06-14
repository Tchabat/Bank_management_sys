from django.shortcuts import render, get_object_or_404

from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import User, BankAccount
from .permissions import IsOwnerOrAdmin, IsAdminUser
from .serializers import (
    UserSerializer, RegisterUserSerializer, UpdateUserSerializer,
    ChangePasswordSerializer, AdminUserSerializer,
    BankAccountSerializer, CreateBankAccountSerializer
)


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterUserSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                'message': 'Compte créé avec succès.',
                'user': UserSerializer(user).data
            },
            status=status.HTTP_201_CREATED
        )


class ProfileView(generics.RetrieveUpdateAPIView):
    permission_classes = [AllowAny]  # TEMP: pour tests Swagger

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return UpdateUserSerializer
        return UserSerializer

    def get_object(self):
        return self.request.user


class ChangePasswordView(generics.UpdateAPIView):
    serializer_class = ChangePasswordSerializer
    permission_classes = [AllowAny]  # TEMP: pour tests Swagger

    def get_object(self):
        return self.request.user

    def update(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        return Response({'message': 'Mot de passe modifié avec succès.'})


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.prefetch_related('accounts').all()
    serializer_class = AdminUserSerializer

    # 🔥 TEMP: désactivé pour tests Swagger
    permission_classes = [AllowAny]

    def destroy(self, request, *args, **kwargs):
        user = self.get_object()
        if request.user.is_authenticated and user == request.user:
            return Response(
                {'error': 'Vous ne pouvez pas supprimer votre propre compte.'},
                status=400
            )
        user.delete()
        return Response({'message': 'Utilisateur supprimé.'}, status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        user = self.get_object()
        user.is_active = True
        user.save()
        return Response({'message': f'Utilisateur {user.email} activé.'})

    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        user = self.get_object()
        if request.user.is_authenticated and user == request.user:
            return Response({'error': 'Auto-désactivation interdite.'}, status=400)
        user.is_active = False
        user.save()
        return Response({'message': f'Utilisateur {user.email} désactivé.'})

    @action(detail=True, methods=['get'])
    def accounts(self, request, pk=None):
        user = self.get_object()
        accounts = user.accounts.all()
        return Response(BankAccountSerializer(accounts, many=True).data)


class MyAccountsView(generics.ListCreateAPIView):
    permission_classes = [AllowAny]  # TEMP: pour tests Swagger

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CreateBankAccountSerializer
        return BankAccountSerializer

    def get_queryset(self):
        # TEMP: retourner tous les comptes pour tests
        return BankAccount.objects.all()

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        account = serializer.save()
        return Response(
            {'message': 'Compte ouvert.', 'account': BankAccountSerializer(account).data},
            status=status.HTTP_201_CREATED
        )


class MyAccountDetailView(generics.RetrieveAPIView):
    serializer_class = BankAccountSerializer
    permission_classes = [AllowAny]  # TEMP: pour tests Swagger

    def get_queryset(self):
        # TEMP: retourner tous les comptes pour tests
        return BankAccount.objects.all()