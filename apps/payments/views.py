from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from .models import Invoice, Payment, DebtSnapshot
from .serializers import (
    InvoiceSerializer,
    InvoiceListSerializer,
    InvoiceCreateUpdateSerializer,
    PaymentSerializer,
    PaymentCreateSerializer,
    DebtSnapshotSerializer
)
from apps.core.permissions import IsAccountant, IsSelfOrAdmin

from apps.core.mixins import AuditableViewSetMixin
from django.contrib.auth import get_user_model

User = get_user_model()


class InvoiceListCreateView(AuditableViewSetMixin, generics.ListCreateAPIView):
    """
    List all invoices or create a new invoice
    """
    queryset = Invoice.objects.all().select_related('student', 'group')
    permission_classes = [IsAccountant]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'student', 'group', 'due_date']
    search_fields = ['invoice_number', 'student__first_name', 'student__last_name', 'description']
    ordering_fields = ['issued_at', 'due_date', 'amount']
    ordering = ['-issued_at']
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return InvoiceCreateUpdateSerializer
        return InvoiceListSerializer


class InvoiceDetailView(AuditableViewSetMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete an invoice
    """
    queryset = Invoice.objects.all().select_related('student', 'group').prefetch_related('payments')
    permission_classes = [IsAccountant]
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return InvoiceCreateUpdateSerializer
        return InvoiceSerializer


class PaymentListCreateView(AuditableViewSetMixin, generics.ListCreateAPIView):
    """
    List all payments or create a new payment
    """
    queryset = Payment.objects.all().select_related('invoice', 'invoice__student')
    permission_classes = [IsAccountant]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['invoice', 'method', 'paid_at']
    search_fields = ['invoice__invoice_number', 'receipt_number', 'note']
    ordering_fields = ['paid_at', 'paid_amount']
    ordering = ['-paid_at']
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return PaymentCreateSerializer
        return PaymentSerializer


class PaymentDetailView(AuditableViewSetMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a payment
    """
    queryset = Payment.objects.all().select_related('invoice', 'invoice__student')
    serializer_class = PaymentSerializer
    permission_classes = [IsAccountant]


class DebtSnapshotListView(generics.ListAPIView):
    """
    List debt snapshots
    """
    queryset = DebtSnapshot.objects.all().select_related('student')
    serializer_class = DebtSnapshotSerializer
    permission_classes = [IsAccountant]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['student', 'snapshot_date']
    ordering = ['-snapshot_date']


@extend_schema(
    responses={200: InvoiceListSerializer(many=True)}
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_invoices(request):
    """
    Get invoices for the current student
    """
    if request.user.role != User.STUDENT:
        return Response(
            {'error': 'Only students can access this endpoint'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    invoices = Invoice.objects.filter(student=request.user).select_related('group')
    serializer = InvoiceListSerializer(invoices, many=True)
    return Response(serializer.data)


@extend_schema(
    responses={200: PaymentSerializer(many=True)}
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_payments(request):
    """
    Get payment history for the current student
    """
    if request.user.role != User.STUDENT:
        return Response(
            {'error': 'Only students can access this endpoint'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    payments = Payment.objects.filter(
        invoice__student=request.user
    ).select_related('invoice')
    serializer = PaymentSerializer(payments, many=True)
    return Response(serializer.data)


@extend_schema(
    responses={200: InvoiceListSerializer(many=True)}
)
@api_view(['GET'])
@permission_classes([IsAccountant])
def overdue_invoices(request):
    """
    Get list of overdue invoices
    """
    today = timezone.now().date()
    invoices = Invoice.objects.filter(
        due_date__lt=today,
        status__in=['sent', 'overdue']
    ).select_related('student', 'group')
    
    # Update status to overdue
    invoices.update(status='overdue')
    
    serializer = InvoiceListSerializer(invoices, many=True)
    return Response(serializer.data)


@extend_schema(
    responses={200: DebtSnapshotSerializer(many=True)}
)
@api_view(['GET'])
@permission_classes([IsAccountant])
def students_with_debt(request):
    """
    Get students with outstanding debt
    """
    debt_snapshots = DebtSnapshot.objects.filter(
        total_debt__gt=0
    ).select_related('student').order_by('-total_debt')
    
    serializer = DebtSnapshotSerializer(debt_snapshots, many=True)
    return Response(serializer.data)


@extend_schema(
    responses={200: {'type': 'object', 'properties': {
        'message': {'type': 'string'}
    }}}
)
@api_view(['POST'])
@permission_classes([IsAccountant])
def update_all_debts(request):
    """
    Update debt snapshots for all students
    """
    DebtSnapshot.update_all_debts()
    return Response({'message': 'All debt snapshots updated successfully'})


@extend_schema(
    responses={200: {'type': 'object', 'properties': {
        'total_invoices': {'type': 'integer'},
        'paid_invoices': {'type': 'integer'},
        'overdue_invoices': {'type': 'integer'},
        'total_revenue': {'type': 'number'},
        'outstanding_debt': {'type': 'number'}
    }}}
)
@api_view(['GET'])
@permission_classes([IsAccountant])
def payment_statistics(request):
    """
    Get payment and debt statistics
    """
    total_invoices = Invoice.objects.count()
    paid_invoices = Invoice.objects.filter(status='paid').count()
    overdue_invoices = Invoice.objects.filter(status='overdue').count()
    
    # Revenue calculation
    total_revenue = sum(
        payment.paid_amount for payment in Payment.objects.all()
    )
    
    # Outstanding debt
    outstanding_debt = sum(
        snapshot.total_debt for snapshot in DebtSnapshot.objects.filter(total_debt__gt=0)
    )
    
    return Response({
        'total_invoices': total_invoices,
        'paid_invoices': paid_invoices,
        'overdue_invoices': overdue_invoices,
        'total_revenue': float(total_revenue),
        'outstanding_debt': float(outstanding_debt)
    })
