from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User, BankAccount
from transactions.models import Transaction


class BankApiTests(APITestCase):
    def setUp(self):
        self.register_url = reverse('register')
        self.login_url = reverse('token_obtain')
        self.deposit_url = reverse('depot')
        self.transactions_url = reverse('my-transactions')

        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='StrongPass123!',
            first_name='Test',
            last_name='User'
        )
        self.account = BankAccount.objects.create(
            user=self.user,
            account_type=BankAccount.AccountType.COURANT,
        )

    def authenticate(self):
        response = self.client.post(
            self.login_url,
            {'email': self.user.email, 'password': 'StrongPass123!'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        token = response.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        return token

    def test_register_user(self):
        data = {
            'username': 'newuser',
            'email': 'new@example.com',
            'first_name': 'New',
            'last_name': 'User',
            'phone': '987654321',
            'password': 'StrongPass123!',
            'password_confirm': 'StrongPass123!'
        }
        response = self.client.post(self.register_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('user', response.data)
        self.assertEqual(response.data['user']['email'], 'new@example.com')

    def test_jwt_login(self):
        response = self.client.post(
            self.login_url,
            {'email': self.user.email, 'password': 'StrongPass123!'},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_depot_transaction(self):
        self.authenticate()
        payload = {
            'account_id': str(self.account.id),
            'amount': '500.00',
            'description': 'Dépôt test'
        }
        response = self.client.post(self.deposit_url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('transaction', response.data)
        self.assertEqual(response.data['transaction']['amount'], '500.00')

        self.account.refresh_from_db()
        self.assertEqual(str(self.account.balance), '500.00')

    def test_transactions_history(self):
        Transaction.objects.create(
            account=self.account,
            transaction_type=Transaction.Type.DEPOT,
            amount='250.00',
            balance_before='0.00',
            balance_after='250.00',
            description='Historique test',
            status=Transaction.Status.REUSSI,
            initiated_by=self.user,
        )

        self.authenticate()
        response = self.client.get(self.transactions_url, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['amount'], '250.00')
        self.assertEqual(response.data['results'][0]['description'], 'Historique test')
